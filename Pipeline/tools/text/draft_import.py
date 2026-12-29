"""Read completed translation tables; keep unfinished drafts and source columns intact."""
import argparse
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
import re
from unicodedata import normalize
from zipfile import ZIP_DEFLATED, ZipFile

PROPOSAL = {"번역안", "한국어 초안", "제안", "제안 또는 보류 참고안"}
JAPANESE = {"일본어", "일본어 원문", "원문"}
TICK = chr(96)
TAG = re.compile(r"(?<!\\)\{[^{}]*\}")


def cells(line):
    result, part, quoted, escaped = [], "", False, False
    for char in line.strip()[1:-1]:
        if char == TICK and not escaped:
            quoted = not quoted
        if char == "|" and not quoted and not escaped:
            result.append(part.strip())
            part = ""
        else:
            part += char
        escaped = char == "\\" and not escaped
    result.append(part.strip())
    return result


def visible(value):
    if value.startswith(TICK) and value.endswith(TICK):
        value = value[1:-1]
    return value.replace(r"\|", "|").replace("↵", "\n").replace("␠", " ").replace("<br>", "\n")


def comparable(value):
    return normalize("NFC", value).replace("{NEW}\n", "{NEW}")


def aliases(source, expected, target):
    first, second = TAG.findall(source), TAG.findall(expected)
    if len(first) == len(second):
        mapping = {a: b for a, b in zip(first, second) if b.startswith(("{문자열", "{인물", "{아이템", "{수치", "{대상", "{기술", "{식별값", "{속성", "{색상"))}
        source = TAG.sub(lambda m: mapping.get(m[0], m[0]), source)
        target = TAG.sub(lambda m: mapping.get(m[0], m[0]), target)
    return source, target


def snapshot_path(project, last_batch):
    return project / "codex-lab/보고서" / f"번역-선반영-{last_batch}-기준.zip"


def freeze(project, last_batch):
    path = snapshot_path(project, last_batch)
    if path.exists():
        raise ValueError(f"existing translation snapshot is preserved: {path}")
    files = [p for p in (project / "codex-lab/번역 작업/outputs").glob("*.md")
             if int(p.name.split("-")[0]) <= last_batch]
    from text.workspace import field_paths

    files.extend(field_paths(project / "Pipeline/편집할 파일/FIELD"))
    for folder in ("편집할 파일/INIT", "편집할 파일/BATTLE", "편집할 파일/WORLD",
                   "tools/text/metadata/FIELD", "tools/text/metadata/INIT",
                   "tools/text/metadata/BATTLE", "tools/text/metadata/WORLD"):
        files.extend((project / "Pipeline" / folder).glob("*.json"))
    path.parent.mkdir(parents=True, exist_ok=True)
    with ZipFile(path, "x", compression=ZIP_DEFLATED) as archive:
        for file in sorted(files):
            before = file.read_bytes()
            if file.read_bytes() != before:
                raise ValueError(f"input changed during snapshot: {file}")
            archive.writestr(file.relative_to(project).as_posix().removeprefix("codex-lab/"), before)
        release = {p.name: sha256(p.read_bytes()).hexdigest()
                   for p in (project / "빌드 결과").iterdir() if p.is_file()}
        archive.writestr("release-sha256.json", json.dumps(release, indent=2))
    return path


def documents(project, last_batch):
    snapshot = snapshot_path(project, last_batch)
    if snapshot.exists():
        with ZipFile(snapshot) as archive:
            names = sorted((n for n in archive.namelist() if n.startswith("번역 작업/outputs/")),
                           key=lambda n: int(Path(n).name.split("-")[0]))
            return [(Path(n), archive.read(n)) for n in names]
    return [(p, p.read_bytes()) for p in sorted((project / "codex-lab/번역 작업/outputs").glob("*.md"),
            key=lambda p: int(p.name.split("-")[0])) if int(p.name.split("-")[0]) <= last_batch]


def tables(project, last_batch):
    for path, contents in documents(project, last_batch):
        batch = int(path.name.split("-")[0])
        headings, header, scene = {}, None, None
        for line_number, line in enumerate(contents.decode("utf-8-sig").splitlines(), 1):
            heading = re.match(r"^(#{1,6}) (.*)", line)
            if heading:
                level = len(heading[1])
                headings = {k: v for k, v in headings.items() if k < level}
                headings[level] = heading[2]
                header = None
                match = re.search(r"\bScene\s+(\d+)", heading[2], re.I)
                if match:
                    scene = int(match[1])
                continue
            if not line.startswith("|"):
                header = None
                continue
            columns = cells(line)
            if set(columns) & PROPOSAL and set(columns) & JAPANESE:
                header = columns
                japanese = next(i for i, c in enumerate(columns) if c in JAPANESE)
                proposed = next(i for i, c in enumerate(columns) if c in PROPOSAL)
                continue
            if header is None or all(set(c) <= set("-: ") for c in columns):
                continue
            if len(columns) != len(header):
                raise ValueError(f"{path.name}:{line_number}: malformed translation table")
            yield {"batch": batch, "source": path.name, "line": line_number,
                   "headings": list(headings.values()), "scene": scene,
                   "header": header, "columns": columns, "location": columns[0],
                   "japanese": visible(columns[japanese]), "text": visible(columns[proposed])}


