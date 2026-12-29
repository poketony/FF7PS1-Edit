"""On-demand source coverage audit. This is not part of a normal rebuild."""
import argparse
from collections import Counter, defaultdict
import gzip
from hashlib import sha256
import json
from pathlib import Path
from struct import error
import sys
from unicodedata import normalize

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from common.disc import Disc, image_path
from common import scene_data
from text import chocobo, default_names, field_edits, kernel, menu_catalog, review, scene, tutorial, workspace, world
from text.ff7tools import ff7text


def input_path(project, relative, overlay=None):
    path = overlay / relative if overlay is not None else None
    return path if path is not None and path.is_file() else project / relative


def has_japanese(text):
    return bool(text and review.JAPANESE.search(normalize("NFKC", review.CONTROL.sub("", text))))


def field_rows(project, overlay=None):
    covered = set()
    for path in workspace.field_paths(project / "Pipeline/편집할 파일/FIELD"):
        meta = workspace.metadata_path(path).relative_to(project)
        metadata = json.loads(input_path(project, meta, overlay).read_bytes())
        if metadata.get("unreferenced"):
            continue
        for row in metadata["rows"].values():
            seed = row["seed"]
            if "string_id" in seed:
                covered.update((disc, seed["field"], seed["string_id"]) for disc in seed["discs"])
    if overlay is not None:
        # A recovered field need not have had an editor file before this audit.
        for path in (overlay / "Pipeline/tools/text/metadata/FIELD").glob("*.json"):
            metadata = json.loads(path.read_bytes())
            if metadata.get("unreferenced"):
                continue
            for row in metadata["rows"].values():
                seed = row["seed"]
                if "string_id" in seed:
                    covered.update((disc, seed["field"], seed["string_id"]) for disc in seed["discs"])
    return covered


def executable_coverage(number, japanese, project, overlay=None):
    counts, missing = Counter(), []
    catalogue = {(slot.asset, slot.source_offset): slot for slot in menu_catalog.SLOTS}
    owners = {}
    for owner in menu_catalog.EXTRA_TABLES["source_table_owners"]:
        for index in range(owner["count"]):
            owners[owner["asset"], owner["offset"] + index * owner["size"]] = owner
    for asset in menu_catalog.EXTRA_TABLES["source_tables"]:
        name = asset["asset"]
        key = menu_catalog.asset_path(name, number) if name != "CHOCOBO.BIN" else ("MINI", name)
        raw = japanese.file(*key)[1]
        if raw[8:11] == b"\x1f\x8b\x08":
            raw = gzip.decompress(raw[8:])
        for table in asset["tables"]:
            for index in range(table["count"]):
                at = table["offset"] + index * table["size"]
                data = raw[at:at + table["size"]]
                owner = owners.get((name, at))
                if owner and owner.get("prefix_bytes"):
                    data = data[owner["prefix_bytes"]:]
                text = ff7text.decodeKernel(data, japanese=True)
                counts["source_slots"] += 1
                if not has_japanese(text):
                    counts["original_english_or_empty"] += 1
                    continue
                slot = catalogue.get((name, at))
                if slot:
                    path = input_path(project, Path("Pipeline/편집할 파일") / menu_catalog.edit_path(name), overlay)
                    view = json.loads(path.read_bytes())
                    if slot.japanese not in view:
                        missing.append({"disc": number, "asset": name, "offset": at,
                                        "japanese": text, "reason": "editor key missing"})
                    else:
                        counts["editable_catalogue"] += 1
                elif owner:
                    path = input_path(project, Path("Pipeline/편집할 파일") / owner["view"], overlay)
                    if not path.is_file():
                        missing.append({"disc": number, "asset": name, "offset": at,
                                        "japanese": text, "reason": "owning editor missing"})
                    else:
                        counts["other_build_owner"] += 1
                else:
                    missing.append({"disc": number, "asset": name, "offset": at,
                                    "japanese": text, "reason": "no build owner"})
    return {"disc": number, **counts, "uncovered": missing}