def field_locations(row, names):
    match = re.search(r"([A-Z0-9_]+(?:\.DAT)?)(?:/|\s*·\s*)(\d+)", row["location"])
    if match:
        name = match[1] if match[1].endswith(".DAT") else match[1] + ".DAT"
        return [(name, int(match[2]))]
    match = re.match(r"^[*" + TICK + r" ]*(\d+)\b", row["location"])
    if match:
        for heading in reversed(row["headings"]):
            tokens = re.findall(r"\b[A-Z0-9_]+(?:\.DAT)?\b", heading)
            found = [name if name.endswith(".DAT") else name + ".DAT" for name in tokens
                     if name.endswith(".DAT") or name + ".DAT" in names]
            if found:
                return [(name, int(match[1])) for name in found]
    return []


def scan(project, last_batch):
    root = project / "Pipeline/tools/text/metadata"
    metadata, index = {}, defaultdict(list)
    for path in (root / "FIELD").glob("*.json"):
        value = json.loads(path.read_text(encoding="utf-8-sig"))
        name = path.name[:-5]
        metadata[name] = value
        for key, info in value["rows"].items():
            if "string_id" in info["seed"]:
                index[name, info["seed"]["string_id"]].append((key, info))
    counts, accepted, missing, mismatch, unknown, others = Counter(), {}, [], [], [], []
    for row in tables(project, last_batch):
        location = row["location"]
        if (re.search(r"\b(?:enemy|ability|enemy_message|formation_message)\s*/", location)
                or "장면" in row["header"][0]):
            row["kind"] = "scene"
            others.append(row)
            counts["scene_table_rows"] += 1
            continue
        if re.search(r"\bT\d+", location):
            row["kind"] = "tutorial"
            others.append(row)
            counts["tutorial_table_rows"] += 1
            continue
        if row["batch"] == 38:
            row["kind"] = "world"
            others.append(row)
            counts["world_table_rows"] += 1
            continue
        locations = field_locations(row, metadata)
        if not locations:
            unknown.append(row)
            continue
        for field, number in locations:
            candidates = index.get((field, number), [])
            matched = []
            for key, info in candidates:
                jp, target = aliases(row["japanese"], info["japanese"], row["text"])
                if comparable(jp) == comparable(info["japanese"]):
                    matched.append((key, info, target))
            if not matched:
                entry = row | {"field": field, "string_id": number}
                (missing if not candidates else mismatch).append(entry)
                continue
            previous = accepted.get((field, number))
            if previous and previous["text"] != row["text"]:
                counts["revised_duplicate_rows"] += 1
            accepted[field, number] = row | {"field": field, "string_id": number,
                "views": [{"key": key, "text": target, "discs": info["seed"]["discs"]}
                          for key, info, target in matched]}
    coverage = json.loads((project / "codex-lab/번역 작업/work/whole-field-remaining-inventory-173.json").read_text(encoding="utf-8-sig"))
    counts["field_unique_matched"] = len(accepted)
    counts["missing_metadata"] = len(missing)
    counts["japanese_mismatch"] = len(mismatch)
    counts["unknown_location"] = len(unknown)
    return {"last_batch": last_batch, "counts": dict(counts),
            "expected_published_field_ids": coverage["published_draft_unique_ids"],
            "fields": list(accepted.values()), "missing": missing,
            "mismatch": mismatch, "unknown": unknown, "other_tables": others,
            "source_sha256": {p.name: sha256(contents).hexdigest()
                              for p, contents in documents(project, last_batch)}}


def canonical_text(text):
    # User-approved menu terminology; source Japanese and original English stay untouched.
    return (normalize("NFC", text).replace("〜", "~").replace("～", "~")
            .replace("세이브", "저장").replace("에테르", "에텔").replace("에텔터보", "에텔 터보")
            .replace("리미트 기술", "리미트기").replace("「리미트」", "「리미트기」"))