def unused_rows(project, overlay=None):
    view = project / "Pipeline/편집할 파일/FIELD" / workspace.UNUSED_FIELD
    metadata = input_path(project, workspace.metadata_path(view).relative_to(project), overlay)
    if not metadata.is_file():
        return {}
    result = {}
    for info in json.loads(metadata.read_bytes())["rows"].values():
        seed = info["seed"]
        for copy in seed["copies"]:
            entry = seed | copy
            for number in entry["discs"]:
                key = number, entry["field"], entry["string_id"]
                if key in result:
                    raise ValueError(f"duplicate unused source: {key}")
                result[key] = (entry["japanese_hex"], entry["patched_hex"])
    return result


def field_coverage(number, japanese, korean, covered, tutorials, unused, prepared):
    counts, missing = Counter(), []
    called_texts, uncalled_texts = set(), Counter()
    repurposed = []
    for name in sorted(japanese.directory(*japanese.root["FIELD"])):
        if not name.endswith(".DAT"):
            continue
        raw = japanese.file("FIELD", name)[1]
        try:
            layout = review.read_field(raw)
        except (ValueError, IndexError) as error:
            excluded = menu_catalog.EXTRA_TABLES["non_event_fields"].get(name)
            if excluded and sha256(raw).hexdigest() == excluded["sha256"]:
                counts["non_event_assets"] += 1
            else:
                missing.append({"disc": number, "field": name,
                                "reason": f"unclassified event parse failure: {error}"})
            continue
        counts["event_assets"] += 1
        if layout.warning:
            missing.append({"disc": number, "field": name,
                            "reason": f"incomplete event opcode parse: {layout.warning}"})
        target = None
        for index, tokens in enumerate(layout.strings):
            text = review.render(tokens)
            if has_japanese(text) and index not in layout.references:
                uncalled_texts[text] += 1
                key = number, name, index
                if key in covered:
                    continue
                if target is None:
                    target = review.read_field(korean.file("FIELD", name)[1])
                if target.references.get(index):
                    repurposed.append({"field": name, "index": index,
                                       "reason": "Korean-only event repurposes the unused JP slot"})
                elif key not in unused:
                    missing.append({"disc": number, "field": name, "index": index,
                                    "japanese": text, "reason": "unused text has no editor row"})
                elif (review.join_bytes(tokens), review.join_bytes(target.strings[index])) != unused[key]:
                    missing.append({"disc": number, "field": name, "index": index,
                                    "reason": "unused editor source bytes differ"})
                else:
                    counts["unused_editor_copies"] += 1
        if layout.extras:
            for block, extra in enumerate(tutorial.extra_blocks(layout.raw)[3]):
                if extra.startswith(b"AKAO"):
                    counts["music_extra_blocks"] += 1
                    continue
                try:
                    commands = tutorial.commands(extra)
                except ValueError as error:
                    missing.append({"disc": number, "field": name, "block": block,
                                    "reason": f"unclassified extra block: {error}"})
                    continue
                index = 0
                western = any(entry["field"] == name and entry["block"] == block
                              and entry["sha256"] == sha256(extra).hexdigest()
                              for entry in menu_catalog.EXTRA_TABLES["western_tutorials"])
                for op, value in commands:
                    if op != tutorial.TEXT:
                        continue
                    text = ff7text.decodeKernel(value + b"\xff", japanese=not western)
                    if has_japanese(text):
                        counts["tutorial_japanese_lines"] += 1
                        if (number, name, block, index) not in tutorials:
                            missing.append({"disc": number, "field": name, "block": block,
                                            "index": index, "japanese": text, "reason": "no tutorial editor row"})
                    else:
                        counts["tutorial_original_english"] += 1
                    index += 1
        for index, calls in layout.references.items():
            tokens = layout.strings[index] if index < len(layout.strings) else None
            source = review.render(tokens)
            if tokens is None:
                missing.append({"disc": number, "field": name, "index": index,
                                "reason": "called source string is unreadable"})
            elif has_japanese(source):
                called_texts.add(source)
                counts["called_japanese_entries"] += 1
                counts["message_calls"] += len(calls)
                if (number, name, index) not in covered:
                    missing.append({"disc": number, "field": name, "index": index,
                                    "japanese": source, "reason": "no editor row"})
            else:
                counts["original_english_or_controls"] += 1
        # TIN_2..4 fetch status text indirectly, without MES/ASK/MPNAM.
        for field_name, index in field_edits.INDIRECT_STATUS_MESSAGES:
            if name == field_name and has_japanese(review.render(layout.strings[index])):
                called_texts.add(review.render(layout.strings[index]))
                counts["indirect_japanese_entries"] += 1
                if (number, name, index) not in covered:
                    missing.append({"disc": number, "field": name, "index": index,
                                    "reason": "indirect status has no editor row"})
        # Inspect actual Korean event calls too: the old patch sometimes added
        # a call to a Japanese slot that the Japanese events never referenced.
        active = review.read_field(field_edits.restore_split_messages(
            name, prepared.get(name) or korean.file("FIELD", name)[1]))
        for index in active.references.keys() - layout.references.keys():
            if not has_japanese(review.render(layout.strings[index])):
                continue
            composite = field_edits.legacy_composite(number, name, index, layout, active)
            if composite is None or (number, name, index) not in covered:
                missing.append({"disc": number, "field": name, "index": index,
                                "reason": "Korean-only event call has no verified editor mapping"})
            else:
                counts["korean_only_composite_entries"] += 1
    return {"disc": number, **counts,
            "uncalled_japanese_pool_copies": sum(uncalled_texts.values()),
            "uncalled_variants_not_called_elsewhere": len(uncalled_texts.keys() - called_texts),
            "legacy_repurposed_slots": repurposed,
            "uncovered": missing}


def editor_keys(project, overlay=None):
    covered = {kind: set() for kind in workspace.KINDS.values()}
    tutorials = set()
    for relative, kind in workspace.KINDS.items():
        path = project / "Pipeline/편집할 파일" / relative
        metadata = json.loads(input_path(project, workspace.metadata_path(path).relative_to(project), overlay).read_bytes())
        for info in metadata["rows"].values():
            seed = info["seed"]
            for disc in seed.get("discs", (1, 2, 3)):
                if kind == "kernel":
                    key = disc, seed["table"], seed["index"]
                elif kind == "scene":
                    key = disc, seed["scene"], seed["kind"], seed["slot"], seed["actor"], seed["script"]
                elif kind == "world":
                    key = disc, seed["index"]
                else:
                    key = disc, seed.get("kind", "racer"), seed["index"]
                covered[kind].add(key)
    for path in workspace.field_paths(project / "Pipeline/편집할 파일/FIELD"):
        meta = workspace.metadata_path(path).relative_to(project)
        for info in json.loads(input_path(project, meta, overlay).read_bytes())["rows"].values():
            seed = info["seed"]
            if "tutorial_block" in seed:
                tutorials.update((disc, seed["field"], seed["tutorial_block"], seed["tutorial_index"])
                                 for disc in seed["discs"])
    return covered, tutorials