def prepare_fields(project, report):
    from copy import deepcopy
    from text import field_edits, review, workspace
    rows = {(r["field"], r["string_id"]): r for r in report["fields"]}
    for row in report["missing"]:
        rows.setdefault((row["field"], row["string_id"]), row)
    metadata = {}
    for name in {key[0] for key in rows}:
        path = project / "Pipeline/tools/text/metadata/FIELD" / (name + ".json")
        metadata[name] = json.loads(path.read_text(encoding="utf-8-sig")) if path.exists() else {"version": 1, "kind": "field", "rows": {}}
    edits, held, counts = [], [], Counter()
    review_data = json.loads((Path(__file__).resolve().parents[3] / "codex-lab/번역 작업/반영 기록/translation_review_173.json").read_text(encoding="utf-8"))
    with workspace.Sources(project) as sources:
        previous_name = None
        for (name, number), row in sorted(rows.items()):
            row = dict(row)
            for before, after, reason in review_data["field_substitutions"].get(f"{name}/{number}", []):
                if before not in row["text"]:
                    raise ValueError(f"reviewed draft fragment changed: {name} #{number}: {before!r}")
                row["text"] = row["text"].replace(before, after, 1)
            if name != previous_name:
                sources.clear_fields()
                previous_name = name
            if not review.JAPANESE.search(review.CONTROL.sub("", row["japanese"])):
                counts["protected_or_empty"] += 1
                continue
            candidates = [(key, info) for key, info in metadata[name]["rows"].items()
                          if info["seed"]["string_id"] == number]
            variants = []
            for disc in (1, 2, 3):
                existing = next(((key, info) for key, info in candidates if disc in info["seed"]["discs"]), None)
                try:
                    original, base, current, reading, _ = sources.field(disc, name)
                    if original.warning or base.warning or number >= min(len(original.strings), len(base.strings)):
                        raise ValueError("unavailable original/current string table")
                    jp, ko = original.strings[number], base.strings[number]
                    if jp is None or ko is None:
                        raise ValueError("unterminated original/current string")
                    source_text = review.render(jp)
                    target = canonical_text(row["text"])
                    source, target = aliases(row["japanese"], source_text, target)
                    if comparable(source) != comparable(source_text):
                        raise ValueError("Japanese source differs on this disc")
                    if existing is None:
                        refs = sources.reference_maps[disc, name]
                        identity = refs[0].get(number)
                        indirect = (name, number) in field_edits.INDIRECT_STATUS_MESSAGES
                        from text import approved
                        intro = (name == "MD1STIN.DAT" and number == approved.BARRET_ID
                                 and review.join_bytes(jp).replace(" ", "") == approved.BARRET_JP.hex().upper()
                                 and review.join_bytes(ko).replace(" ", "") == approved.BARRET_KO.replace(
                                     b"\xfb\xc2", b"\xfc\x18", 1).hex().upper()
                                 and Counter((r["opcode"], r["window"]) for r in original.references.get(number, ()))
                                 == Counter((r["opcode"], r["window"]) for r in base.references.get(number, ())))
                        if not indirect and not intro and (not identity or identity != refs[1].get(number) or identity != refs[2].get(number)):
                            raise ValueError("actor/script/message-call correspondence is unconfirmed")
                        if indirect and (identity or refs[1].get(number) or refs[2].get(number)):
                            raise ValueError("indirect status-message assumptions changed")
                        seed = {"field": name, "string_id": number, "discs": [disc],
                                "japanese_hex": review.join_bytes(jp), "patched_hex": review.join_bytes(ko)}
                        old = None
                    else:
                        key, old = existing
                        seed = deepcopy(old["seed"])
                        seed["discs"] = [disc]
                        if review.join_bytes(jp) != seed["japanese_hex"].upper() or review.join_bytes(ko) != seed["patched_hex"].upper():
                            raise ValueError("existing source guard differs")
                    result = None
                    if old:
                        # Convert raw STR/CHAR controls to the public editor's existing aliases.
                        _, target = aliases(row["japanese"], old["japanese"], canonical_text(row["text"]))
                        try:
                            result = (workspace._split_runs(target, old["parts"], name), deepcopy(old))
                        except ValueError:
                            pass
                    if result is None:
                        for empty_runs in (False, True):
                            template, spans, labels = field_edits.rewrite_template(jp, ko, reading, True, True, empty_runs)
                            shown = review.render(template, labels)
                            tag_aliases = workspace._aliases(source_text, shown)
                            target = workspace._visible(target, tag_aliases)
                            parts, at = [], 0
                            for span in spans:
                                parts.extend((workspace._visible(review.render(template[at:span.start], labels), tag_aliases), None))
                                at = span.stop
                            parts.append(workspace._visible(review.render(template[at:], labels), tag_aliases))
                            try:
                                runs = workspace._split_runs(target, parts, name)
                                break
                            except ValueError:
                                if empty_runs:
                                    raise
                        if empty_runs:
                            seed["allow_empty_runs"] = True
                        literal = normalize("NFKC", review.CONTROL.sub("", source_text))
                        result = (runs, {"japanese": workspace._visible(source_text, tag_aliases),
                            "baseline": target, "parts": parts, "latin": review.LATIN.findall(literal),
                            "seed": seed, "editable": True, "emit": True})
                        seed["japanese_layout"] = True
                        seed["japanese_parentheses"] = True
                        counts["restored_Japanese_layout_variants"] += 1
                    runs, info = result
                    seed.pop("replace", None)
                    seed.pop("replace_runs", None)
                    seed["rewrite_runs"] = runs
                    if info["latin"]:
                        seed["preserve_latin"] = info["latin"]
                    else:
                        seed.pop("preserve_latin", None)
                    info.update(seed=seed, baseline=target, emit=True)
                    # Run the same public-input compiler that the build uses.
                    key = existing[0] if existing else f"{number:03d}-D{disc}"
                    value = {"일본어": info["japanese"], "번역문": target}
                    compiled = workspace.compile_view({key: value}, {"kind": "field", "rows": {key: info}}, name)
                    if compiled != [seed]:
                        raise ValueError("public translation did not round-trip")
                    variants.append({"disc": disc, "key": key, "info": info, "value": value,
                                     "existing": bool(existing), "source": row["source"], "line": row["line"]})
                except (ValueError, KeyError, IndexError) as error:
                    held.append({"field": name, "string_id": number, "disc": disc,
                                 "reason": str(error), "source": row["source"], "line": row["line"]})
            if variants:
                edits.append({"field": name, "string_id": number, "variants": variants})
    counts["planned_field_ids"] = len(edits)
    counts["planned_disc_rows"] = sum(len(r["variants"]) for r in edits)
    counts["new_metadata_disc_rows"] = sum(not v["existing"] for r in edits for v in r["variants"])
    counts["held_disc_rows"] = len(held)
    return {"through": report["last_batch"], "counts": dict(counts),
            "source_sha256": report["source_sha256"], "fields": edits, "held": held}