def scalar_coverage(number, japanese, korean, covered, project):
    counts, missing, excluded = Counter(), [], []
    ja, ko = (kernel.archive(d.file("INIT", "KERNEL.BIN")[1]) for d in (japanese, korean))
    for table, (block, count) in kernel.TABLES.items():
        a, b = (kernel.strings(chunks[block].data, count, table == "command") for chunks in (ja, ko))
        for index, (first, second) in enumerate(zip(a, b, strict=True)):
            text = kernel.original_text(first)
            if not has_japanese(text):
                counts["kernel_empty_or_original_english"] += 1
            elif (number, table, index) in covered["kernel"]:
                counts["kernel_editor_rows"] += 1
            elif first.start < 2 * count or second.start < 2 * count:
                excluded.append({"asset": "KERNEL.BIN", "table": table, "index": index,
                                 "japanese": text, "reason": "unused command-0 help points inside pointer table"})
            else:
                missing.append({"asset": "KERNEL.BIN", "table": table, "index": index,
                                "japanese": text, "reason": "no kernel editor row"})
    for index, data in enumerate(scene_data.archive(japanese.file(*scene.ASSET)[1])[2]):
        lines = scene.lines(data)
        developer = scene.developer_scene(lines)
        for key, line in lines.items():
            text = kernel.original_text(line.display_entry())
            if not has_japanese(text):
                counts["scene_empty_or_original_english"] += 1
                continue
            if (number, index, *key) in covered["scene"]:
                counts["scene_editor_rows"] += 1
            elif line.entity_id == 0xFFFF:
                counts["scene_unassigned_entity_slots"] += 1
            elif developer or scene.verdict(line, line, text, index) == "debug_text":
                excluded.append({"asset": "SCENE.BIN", "scene": index, "key": key,
                                 "japanese": text, "reason": "developer/test battle text"})
            else:
                missing.append({"asset": "SCENE.BIN", "scene": index, "key": key,
                                "japanese": text, "reason": "no battle editor row"})
    for index, tokens in enumerate(world.strings(world.module(japanese.file(*world.ASSET)[1]))):
        text = world.display(tokens)
        if not has_japanese(text):
            counts["world_empty_or_original_english"] += 1
        elif (number, index) in covered["world"]:
            counts["world_editor_rows"] += 1
        else:
            missing.append({"asset": "WORLD.BIN", "index": index, "japanese": text,
                            "reason": "no world editor row"})
    raw = chocobo.overlay(japanese.file(*chocobo.ASSET)[1])
    for kind, start, count, stride, size in (chocobo.SPECIAL, chocobo.RACERS):
        for index in range(count):
            text = chocobo.render(raw[start + index * stride:start + index * stride + size])
            if not has_japanese(text):
                counts["chocobo_original_english"] += 1
            elif (number, kind, index) in covered["chocobo"]:
                counts["chocobo_editor_rows"] += 1
            else:
                missing.append({"asset": "CHOCOBO.BIN", "kind": kind, "index": index,
                                "japanese": text, "reason": "no racer editor row"})
    for index, (table, item) in enumerate(chocobo.PRIZE_ITEMS):
        block, count = kernel.TABLES[table]
        entry = kernel.strings(ja[block].data, count)[item]
        at = chocobo.PRIZES[1] + index * chocobo.PRIZES[3]
        if (chocobo.render(raw[at:at + chocobo.PRIZES[4]]) != kernel.original_text(entry)
                or (number, table, item) not in covered["kernel"]):
            missing.append({"asset": "CHOCOBO.BIN", "prize": index, "reason": "kernel prize link missing"})
        else:
            counts["chocobo_linked_kernel_prizes"] += 1
    names, initial = default_names.load(project)
    menu = japanese.file("MENU", "NAMEMENU.MNU")[1]
    for index, (text, _) in enumerate(names):
        at = default_names.MENU_OFFSET + index * default_names.NAME_SIZE
        if ff7text.decodeKernel(menu[at:at + default_names.NAME_SIZE], japanese=True) != text:
            missing.append({"asset": "NAMEMENU.MNU", "name": index, "reason": "default name source differs"})
        else:
            counts["default_name_menu_slots"] += 1
    counts["default_name_initial_slots"] = sum(bool(text) for text, _ in initial)
    return {"disc": number, **counts, "excluded": excluded, "uncovered": missing}


def audit(project, overlay=None):
    covered = field_rows(project, overlay)
    scalars, tutorials = editor_keys(project, overlay)
    unused = unused_rows(project, overlay)
    result = {"source": menu_catalog.EXTRA_TABLES["source"],
              "scope": "JP International executable tables, FIELD calls/tutorials, KERNEL, SCENE, WORLD, CHOCOBO and default names",
              "executable": [], "field": [], "scalar": [],
              "excluded_logic_literals": menu_catalog.EXTRA_TABLES["logic_literals"],
              "scope_exclusions": ["A slot reused for a different Korean-only event is excluded from unused-copy fanout to preserve that event."],
              "roms_or_build_outputs_written": False}
    for number in (1, 2, 3):
        with image_path(project / "OriginalROM-JP", number).open("rb") as stream, image_path(project / "OriginalROM", number).open("rb") as ko:
            japanese, korean = Disc(stream), Disc(ko)
            result["executable"].append(executable_coverage(number, japanese, project, overlay))
            from build.stage import prepared_dialogue

            prepared = prepared_dialogue(project, number, korean, False, True)
            result["field"].append(field_coverage(number, japanese, korean, covered, tutorials, unused, prepared))
            result["scalar"].append(scalar_coverage(number, japanese, korean, scalars, project))
    result["uncovered_count"] = sum(len(row["uncovered"]) for section in ("field", "executable", "scalar")
                                    for row in result[section])
    return result