def prepare_kernel_limits(project):
    from text import field_edits, kernel, legacy_codebook, workspace
    from common.disc import Disc, image_path
    from font.psx_pages import dialogue_source, read_glyph_source
    font = read_glyph_source(dialogue_source(project / "Pipeline"))
    review_data = json.loads((Path(__file__).resolve().parents[3] / "codex-lab/번역 작업/반영 기록/translation_review_173.json").read_text(encoding="utf-8"))
    records = None
    for number in (1, 2, 3):
        with image_path(project / "OriginalROM", number).open("rb") as ko_file, image_path(project / "OriginalROM-JP", number).open("rb") as jp_file:
            ko, jp = Disc(ko_file), Disc(jp_file)
            a = kernel.archive(jp.file("INIT", "KERNEL.BIN")[1])[18].data
            b = kernel.archive(ko.file("INIT", "KERNEL.BIN")[1])[18].data
            if records is not None:
                if (a, b) != records:
                    raise ValueError("original limit-name tables differ across discs")
                continue
            records = a, b
            japanese_window = jp.file("INIT", "WINDOW.BIN")[1]
            korean_window = ko.file("INIT", "WINDOW.BIN")[1]
            reading = legacy_codebook.large_reading(korean_window, japanese_window, font,
                project / "Pipeline/원본자료/한글패치-인코딩/ff7K(PS).tbl")
            codes = legacy_codebook.large_text_codes(korean_window, japanese_window, font,
                project / "Pipeline/원본자료/한글패치-인코딩/ff7K(PS).tbl")
    jp_rows, ko_rows = (kernel.strings(data, 256) for data in records)
    rows = {}
    for index in range(128, 200):
        old = kernel.show(ko_rows[index], reading)
        original = kernel.original_text(jp_rows[index])
        if not (old and original and old.startswith("{COLOR 02}") and original.startswith("{COLOR 02}")):
            raise ValueError(f"unconfirmed original limit-name style: {index}")
        target = "{COLOR 02}" + review_data["limit_overrides"].get(str(index), old[len("{COLOR 02}"):])
        if any(c not in codes for c in target[len("{COLOR 02}"):]):
            raise ValueError(f"limit name requires an unsupported native glyph: {index}")
        key = f"마법·기술-{index:03d}"
        seed = {"table": "ability", "index": index, "discs": [1, 2, 3],
                "japanese": original, "japanese_hex": jp_rows[index].raw.hex(" ").upper(),
                "patched_hex": ko_rows[index].raw.hex(" ").upper(), "text": target}
        info = {"japanese": original.replace("{COLOR 02}", "{색상1}"),
                "baseline": target.replace("{COLOR 02}", "{색상1}"), "seed": seed,
                "controls": [["{색상1}", "{COLOR 02}"]], "latin": [], "editable": True}
        rows[key] = {"info": info, "value": {"일본어": info["japanese"], "번역문": info["baseline"]}}
    path = project / "Pipeline/편집할 파일/INIT/KERNEL.BIN.json"
    view = json.loads(path.read_text(encoding="utf-8-sig"))
    meta = json.loads(workspace.metadata_path(path).read_text(encoding="utf-8-sig"))
    for key, row in rows.items():
        if key in meta["rows"] and meta["rows"][key]["seed"]["japanese_hex"] != row["info"]["seed"]["japanese_hex"]:
            raise ValueError(f"existing limit-name source differs: {key}")
        meta["rows"][key] = row["info"]
        view[key] = row["value"]
    compiled = workspace.compile_view(view, meta, path.name)
    plans = kernel.load_rows(compiled)
    for number in (1, 2, 3):
        with image_path(project / "OriginalROM", number).open("rb") as stream:
            disc = Disc(stream)
            _, _, updated = kernel.edit_asset(project, number, disc, font, plans[number], defaults=True)
            result = kernel.strings(kernel.archive(updated)[18].data, 256)
            for key, row in rows.items():
                index = row["info"]["seed"]["index"]
                target = row["info"]["seed"]["text"][len("{COLOR 02}"):]
                expected = b"\xf8\x02" + b"".join(codes[c] for c in target)
                if result[index].raw != expected:
                    raise ValueError(f"limit-name rebuild differs on disc {number}: {index}")
    return {"rows": rows, "count": len(rows),
            "changed_names": len(review_data["limit_overrides"]), "discs_verified": [1, 2, 3]}