def slot_bounds(event, graph):
    """Bound an inherited window without choosing a particular actor or branch."""
    from struct import unpack_from
    from text.field_layout import FRAME_HEIGHT, ROW_HEIGHT, script

    sizes = defaultdict(lambda: {(304, 73)})
    rows = defaultdict(set)
    code = event.scriptCode
    for block in graph.values():
        for at in block.instructions:
            if code[at] in (script.Op.WSIZE, script.Op.WSIZW):
                sizes[code[at + 1]].add(unpack_from("<hh", code, at + 6))
            elif code[at] == 0x55:
                rows[code[at + 1]].add(code[at + 2] * ROW_HEIGHT + FRAME_HEIGHT)
    return {slot: (min(w for w, _ in sizes[slot]),
                   min({h for _, h in sizes[slot]} | rows[slot])) for slot in range(4)}


def has_event_header(data):
    from common import lzss

    length = int.from_bytes(data[:4], "little")
    if not 0 < length <= len(data) - 4:
        return False
    try:
        return lzss.decompress(data[4:4 + length])[:4] == b"\x00\x50\x11\x80"
    except (IndexError, ValueError, error):
        return False


def loader_records(disc):
    from struct import iter_unpack
    from font.field_runtime import FIELD_COUNT, FIELD_FILES

    raw = gzip.decompress(disc.file("FIELD", "FIELD.BIN")[1][8:])
    table = raw[FIELD_FILES:FIELD_FILES + FIELD_COUNT * 24]
    return set(iter_unpack("<II16x", table))


def original_scroll(original, layout, index, at, windows):
    """Match the native one-page scrolling layout and the visible ASK cursor range."""
    from text.field_layout import _message_shape, script, script_graph, window_definitions

    if index >= len(original.strings) or not original.strings[index]:
        return False
    rows, _ = _message_shape(layout.strings[index])
    if len(rows) != 1 or rows != _message_shape(original.strings[index])[0]:
        return False
    ask = layout.raw[at] == script.Op.ASK
    length = 7 if ask else 3
    if original.raw[at:at + length] != layout.raw[at:at + length]:
        return False
    source = window_definitions(original, *script_graph(original), audit=True).get(at)
    if not source or source[0] != windows:
        return False
    for _, geometry in windows:
        visible = (geometry[3] - 9) // 16
        if visible < 1 or rows[0] <= visible:
            return False
        if ask:
            first, last = layout.raw[at + 4:at + 6]
            if not 0 <= first <= last < visible:
                return False
    return bool(windows)