def scene_location(row):
    location = row["location"].replace(TICK, "").replace("*", "")
    ai = re.search(r"^(\d+)\s*·\s*AI\s+(\d+)/(\d+)/(\d+)\s*·\s*(\d+)", location)
    if ai:
        index, actor, script, slot, entity = map(int, ai.groups())
        return index, ("enemy_message", slot, actor, script), entity
    match = re.search(r"\b(enemy_message|formation_message|enemy|ability)\b", location)
    if match is None:
        return None
    kind = match[1]
    before = re.findall(r"\d+", location[:match.start()])
    index = int(before[0]) if before else row["scene"]
    after = [int(n) for n in re.findall(r"\d+", location[match.end():])]
    if not after:
        return None
    slot, entity, actor, script = after[0], None, None, None
    if kind.endswith("message"):
        speaker = re.search(r"(?:화자|actor)\s*(\d+)\s*[,/]?\s*(?:AI|script)\s*(\d+)", location)
        if speaker:
            actor, script = map(int, speaker.groups())
            if len(after) >= 4:
                entity = after[1]
        elif len(after) >= 3:
            actor, script = after[1:3]
            entity = after[3] if len(after) > 3 else None
        elif len(after) == 2:
            entity = after[1]
        for header, value in zip(row["header"], row["columns"]):
            if header == "개체ID":
                entity = int(value)
            elif header == "화자·AI":
                actor, script = map(int, re.findall(r"\d+", value))
    else:
        entity = after[1] if len(after) > 1 else None
    return index, (kind, slot, actor, script), entity


def prepare_scalar(project, report):
    from common import scene_data
    from common.disc import Disc, image_path
    from font.psx_pages import dialogue_source, read_glyph_source
    from text import kernel, legacy_codebook, scene, workspace, world
    font = read_glyph_source(dialogue_source(project / "Pipeline"))
    assets = {}
    for number in (1, 2, 3):
        with image_path(project / "OriginalROM", number).open("rb") as ko_file, image_path(project / "OriginalROM-JP", number).open("rb") as jp_file:
            ko, jp = Disc(ko_file), Disc(jp_file)
            pair = tuple(d.file(*scene.ASSET)[1] for d in (jp, ko))
            world_pair = tuple(d.file(*world.ASSET)[1] for d in (jp, ko))
            if assets and (pair != assets["scene"] or world_pair != assets["world"]):
                raise ValueError("scalar source assets differ across discs")
            assets = {"scene": pair, "world": world_pair}
            if number == 1:
                jp_window, ko_window = jp.file("INIT", "WINDOW.BIN")[1], ko.file("INIT", "WINDOW.BIN")[1]
    codes = legacy_codebook.large_text_codes(ko_window, jp_window, font, extended=True)
    original = [scene.lines(data) for data in scene_data.archive(assets["scene"][0])[2]]
    current_chunks = scene_data.archive(assets["scene"][1])[2]
    current = [scene.lines(data) for data in current_chunks]
    scene_rows, conflicts, held, counts = {}, [], [], Counter()
    for row in report["other_tables"]:
        if row["kind"] != "scene":
            continue
        if row["text"].strip().startswith(("—", "보류", "[보류")) or "적용 보류" in row["text"]:
            counts["scene_held_or_debug"] += 1
            continue
        location = scene_location(row)
        if location is None:
            held.append({"source": row["source"], "line": row["line"], "reason": "unparsed scene location"})
            continue
        index, key, entity = location
        candidates = [(i, k) for i, lines in enumerate(original) for k, line in lines.items()
            if (index is None or i == index) and k[0] == key[0]
            and (index is None or k[1] == key[1])
            and (key[2] is None or k[2:] == key[2:])
            and (entity is None or line.entity_id == entity)]
        matched = 0
        for index, key in candidates:
            a, b = original[index].get(key), current[index].get(key)
            if a is None or b is None:
                continue
            jp_text = kernel.original_text(a.display_entry())
            source, target = aliases(row["japanese"], jp_text or "", canonical_text(row["text"]).rstrip())
            if comparable(source) != comparable(jp_text or ""):
                continue
            state = scene.verdict(a, b, jp_text)
            if state in ("protected_latin", "no_japanese_text", "debug_text"):
                counts[state] += 1
                matched += 1
                continue
            if state not in ("editable", "editable_with_variables"):
                held.append({"source": row["source"], "line": row["line"], "scene": index,
                             "key": key, "reason": state})
                matched += 1
                continue
            matched += 1
            old = scene_rows.get((index, key))
            if old and old["text"] != target:
                conflicts.append({"scene": index, "key": key, "before": old["text"], "after": target,
                                  "before_source": old["source"], "after_source": row["source"]})
            scene_rows[index, key] = {"text": target, "japanese": jp_text, "source": row["source"],
                "line": row["line"], "a": a.raw.hex(" ").upper(), "b": b.raw.hex(" ").upper(),
                "entity_id": a.entity_id}
        if not matched:
            held.append({"source": row["source"], "line": row["line"], "location": row["location"],
                         "japanese": row["japanese"], "reason": "scene source did not match"})
    scene_plan = {}
    plans = defaultdict(dict)
    for (index, key), row in scene_rows.items():
        kind, slot, actor, script = key
        seed = {"scene": index, "kind": kind, "slot": slot, "actor": actor, "script": script,
                "entity_id": row["entity_id"], "discs": [1, 2, 3], "japanese_hex": row["a"],
                "patched_hex": row["b"], "text": row["text"]}
        plans[index][key] = (bytes.fromhex(row["a"]), bytes.fromhex(row["b"]), row["text"])
        jp = row["japanese"]
        alias = workspace._aliases(jp, row["text"])
        info = {"japanese": workspace._visible(jp, alias), "baseline": workspace._visible(row["text"], alias),
                "seed": seed, "controls": [(alias.get(tag, tag), tag) for tag in TAG.findall(row["text"])],
                "latin": workspace._preserved_latin(jp, row["text"]), "editable": True}
        human_key = workspace._keys([seed], "scene")[0]
        scene_plan[human_key] = {"info": info, "value": {"일본어": info["japanese"], "번역문": info["baseline"]},
                                "source": row["source"], "line": row["line"]}
    for index, edits in plans.items():
        scene.edit_scene(index, scene_data.archive(assets["scene"][0])[2][index], current_chunks[index], edits, codes)
    counts["scene_keys_prepared"] = len(scene_plan)
    counts["scene_indices_prepared"] = len(plans)

    world_rows = {}
    originals = world.strings(world.module(assets["world"][0]))
    current_world = world.strings(world.module(assets["world"][1]))
    world_codes = world.fonts(ko_window, jp_window, font)[0]
    for row in report["other_tables"]:
        if row["kind"] != "world":
            continue
        match = re.match(r"^[*" + TICK + r" ]*(\d+)", row["location"])
        if (match is None or row["text"].strip().startswith(("—", "보류", "[보류"))
                or "적용 보류" in " ".join(row["columns"])):
            counts["world_held"] += 1
            continue
        index = int(match[1])
        # Use the same Japanese renderer used by the source exporter.
        from text import review
        jp = review.render(originals[index])
        source, target = aliases(row["japanese"], jp, canonical_text(row["text"]))
        if comparable(source) != comparable(jp):
            raise ValueError(f"world source differs: {index}")
        source_raw = b"".join(raw for raw, _ in originals[index])
        current_raw = b"".join(raw for raw, _ in current_world[index])
        # Encoding verifies all variables, colors and buttons before changing any input.
        world.encode(target, originals[index], world_codes, f"world #{index}")
        seed = {"index": index, "discs": [1, 2, 3], "japanese_hex": source_raw.hex(" ").upper(),
                "patched_hex": current_raw.hex(" ").upper(), "text": target}
        alias = workspace._aliases(jp, target)
        info = {"japanese": workspace._visible(jp, alias), "baseline": workspace._visible(target, alias),
                "seed": seed, "controls": [(alias.get(tag, tag), tag) for tag in TAG.findall(target)],
                "latin": workspace._preserved_latin(jp, target), "editable": True}
        world_rows[f"{index:03d}"] = {"info": info, "value": {"일본어": info["japanese"], "번역문": info["baseline"]},
                                    "source": row["source"], "line": row["line"]}
    counts["world_keys_prepared"] = len(world_rows)
    return {"counts": dict(counts), "scene": scene_plan, "world": world_rows,
            "held": held, "conflicts": conflicts}


def apply_prepared(project):
    """Publish verified editor rows, retaining untouched user input and source columns."""
    from copy import deepcopy
    from text import workspace
    plan = json.loads((Path(__file__).resolve().parents[3] / "codex-lab/번역 작업/반영 기록/translation_import_173.json").read_text(encoding="utf-8"))
    scalar = json.loads((Path(__file__).resolve().parents[3] / "codex-lab/번역 작업/반영 기록/translation_scalar_173.json").read_text(encoding="utf-8"))
    project = project.resolve()
    updates, counts = {}, Counter()
    snapshot = snapshot_path(project, plan["through"])
    with ZipFile(snapshot) as archive:
        def load(relative, kind):
            public = project / "Pipeline/편집할 파일" / relative
            internal = project / "Pipeline/tools/text/metadata" / relative
            if kind == "field":
                public = workspace.field_path(public.parent, public.stem)
            for path in (public, internal):
                key = path.relative_to(project).as_posix()
                if path.suffix == ".toml" and key not in archive.namelist():
                    key = Path(key).with_suffix(".json").as_posix()
                if path.exists() and (key not in archive.namelist() or
                        workspace.read_view(path) != workspace.parse_view(key, archive.read(key))):
                    raise ValueError(f"editor input changed since the frozen source: {path}")
            view = workspace.read_view(public) if public.exists() else {}
            meta = json.loads(internal.read_text(encoding="utf-8-sig")) if internal.exists() else {"version": 1, "kind": kind, "rows": {}}
            return public, internal, view, meta

        fields = defaultdict(list)
        for row in plan["fields"]:
            fields[row["field"]].append(row)
        for name, rows in fields.items():
            public, internal, view, meta = load("FIELD/" + name + ".json", "field")
            groups = defaultdict(list)
            for row in rows:
                for variant in row["variants"]:
                    groups[variant["key"]].append(variant)
            for key, variants in groups.items():
                first = deepcopy(variants[0]["info"])
                first["seed"]["discs"] = sorted(v["disc"] for v in variants)
                for variant in variants:
                    other = deepcopy(variant["info"])
                    other["seed"]["discs"] = first["seed"]["discs"]
                    if other != first or variant["value"] != variants[0]["value"]:
                        raise ValueError(f"conflicting disc variants: {name} {key}")
                if key in meta["rows"] and set(first["seed"]["discs"]) != set(meta["rows"][key]["seed"]["discs"]):
                    raise ValueError(f"partial replacement of an existing disc group: {name} {key}")
                meta["rows"][key], view[key] = first, variants[0]["value"]
                counts["field_editor_rows"] += 1
            workspace.compile_view(view, meta, name)
            updates[public], updates[internal] = view, meta
        for relative, kind, rows in (
                ("INIT/KERNEL.BIN.json", "kernel", plan["kernel_limits"]["rows"]),
                ("BATTLE/SCENE.BIN.json", "scene", scalar["scene"]),
                ("WORLD/WORLD.BIN.json", "world", scalar["world"])):
            public, internal, view, meta = load(relative, kind)
            merge_scalar_rows(view, meta, rows)
            workspace.compile_view(view, meta, relative)
            updates[public], updates[internal] = view, meta
            counts[kind + "_editor_rows"] = len(rows)
        from text.field_notes import window_notes

        with workspace.Sources(project) as sources:
            notes = {path: window_notes(sources, path.stem, updates[workspace.metadata_path(path)], data)
                     for path, data in updates.items() if path.suffix == ".toml"}
        # Nothing is written until every proposed editor file passes its compiler.
        for path, data in updates.items():
            workspace.write_view(path, data, window_notes=notes.get(path))
    counts["files_updated"] = len(updates)
    return dict(counts)