def audit_windows(project):
    """Read every published MES/ASK, including rows absent from the edit plan."""
    from build.stage import STEM
    from build.current import RELEASE
    from common.disc import PatchedDisc
    from font.field_runtime import field_font
    from font.stage import advances
    from text.field_layout import BODY_MARGIN, WRAP_MARGIN, message_extent, script_graph, window_definitions

    counts, issues = Counter(), []
    for number in (1, 2, 3):
        patch = project / RELEASE / f"{STEM}-Disc{number}.ppf"
        with (image_path(project / "OriginalROM", number).open("rb") as stream,
              image_path(project / "OriginalROM-JP", number).open("rb") as original):
            disc = PatchedDisc(stream, patch.read_bytes())
            sources = (Disc(original), Disc(stream), disc)
            records = [(src, src.directory(*src.root["FIELD"]), loader_records(src)) for src in sources]
            native = advances(disc.file("INIT", "WINDOW.BIN")[1])
            files = disc.directory(*disc.root["FIELD"])
            dummy = disc.read(*files["DUMMY.DAT"]) if "DUMMY.DAT" in files else None
            for name, (lba, size) in files.items():
                if not name.endswith(".DAT"):
                    continue
                counts["DAT"] += 1
                data = disc.read(lba, size)
                try:
                    layout = None
                    layout = review.read_field(field_edits.restore_split_messages(name, data))
                    _, widths = field_font(layout.raw, {}, native)
                except (ValueError, IndexError, error) as exc:
                    if data == dummy:
                        counts["DUMMY와 동일"] += 1
                        continue
                    if (size == 2048 and layout is None and not has_event_header(data)
                            and all(directory.get(name) in table and src.read(*directory[name]) == data
                                    for src, directory, table in records)):
                        counts["원본 동일 비이벤트 단일 섹터"] += 1
                        continue
                    counts["DAT 판독 불가"] += 1
                    issues.append([number, name, None, "DAT 판독 불가", str(exc)])
                    continue
                if not layout.warning and not any(ref["opcode"] in ("mes", "ask")
                                                  for refs in layout.references.values() for ref in refs):
                    counts["대사창 호출 없음"] += 1
                    continue
                original_layout = None
                causes = defaultdict(set)
                bounds = {}
                try:
                    event, graph = script_graph(layout)
                    definitions = window_definitions(layout, event, graph, causes=causes, audit=True)
                    if any(unknown for _, unknown in definitions.values()):
                        bounds = slot_bounds(event, graph)
                except (ValueError, KeyError, IndexError, error) as exc:
                    counts["창 추적 실패 DAT"] += 1
                    issues.append([number, name, None, "창 추적 실패 DAT", str(exc)])
                    definitions = {}
                if layout.warning:
                    counts["부분 판독 DAT"] += 1
                    issues.append([number, name, None, "부분 판독 DAT", layout.warning])
                for index, refs in layout.references.items():
                    calls = [ref for ref in refs if ref["opcode"] in ("mes", "ask")]
                    if not calls:
                        continue
                    extent_px = message_extent(layout, index, None, widths, {}, False)
                    # Published lines already contain indentation. Exclude optional review padding.
                    needed = (extent_px[0] - BODY_MARGIN + WRAP_MARGIN, extent_px[1]) if extent_px else None
                    for ref in calls:
                        at = 28 + int(ref["script_offset"], 16)
                        windows, unresolved = definitions.get(at, ([], True))
                        sizes = [window[2:] for _, window in windows if window is not None]
                        counts["호출"] += 1
                        reasons = []
                        if unresolved or not sizes or len(sizes) != len(windows):
                            lower = bounds.get(ref["window"])
                            if needed and lower and needed[0] <= lower[0] and needed[1] <= lower[1]:
                                counts["상속 창 최소 크기 이내"] += 1
                            else:
                                reasons.append("창 확인 불가")
                        if not needed:
                            reasons.append("문구 측정 불가")
                        elif any(needed[0] > w or needed[1] > h for w, h in sizes):
                            scroll = False
                            if len(sizes) == len(windows) and all(needed[0] <= w for w, _ in sizes):
                                try:
                                    if original_layout is None:
                                        original_layout = review.read_field(sources[0].file("FIELD", name)[1])
                                    scroll = original_scroll(original_layout, layout, index, at, windows)
                                except (ValueError, KeyError, IndexError, error):
                                    pass
                            reasons.append("일판과 동일한 행 스크롤" if scroll else "범위 초과 후보")
                        if reasons:
                            counts.update(reasons)
                            detail = ref["opcode"]
                            if causes.get(at) or unresolved or len(sizes) != len(windows):
                                why = ", ".join(sorted(causes[at])) or "경로 미확정"
                                detail += f" (창 {ref['window']} · {why})"
                            issues.append([number, name, index, " / ".join(reasons), detail, ref["script_offset"], needed, sizes])
                        else:
                            counts["크기 이내"] += 1
    return dict(counts), issues


def window_report(project):
    import csv
    from io import StringIO

    counts, issues = audit_windows(project)
    report = project / "codex-lab/보고서/발행본-대사창.tsv"
    output = StringIO()
    writer = csv.writer(output, delimiter="\t", lineterminator="\n")
    writer.writerow(["디스크", "필드", "대사 번호", "판정", "호출 또는 사유", "호출 위치", "필요 크기", "창 크기 후보"])
    grouped = defaultdict(list)
    for disc, name, index, reason, detail, *dims in issues:
        offset, need, sizes = dims or ("", None, [])
        minimum = f"{need[0]}×{need[1]}" if need else ""
        windows = ", ".join(f"{w}×{h}" for w, h in sizes)
        grouped[name, index, reason, detail, offset, minimum, windows].append(str(disc))
    for row, discs in sorted(grouped.items(), key=lambda pair: "초과" not in pair[0][2]):
        writer.writerow(["·".join(discs), *row])
    workspace._write_text(report, "\ufeff" + output.getvalue(), newline="")
    return {**counts, "보고서": str(report)}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--project", type=Path, default=Path(__file__).resolve().parents[3])
    cli.add_argument("--output", type=Path)
    args = cli.parse_args()
    result = audit(args.project)
    output = args.output or args.project / "codex-lab/보고서/텍스트-범위-대조.json"
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"uncovered_count": result["uncovered_count"], "report": str(output),
                      "roms_or_build_outputs_written": False}, ensure_ascii=False))
    return int(bool(result["uncovered_count"]))


if __name__ == "__main__":
    raise SystemExit(main())