def merge_scalar_rows(view, meta, rows):
    from copy import deepcopy
    def identity(seed):
        if meta["kind"] == "scene":
            return tuple(seed.get(k) for k in ("scene", "kind", "slot", "actor", "script"))
        if meta["kind"] == "kernel":
            return seed["table"], seed["index"]
        return seed["index"]
    for key, row in rows.items():
        info = row["info"]
        wanted = set(info["seed"]["discs"])
        covered = set()
        for old_key, old in list(meta["rows"].items()):
            if identity(old["seed"]) != identity(info["seed"]):
                continue
            discs = set(old["seed"]["discs"])
            if not discs <= wanted:
                raise ValueError(f"scalar edit partly overlaps an existing disc group: {old_key}")
            if any(old["seed"][k] != info["seed"][k] for k in ("japanese_hex", "patched_hex")):
                raise ValueError(f"scalar source guard differs: {old_key}")
            replacement = deepcopy(info)
            replacement["seed"]["discs"] = sorted(discs)
            meta["rows"][old_key], view[old_key] = replacement, row["value"]
            covered |= discs
        if covered != wanted:
            if key in meta["rows"]:
                if identity(meta["rows"][key]["seed"]) != identity(info["seed"]):
                    raise ValueError(f"new scalar editor key collides: {key}")
                key += "-D" + "-".join(map(str, sorted(wanted - covered)))
                if key in meta["rows"]:
                    raise ValueError(f"new scalar disc key collides: {key}")
            replacement = deepcopy(info)
            replacement["seed"]["discs"] = sorted(wanted - covered)
            meta["rows"][key], view[key] = replacement, row["value"]


def prepare_tutorials(project, report):
    from text import tutorial, workspace
    from text.ff7tools import ff7text
    from common.disc import Disc, image_path
    proposed = defaultdict(dict)
    for row in report["other_tables"]:
        if row["kind"] != "tutorial":
            continue
        heading = " ".join(row["headings"])
        match = re.search(r"TUTOR\s+(\d+)", heading)
        number = int(re.search(r"\bT(\d+)", row["location"])[1])
        if match:
            block, fields = int(match[1]), ("MDS7_W2.DAT", "JUNPB_2.DAT")
        elif "MDS7PB_1.DAT" in heading:
            block, fields = 3, ("MDS7PB_1.DAT",)
        else:
            raise ValueError(f"unmapped tutorial table: {heading}")
        for name in fields:
            if number in proposed[name, block]:
                raise ValueError("duplicate completed tutorial text")
            proposed[name, block][number] = row
    grouped = defaultdict(list)
    for disc in (1, 2, 3):
        with image_path(project / "OriginalROM", disc).open("rb") as k, image_path(project / "OriginalROM-JP", disc).open("rb") as j:
            ko, jp = Disc(k), Disc(j)
            for (name, block), rows in proposed.items():
                ja = tutorial.extra_blocks(tutorial.review.read_field(jp.file("FIELD", name)[1]).raw)[3][block]
                ka = tutorial.extra_blocks(tutorial.review.read_field(ko.file("FIELD", name)[1]).raw)[3][block]
                texts = [arg for op, arg in tutorial.commands(ja) if op == tutorial.TEXT]
                if set(rows) != set(range(len(texts))):
                    raise ValueError(f"incomplete tutorial: {name} {block}")
                for index, row in rows.items():
                    source = ff7text.decodeKernel(texts[index], japanese=True)
                    if comparable(source) != comparable(row["japanese"]):
                        raise ValueError(f"tutorial source differs: {name} {block}/{index}")
                    target = canonical_text(row["text"])
                    seed = {"field": name, "tutorial_block": block, "tutorial_index": index,
                        "discs": [disc], "japanese_hex": texts[index].hex(" ").upper(),
                        "source_block_sha256": sha256(ja).hexdigest(), "patched_block_sha256": sha256(ka).hexdigest(),
                        "text": target}
                    info = {"japanese": source, "baseline": target, "seed": seed, "controls": [],
                            "latin": workspace._preserved_latin(source, target), "editable": True}
                    grouped[name, block, index].append(info)
    result = defaultdict(dict)
    for (name, block, index), variants in grouped.items():
        by_info = defaultdict(list)
        for info in variants:
            disc = info["seed"]["discs"][0]
            info["seed"]["discs"] = []
            by_info[json.dumps(info, sort_keys=True, ensure_ascii=False)].append(disc)
        for serialized, discs in by_info.items():
            info = json.loads(serialized)
            info["seed"]["discs"] = discs
            key = f"튜토리얼-{block:02d}-T{index:02d}"
            if len(by_info) > 1:
                key += "-D" + "-".join(map(str, discs))
            result[name][key] = {"info": info, "value": {"일본어": info["japanese"], "번역문": info["baseline"]}}
    return dict(result)


def prepare_menu_names(project):
    import csv
    from text import kernel, legacy_codebook, workspace, review
    from common.disc import Disc, image_path
    from font.psx_pages import dialogue_source, read_glyph_source
    lookup = defaultdict(dict)
    with (project / "codex-lab/원본자료/리메이크-리버스/Remake.csv").open(encoding="utf-8-sig", newline="") as stream:
        for row in csv.DictReader(stream):
            if row["id"].startswith(("$item_", "$Item_", "$M_", "$CF_Materia_")) and "<" not in row["kr_text"]:
                jp = normalize("NFKC", row["jp_text"]).strip()
                lookup[jp][row["kr_text"].strip()] = {"file": row["file"], "id": row["id"]}
    font = read_glyph_source(dialogue_source(project / "Pipeline"))
    rows, evidence = {}, []
    with image_path(project / "OriginalROM", 1).open("rb") as k, image_path(project / "OriginalROM-JP", 1).open("rb") as j:
        ko, jp = Disc(k), Disc(j)
        patched, original = (kernel.archive(d.file("INIT", "KERNEL.BIN")[1]) for d in (ko, jp))
        reading = legacy_codebook.large_reading(ko.file("INIT", "WINDOW.BIN")[1], jp.file("INIT", "WINDOW.BIN")[1], font,
                                               project / "Pipeline/원본자료/한글패치-인코딩/ff7K(PS).tbl")
        for table in ("item", "weapon", "armor", "accessory", "materia", "ability"):
            block, count = kernel.TABLES[table]
            for index, (a, b) in enumerate(zip(kernel.strings(original[block].data, count), kernel.strings(patched[block].data, count), strict=True)):
                source, current = kernel.original_text(a), kernel.show(b, reading)
                if source is None or current is None or table == "ability" and 128 <= index < 200:
                    continue
                choices = lookup.get(normalize("NFKC", source), {})
                if len(choices) != 1:
                    continue
                target, reference = next(iter(choices.items()))
                if target == current:
                    continue
                seed = {"table": table, "index": index, "discs": [1, 2, 3], "japanese_hex": a.raw.hex(" ").upper(),
                        "patched_hex": b.raw.hex(" ").upper(), "text": target}
                info = workspace._scalar_info(seed, "kernel", None)
                key = workspace._keys([seed], "kernel")[0]
                rows[key] = {"info": info, "value": {"일본어": info["japanese"], "번역문": info["baseline"]}}
                evidence.append({"table": table, "index": index, "japanese": source, "before": current,
                                 "after": target, "official_reference": reference})
    return {"rows": rows, "evidence": evidence}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--project", type=Path, default=Path(__file__).resolve().parents[3])
    cli.add_argument("--through", type=int, required=True)
    cli.add_argument("--freeze", action="store_true")
    cli.add_argument("--prepare", action="store_true")
    args = cli.parse_args()
    if args.freeze:
        print(freeze(args.project, args.through))
    report = scan(args.project, args.through)
    if args.prepare:
        from text import workspace

        plan = prepare_fields(args.project, report)
        plan["kernel_limits"] = prepare_kernel_limits(args.project)
        workspace._write_json(args.project / "codex-lab/번역 작업/반영 기록/translation_import_173.json", plan)
        print(json.dumps(plan["counts"],ensure_ascii=False))
        print(dict(Counter(r["reason"] for r in plan["held"]).most_common(12)))
    print(json.dumps(report["counts"], ensure_ascii=False))
    for key in ("missing", "mismatch", "unknown"):
        values = report[key]
        print(key, dict(Counter((r.get("field") or r["source"]) for r in values).most_common(14)))
        print("examples", json.dumps([{k: r.get(k) for k in
              ("source", "line", "field", "string_id", "location", "japanese", "text")}
              for r in values[:3]], ensure_ascii=False))


if __name__ == "__main__":
    main()
