"""Import submitted Markdown FIELD translations with a three-way input check."""
import argparse
from collections import Counter, defaultdict
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import re
from struct import error as StructError
from zipfile import ZIP_DEFLATED, ZipFile

from text import draft_import as draft, field_edits, field_layout, field_notes, review, workspace as editor

TARGET = ("교정 후", "정렬안", "번역문", "번역안", "한국어 초안", "제안", "제안 또는 보류 참고안",
          "한국어", "후보", "검토 후보", "보류 후보", "보조안/보존", "잠정안")
PREVIOUS = ("교정 전", "이전 제안")
HELD_COLUMNS = {"후보", "검토 후보", "보류 후보", "보조안/보존", "잠정안", "제안 또는 보류 참고안"}
POSITION = re.compile(r"(?<![A-Z0-9_])([A-Z0-9_]+(?:\.DAT)?)\s*[/·]\s*(\d+)(?![0-9])")
EXPLICIT_HOLD = re.compile(
    r"적용\s*(?:은|을)?\s*보류|문구\s*(?:를|는)?\s*보류|최종\s*(?:문구|어휘|번역|표기)\s*(?:는|를|확정)?\s*보류"
    r"|화자\s*보류|미번역으로\s*유지|번역\s*대상에서\s*제외"
)
WORK_HOLDS = ("final_wording_held", "speaker_review_held", "speaker_judgment_held", "addressee_review_held")
TABLE_META = {"정식 한국어", "정식한국어", "공식 한국어", "공식한국어", "한국어와 사용 근거"}
REPORT = "필드-기계반영-검증.json"
ROLLBACK = "필드-기계반영-되돌리기.zip"


def digest(raw):
    return sha256(raw).hexdigest()


def numbered(paths):
    return sorted(paths, key=lambda path: int(path.name.split("-", 1)[0]))


def tables(documents, known):
    for path, raw in documents:
        headings, header = {}, None
        batch = int(path.name.split("-", 1)[0])
        lines = raw.decode("utf-8-sig").splitlines()
        for lineno, line in enumerate(lines, 1):
            heading = re.match(r"^(#{1,6}) +(.*)", line)
            if heading:
                level = len(heading[1])
                headings = {k: v for k, v in headings.items() if k < level}
                headings[level], header = heading[2], None
                continue
            if not line.strip().startswith("|") or not line.strip().endswith("|"):
                header = None
                continue
            cols = draft.cells(line)
            if lineno < len(lines) and lines[lineno].strip().startswith("|"):
                divider = draft.cells(lines[lineno])
                if len(divider) == len(cols) and all(re.fullmatch(r":?-+:?", c) for c in divider):
                    header = cols if draft.JAPANESE.intersection(cols) else None
                    continue
            if not header or all(re.fullmatch(r":?-+:?", c) for c in cols):
                continue
            row = {"source": path.name, "line": lineno, "batch": batch, "location": cols[0], "outcomes": []}
            if len(cols) != len(header):
                row.update(kind="unreadable", issue="표 열 수가 제목과 일치하지 않음")
                yield row
                continue
            ja_col = next(i for i, c in enumerate(header) if c in draft.JAPANESE)
            proposal = next((c for c in TARGET if c in header), None)
            previous = next((c for c in PREVIOUS if c in header), None)
            notes = " ".join(c for name, c in zip(header, cols, strict=True)
                             if name.startswith(("근거", "판단", "상태", "처리", "제어", "확인")))
            row.update(japanese=draft.visible(cols[ja_col]), proposal=proposal, notes=notes,
                       text=draft.visible(cols[header.index(proposal)]) if proposal else None,
                       previous=draft.visible(cols[header.index(previous)]) if previous else None)
            current_col = next((i for i, c in enumerate(header) if c.startswith(("현재", "현행", "같은ID 현재"))), None)
            raw_current = cols[current_col] if current_col is not None else ""
            disc_label = re.match(r"^(?:Disc\s*|D)([123])\s+", raw_current, re.I)
            row["comparison_disc"] = int(disc_label[1]) if disc_label else None
            row["comparison"] = draft.visible(raw_current[disc_label.end():] if disc_label else raw_current)
            location = row["location"]
            explicit = [(name if name.endswith(".DAT") else name + ".DAT", int(index))
                        for name, index in POSITION.findall(location)]
            explicit = [(name, index) for name, index in explicit if name in known or re.search(re.escape(name) + r"\s*[/·]", location)]
            refs = explicit or draft.field_locations(row | {"headings": list(headings.values())}, known)
            # Explicit file names may include unreadable fields, so they still receive an outcome.
            row["targets"] = list(dict.fromkeys(refs))
            row["shared"] = "공통" in " ".join([location, *headings.values()])
            if TABLE_META.intersection(header):
                kind = "reference"
            elif (any("진형" in c for c in header) or "장면" in header[0]
                  or re.search(r"\b(?:enemy|ability|enemy_message|formation_message)\s*/", location)):
                kind = "scene"
            elif re.search(r"\bT\d+\b", location) or "튜토리얼" in headers_near(headings, header):
                kind = "tutorial"
            elif batch == 38 or "WORLD.BIN" in headers_near(headings, header):
                kind = "world"
            elif re.search(r"\bmpnam\s+0x[0-9a-f]+", location, re.I):
                kind = "field_map_label"
            elif row["targets"]:
                kind = "field"
            elif not proposal:
                kind = "reference"
            else:
                kind = "unresolved"
            row["kind"] = kind
            yield row


def headers_near(headings, header):
    return " ".join(list(headings.values())[-2:] + header[:1])


def evidence(work):
    variants = defaultdict(list)
    for path in work.glob("events-batch-*-proposals.json"):
        match = re.fullmatch(r"events-batch-(\d+)-proposals.json", path.name)
        if not match:
            continue
        values = json.loads(path.read_bytes())
        if isinstance(values, list):
            for item in values:
                if isinstance(item, dict) and "field" in item and "string_id" in item:
                    variants[int(match[1]), item["field"], item["string_id"]].append(item)
    return variants


def comparable(text):
    return draft.comparable(text) if isinstance(text, str) else None


def aliases(raw_japanese, public):
    return editor._aliases(raw_japanese, public)


def public_value(value, mapping):
    # Only a documented source control may be displayed by its public alias.
    return editor._visible(value, mapping) if isinstance(value, str) else None


def matches(a, b):
    return comparable(a) == comparable(b)


def status_for(row, work):
    if row["proposal"] in HELD_COLUMNS or row["batch"] == 202:
        return "보조안·후보·미참조 표"
    if not row["proposal"]:
        return "반영할 번역문 열 없음"
    if EXPLICIT_HOLD.search(row["notes"]):
        return "원고 행에 문구 또는 적용 보류 표시"
    for item in work:
        stage = item.get("status") or ""
        if any(item.get(key) for key in WORK_HOLDS):
            return "원고 검수 기록의 문구·화자·대상 보류"
        if re.search(r"provisional|pending_recorded|pending_CC|needs_official|unverified|unconfirmed|recorded_uncertainty|inactive_scene|unused_scene|without_observed|source_only", stage):
            return "원고 검수 상태 미확정 (" + stage + ")"
    return None


def index_meta(metadata):
    return {(row["seed"]["string_id"], disc): key for key, row in metadata["rows"].items()
            if "string_id" in row["seed"] for disc in row["seed"]["discs"]}


def archive_fields(archive, project, path):
    public = path.relative_to(project).with_suffix(".json").as_posix()
    internal = editor.metadata_path(path).relative_to(project).as_posix()
    if public not in archive.namelist():
        return {}
    old = json.loads(archive.read(public))
    meta = json.loads(archive.read(internal))
    return {(idx, dc): (old[key], meta["rows"][key]["seed"])
            for (idx, dc), key in index_meta(meta).items()}


def add_outcome(row, status, reason=None, **detail):
    row["outcomes"].append(dict(status=status, **({"reason": reason} if reason else {}), **detail))


def native_context(sources, disc, name, index):
    original, base, release, reading, release_reading = sources.field(disc, name)
    if original.warning or base.warning or index >= min(len(original.strings), len(base.strings)):
        raise ValueError("원본 또는 컴파일 기준의 대사표를 확인할 수 없음")
    jp, ko = original.strings[index], base.strings[index]
    if jp is None or ko is None:
        raise ValueError("종료 바이트가 확인된 원본·한글 대사가 없음")
    return original, base, release, reading, release_reading, jp, ko


def output_japanese(seed):
    raw = bytes.fromhex(seed["japanese_hex"])
    return review.render(review.read_string(raw + b"\xff", 0, len(raw) + 1))


def native_guards(index, context, seed=None, *, reference_keys=None, require_identity=False, marked=None):
    original, base, _, _, _, jp, ko = context
    original_refs = original.references.get(index, ())
    edited_refs = base.references.get(index, ())
    if not original_refs or not edited_refs:
        raise ValueError("원본 또는 컴파일 기준에서 대사 호출을 확인할 수 없음")
    kinds = {ref["opcode"] for ref in original_refs}
    if kinds == {"mpnam"}:
        raise ValueError("필드 장소명 표기")
    if kinds - {"mes", "ask"}:
        raise ValueError("일반 필드 대사와 다른 호출이 섞임")
    refs = lambda values: Counter((ref["opcode"], ref["window"]) for ref in values)
    if refs(original_refs) != refs(edited_refs):
        raise ValueError("일판과 한글판의 MES/ASK 참조가 서로 다름")
    if marked is not None and marked:
        original_op = {(ref["opcode"], int(ref["script_offset"], 16)) for ref in original_refs}
        if not marked <= original_op:
            raise ValueError("제출 원고에 적힌 MES/ASK 주소가 원본과 다름")
    if require_identity or len(original.strings) != len(base.strings):
        if reference_keys[0].get(index) != reference_keys[1].get(index):
            raise ValueError("액터·스크립트·호출 순서를 확정할 수 없음")
    if seed is not None:
        if (bytes.fromhex(seed["japanese_hex"]) != b"".join(raw for raw, _ in jp)
                or bytes.fromhex(seed["patched_hex"]) != b"".join(raw for raw, _ in ko)):
            raise ValueError("현재 빌드 가드와 원본 대사 바이트가 다름")
    return original_refs


def controls(text):
    return re.findall(r"(?<!\\)\{[^{}]*\}|[〇△☐✕]", text)


def new_info(sources, disc, name, number, context, current, source):
    original, _, _, _, _, jp, ko = context
    seed = {"field": name, "string_id": number, "discs": [disc],
            "japanese_hex": review.join_bytes(jp), "patched_hex": review.join_bytes(ko)}
    try:
        return editor._field_info(seed, sources, emit=False)
    except ValueError:
        template, spans, labels = field_edits.rewrite_template(jp, ko, {}, True, True, True)
        if not spans:
            raise ValueError("일판 템플릿에 편집 가능한 본문이 없음")
        mapping = editor._aliases(source, review.render(template, labels) or "")
        parts, pos = [], 0
        for span in spans:
            parts.extend((editor._visible(review.render(template[pos:span.start], labels), mapping), None))
            pos = span.stop
        parts.append(editor._visible(review.render(template[pos:], labels), mapping))
        seed.update(japanese_layout=True, japanese_parentheses=True, allow_empty_runs=True)
        return {"japanese": public_value(source, mapping), "parts": parts, "baseline": public_value(current, mapping),
                "latin": review.LATIN.findall(review.CONTROL.sub("", source)),
                "seed": seed, "emit": False, "editable": True}


def actual_compile(key, info, value, contexts):
    """Check the user's editable format and the native size guard for new line breaks."""
    if not info.get("editable", False):
        raise ValueError("보호된 원문 또는 대응 미확인")
    compiled = editor.compile_view({key: value}, {"kind": "field", "rows": {key: info}}, key)
    if not compiled:
        raise ValueError("컴파일 입력에 반영할 대사가 생성되지 않음")
    field_edits.group_manifest(compiled)
    seed = compiled[0]
    if seed.get("line_reflow"):
        index = seed["string_id"]
        for context in contexts:
            base = context[1]
            calls = base.references.get(index, ())
            candidates = {at for address, uses in field_layout.ordinary_windows(base, {index}).items()
                          if field_layout.ordinary_geometry(base, address) is not None for at, _ in uses}
            if not calls or any(ref["opcode"] != "mes" or 28 + int(ref["script_offset"], 16) not in candidates
                                for ref in calls):
                raise ValueError("자동 조정이 제외된 창에서 줄 수 변경")
    return seed


def correction_choices(candidates):
    unique = {comparable(candidate["value"]) for candidate in candidates}
    if len(unique) <= 1:
        return candidates, []
    # A correction can supersede a specific previous wording, never merely a later file.
    replaced = {comparable(c["previous"]) for c in candidates if c["previous"] is not None
                and not matches(c["previous"], c["value"])}
    remaining = [c for c in candidates if comparable(c["value"]) not in replaced]
    if not remaining or len({comparable(c["value"]) for c in remaining}) != 1:
        return [], []
    winner = remaining[0]
    if any(not matches(c["value"], winner["value"]) and not any(
            matches(c["value"], n["previous"]) and matches(n["value"], winner["value"]) for n in remaining)
           for c in candidates):
        return [], []
    return remaining, [c for c in candidates if c not in remaining]


def analyse_file(path, source_rows, old_md, previous, frozen, work, sources, supported):
    raw, meta_path = path.read_bytes(), editor.metadata_path(path)
    meta_raw = meta_path.read_bytes()
    view, metadata = editor.parse_view(path, raw), json.loads(meta_raw)
    changed, edit_index = {}, index_meta(metadata)
    name = path.stem
    rows_by_index = defaultdict(list)
    for row, index in source_rows:
        rows_by_index[index].append(row)
    for index, rows in rows_by_index.items():
        discs = sorted({disc for i, disc in edit_index if i == index} or {1, 2, 3})
        groups = defaultdict(list)
        details = {}
        for disc in discs:
            key = edit_index.get((index, disc))
            info = metadata["rows"].get(key)
            context = None
            # Existing keys and source guards suffice to identify equal/held public inputs.
            if info is not None:
                japanese = output_japanese(info["seed"])
                current = view[key]["번역문"]
            else:
                try:
                    context = native_context(sources, disc, name, index)
                    jp, release, reading = context[5], context[2], context[4]
                    japanese = review.render(jp)
                    current = (review.render(release.strings[index], reading)
                               if index < len(release.strings) else None)
                    if current is None or editor.UNMAPPED.search(current):
                        raise ValueError("배포판의 기존 문구를 확정할 수 없음")
                except (ValueError, IndexError, KeyError, StructError) as exc:
                    for row in rows:
                        add_outcome(row, "보류", str(exc), field=name, string_id=index, discs=[disc])
                    continue
            if japanese is None:
                for row in rows:
                    add_outcome(row, "보류", "일본어를 읽을 수 없음", field=name, string_id=index, discs=[disc])
                continue
            mapping = aliases(japanese, info["japanese"] if info else japanese)
            raw_source = public_value(japanese, mapping)
            public_source = info["japanese"] if info else raw_source
            if not matches(raw_source, public_source):
                for row in rows:
                    add_outcome(row, "보류", "편집 파일의 일본어와 원본 바이트의 대응 불일치",
                                field=name, string_id=index, discs=[disc], key=key)
                continue
            slot = key or f"{index:03d}-D{disc}"
            details[disc] = (slot, info, context, current, mapping, japanese)
            for row in rows:
                output = {"field": name, "string_id": index, "discs": [disc], "key": slot}
                if not matches(public_value(row["japanese"], mapping), public_source):
                    add_outcome(row, "보류", "일본어 원문 불일치 또는 디스크 변형", **output)
                    continue
                candidate = public_value(row["text"], mapping)
                evidence_rows = work.get((row["batch"], name, index), ())
                classes = {item.get("classification") for item in evidence_rows}
                excluded = classes & {"development-menu-label-or-test-dialogue", "disc-transition-save-system",
                                      "nontext-font-repertoire-reference", "English-code-numeric-preservation"}
                if excluded:
                    add_outcome(row, "범위 밖", "개발 메뉴·시험·디스크 시스템 또는 원형 보존 분류 (" +
                                ", ".join(sorted(excluded)) + ")", **output)
                    continue
                if "unnamed-monologue-reachability-unresolved" in classes:
                    add_outcome(row, "보류", "호출의 도달 여부가 원고에서 미확인 상태", **output)
                    continue
                if any(item.get("original_references") and not isinstance(item["original_references"], dict)
                       and all(ref.get("opcode") == "mpnam" for ref in item["original_references"] if isinstance(ref, dict))
                       for item in evidence_rows if isinstance(item.get("original_references"), list)):
                    add_outcome(row, "범위 밖", "필드 장소명 표기", **output)
                    continue
                hold = status_for(row, evidence_rows)
                if hold:
                    add_outcome(row, "보류", hold, **output)
                    continue
                if not candidate or not review.JAPANESE.search(review.CONTROL.sub("", japanese)):
                    add_outcome(row, "범위 밖", "원래 영어·숫자·제어 전용 또는 빈 문구", **output)
                    continue
                groups[disc].append({"row": row, "value": candidate, "output": output, "work": evidence_rows,
                                     "previous": public_value(row["previous"], mapping)})

        accepted = {}
        for disc, candidates in groups.items():
            key, info, context, current, mapping, japanese = details[disc]
            winners, superseded = correction_choices(candidates)
            if not winners:
                for c in candidates:
                    add_outcome(c["row"], "충돌", "같은 대사에 서로 다른 제출 번역이 있음",
                                current=current, submitted=c["value"], **c["output"])
                continue
            for c in superseded:
                add_outcome(c["row"], "검수본 유지", "전후 문구가 지정된 명시 교정으로 대체됨", **c["output"])

            candidate = winners[0]["value"]
            for winner in winners:
                if winner["row"]["previous"] is not None:
                    break
            row = winner["row"]
            output = winner["output"]
            if matches(candidate, current):
                for c in winners:
                    add_outcome(c["row"], "동일", **c["output"])
                continue
            frozen_variant = frozen.get((index, disc))
            base_text = frozen_variant[0]["번역문"] if frozen_variant and matches(
                public_value(frozen_variant[0]["일본어"], mapping), public_value(japanese, mapping)) else None
            prior = public_value(previous.get((name, index, disc)), mapping)
            prior_md = {comparable(public_value(value, mapping)) for value in old_md.get((name, index), ())}
            current_md = comparable(candidate) in prior_md
            explicit = any(matches(c["previous"], current) for c in winners if c["previous"] is not None)
            published_base = set()
            for c in winners:
                for ev in c["work"]:
                    if (matches(public_value(ev.get("japanese"), mapping), public_value(japanese, mapping))
                            and matches(public_value(ev.get("text"), mapping), candidate)):
                        ev_current = ev.get("current_by_disc", {})
                        if isinstance(ev_current, dict) and isinstance(ev_current.get(str(disc)), str):
                            published_base.add(comparable(public_value(ev_current[str(disc)], mapping)))
                recorded = c["row"]
                if recorded["comparison_disc"] == disc and recorded["comparison"]:
                    published_base.add(comparable(public_value(recorded["comparison"], mapping)))
            unchanged = base_text is not None and matches(current, public_value(base_text, mapping))
            matched_release = comparable(current) in published_base
            old_applied = prior is not None and matches(current, prior)

            if not explicit and not unchanged and (current_md or prior is not None and matches(candidate, prior)):
                for c in winners:
                    add_outcome(c["row"], "검수본 유지", "현재 문구가 과거 입력과 다르고 제출본의 우선 적용 근거가 없음",
                                baseline=base_text, previous_plan=prior, current=current, submitted=candidate, **c["output"])
                continue
            if not (explicit or unchanged or matched_release
                    or old_applied and (comparable(prior) in prior_md or not prior_md)):
                for c in winners:
                    add_outcome(c["row"], "충돌", "현재 수정과 제출 원고를 같은 기준에서 확정할 수 없음",
                                baseline=base_text, previous_plan=prior, current=current, submitted=candidate, **c["output"])
                continue

            try:
                context = context or native_context(sources, disc, name, index)
                marked = {(op.lower(), int(value, 16)) for op, value in
                          re.findall(r"\b(mes|ask)\s+(0x[0-9a-f]+)", row["location"], re.I)}
                if (disc, name, index) in sources.blocked and info is None:
                    raise ValueError("기존 추출 경고에서 참조 미확인")
                refs = native_guards(index, context, info["seed"] if info else None,
                                     reference_keys=sources.reference_maps[disc, name],
                                     require_identity=info is None, marked=marked)
                if not info:
                    info = new_info(sources, disc, name, index, context, current, japanese)
                    new_aliases = aliases(japanese, info["japanese"])
                    candidate = public_value(row["text"], new_aliases)
                    current = public_value(current, new_aliases)
                if controls(current) != controls(candidate):
                    raise ValueError("현재의 페이지·이름·색상·대기·변수 제어와 원고가 서로 다름")
                if any(ref["opcode"] == "ask" for ref in refs):
                    layout = lambda value: [(len(line) - len(line.lstrip(" "))) for line in value.split("\n")]
                    if layout(current) != layout(candidate):
                        raise ValueError("선택지 줄 수 또는 들여쓰기가 다름")
                value = {"일본어": info["japanese"], "번역문": candidate}
                seed = actual_compile(key, info, value, [context])
                characters = "".join(seed.get("rewrite_runs", ())).replace("{NEW}", "").replace("\n", "")
                absent = set(characters) - supported[disc]
                if absent:
                    raise ValueError("현재 필드 문자표에 글리프 없음 (" + "".join(sorted(absent)) + ")")
                accepted[disc] = (key, info, value, winners, context)
            except (ValueError, KeyError, IndexError, StructError) as exc:
                status = "범위 밖" if str(exc) == "필드 장소명 표기" else "보류"
                for c in winners:
                    add_outcome(c["row"], status, str(exc), **c["output"])

        by_key = defaultdict(list)
        for disc, item in accepted.items():
            by_key[item[0]].append((disc, item))
        for key, changes in by_key.items():
            _, (key, info, value, _, _) = changes[0]
            kinds = {comparable(item[2]["번역문"]) for _, item in changes}
            complete = {disc for disc, _ in changes} == set(info["seed"]["discs"])
            if not complete:
                # A shared existing TOML ID may be updated only if all its discs agree or already match.
                for disc in set(info["seed"]["discs"]) - {disc for disc, _ in changes}:
                    if not matches(view[key]["번역문"], value["번역문"]):
                        break
                else:
                    complete = True
            if len(kinds) != 1 or not complete:
                for _, item in changes:
                    for c in item[3]:
                        add_outcome(c["row"], "충돌", "한 TOML ID를 공유하는 디스크의 반영 결과가 서로 다름", **c["output"])
                continue
            actual_compile(key, info, value, [item[4] for _, item in changes])
            changed[key] = {**view.get(key, {}), **value}
            if key not in view:
                metadata["rows"][key] = info
            for _, item in changes:
                for c in item[3]:
                    add_outcome(c["row"], "반영", **c["output"])

    if not changed:
        return None
    merged = view | changed
    field_edits.group_manifest(editor.compile_view(merged, metadata, path.name))
    notes = field_notes.window_notes(sources, name, metadata, merged) if view.keys() != merged.keys() else None
    return {"path": path, "raw": raw, "meta_path": meta_path, "meta_raw": meta_raw,
            "view": merged, "meta": metadata, "notes": notes, "changed": list(changed)}


def snapshot_hashes(project, paths):
    extra = [path for path in (project / "빌드 결과").iterdir() if path.is_file()]
    edit_root = project / "Pipeline/편집할 파일"
    extra.extend(path for path in edit_root.rglob("*") if path.is_file() and path.parent != edit_root / "FIELD"
                 and path.suffix.lower() in {".json", ".png", ".srt", ".toml"})
    return {path: digest(path.read_bytes()) for path in {*paths, *extra}}


def run(project, apply):
    project = project.resolve()
    public = project / "Pipeline/편집할 파일/FIELD"
    files = {path.stem: path for path in editor.field_paths(public) if path.suffix == ".toml"}
    output = project / "codex-lab/번역 작업/outputs"
    archive = draft.snapshot_path(project, 173)
    md = [(path, path.read_bytes()) for path in numbered(output.glob("*.md"))]
    known = files.keys()
    source_rows = list(tables(md, known))
    by_field = defaultdict(list)
    for row in source_rows:
        if row["kind"] == "field":
            if len(row["targets"]) > 1 and not row["shared"]:
                add_outcome(row, "보류", "하나의 행이 여러 필드로 읽혀 반영 좌표가 불명확", targets=row["targets"])
                continue
            for name, index in row["targets"]:
                if name not in files:
                    add_outcome(row, "보류", "현재 편집 TOML 없음", field=name, string_id=index)
                else:
                    by_field[name].append((row, index))
        elif row["kind"] in ("unresolved", "unreadable"):
            add_outcome(row, "보류", row.get("issue", "분류·필드 좌표 미확인"))
        else:
            add_outcome(row, "범위 밖", row["kind"])
    previous = {(r["field"], r["string_id"], v["disc"]): v["value"]["번역문"]
                for r in json.loads((project / "codex-lab/번역 작업/반영 기록/translation_import_173.json").read_bytes())["fields"]
                for v in r["variants"]}
    work = evidence(project / "codex-lab/번역 작업/work")
    initial = snapshot_hashes(project, [*[p for p, _ in md], *files.values(), *[editor.metadata_path(p) for p in files.values()]])
    for path in files.values():
        field_edits.load_manifest(path)
    pending = []
    with ZipFile(archive) as prior, editor.Sources(project) as sources:
        supported = {}
        for number in (1, 2, 3):
            jp, _, _, native, _, _, _ = sources.disc(number)
            extended, _, _ = field_edits.with_japanese_capitals(sources.font, jp.file("INIT", "WINDOW.BIN")[1])
            supported[number] = set(native) | set(extended)
        former_md = defaultdict(set)
        old_names = [n for n in prior.namelist() if n.startswith("번역 작업/outputs/") and n.endswith(".md")]
        for r in tables([(Path(n), prior.read(n)) for n in old_names], known):
            if r["kind"] == "field" and r["text"] is not None:
                for target in r["targets"]:
                    former_md[target].add(r["text"])
        for count, (name, rows) in enumerate(sorted(by_field.items()), 1):
            path = files[name]
            plan = analyse_file(path, rows, former_md, previous, archive_fields(prior, project, path),
                                work, sources, supported)
            if plan:
                pending.append(plan)
            sources.clear_fields()
            if count % 50 == 0:
                print(f"{count}/{len(by_field)} FIELD 파일 대조", flush=True)
    for row in source_rows:
        if not row["outcomes"]:
            raise ValueError(f'{row["source"]}:{row["line"]}: 반영 판정 누락')

    counts = Counter()
    outcomes = Counter()
    by_document = defaultdict(Counter)
    for row in source_rows:
        statuses = {v["status"] for v in row["outcomes"]}
        result = next(iter(statuses)) if len(statuses) == 1 else "복합"
        counts[result] += 1
        by_document[row["source"]][result] += 1
        outcomes.update(v["status"] for v in row["outcomes"])
    report = {
        "range": {"first": md[0][0].name, "last": md[-1][0].name, "documents": len(md),
                  "source_sha256": {path.name: digest(raw) for path, raw in md}},
        "source_table_rows": len(source_rows), "rows_by_result": dict(counts), "destinations_by_result": dict(outcomes),
        "planned_files": len(pending), "planned_toml_rows": sum(len(plan["changed"]) for plan in pending),
        "per_document": {path.name: dict(by_document[path.name]) for path, _ in md},
        "rows": [{k: v for k, v in row.items() if k in ("source", "line", "location", "kind", "outcomes")}
                 for row in source_rows],
    }
    print(json.dumps({k: v for k, v in report.items() if k in (
        "source_table_rows", "rows_by_result", "destinations_by_result", "planned_files", "planned_toml_rows")},
        ensure_ascii=False), flush=True)
    if not apply:
        return report

    archive_path = project / "codex-lab/보고서" / ROLLBACK
    report_path = archive_path.with_name(REPORT)
    if archive_path.exists() or report_path.exists():
        raise ValueError("이전 필드 반영 보고서 또는 되돌리기 파일이 이미 있습니다")
    for path, signature in initial.items():
        if digest(path.read_bytes()) != signature:
            raise ValueError(f"{path.name}: 대조 중 파일이 변경되어 현재 파일을 보존합니다")
    changed_paths = set()
    with ZipFile(archive_path, "x", compression=ZIP_DEFLATED, compresslevel=9) as saved:
        for plan in pending:
            saved.writestr(plan["path"].relative_to(project).as_posix(), plan["raw"])
            changed_paths.add(plan["path"])
            if json.loads(plan["meta_raw"]) != plan["meta"]:
                saved.writestr(plan["meta_path"].relative_to(project).as_posix(), plan["meta_raw"])
                changed_paths.add(plan["meta_path"])
    written = {}
    try:
        for plan in pending:
            path, metadata_path = plan["path"], plan["meta_path"]
            if path.read_bytes() != plan["raw"] or metadata_path.read_bytes() != plan["meta_raw"]:
                raise ValueError(f"{path.name}: 반영 중 바뀐 파일이 있어 보존합니다")
            editor.write_view(path, plan["view"], window_notes=plan["notes"])
            written[path] = path.read_bytes()
            if metadata_path in changed_paths:
                editor._write_json(metadata_path, plan["meta"])
                written[metadata_path] = metadata_path.read_bytes()
            if (editor.read_view(path) != plan["view"] or editor.read_manifest(path) !=
                    editor.compile_view(plan["view"], plan["meta"], path.name)):
                raise ValueError(f"{path.name}: 반영 직후 읽기 또는 컴파일 결과가 계획과 다릅니다")
            if not set(editor._field_positions(plan["raw"].decode())[0]) <= set(editor._field_positions(path.read_bytes().decode())[0]):
                raise ValueError(f"{path.name}: 기존 대사 ID가 사라졌습니다")
            if plan["notes"] is None:
                old_text, new_text = [content.decode() for content in (plan["raw"], path.read_bytes())]
                marks = lambda text: [text[a:b] for a, b in editor._field_positions(text)[2]]
                if marks(old_text) != marks(new_text):
                    raise ValueError(f"{path.name}: 창 주석이 바뀌었습니다")

        compiled = Counter()
        for path in files.values():
            for number, assets in field_edits.load_manifest(path).items():
                compiled[number] += sum(len(values) for values in assets.values())
        for path, signature in initial.items():
            if path not in changed_paths and digest(path.read_bytes()) != signature:
                raise ValueError(f"{path.name}: 비대상 파일이 변경되었습니다")
    except (Exception, KeyboardInterrupt):
        with ZipFile(archive_path) as recovery:
            for path, after in reversed(written.items()):
                if path.read_bytes() == after:
                    editor._write_text(path, recovery.read(path.relative_to(project).as_posix()).decode("utf-8"), newline="")
        raise
    report.update(applied=True, checkpoint=archive_path.name, compiled_rows_by_disc=dict(compiled),
                  unchanged_files_verified=len(initial) - len(changed_paths),
                  changed_files=[path.relative_to(project).as_posix() for path in sorted(changed_paths)])
    editor._write_json(report_path, report)
    return report


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--project", type=Path, default=Path(__file__).resolve().parents[3])
    cli.add_argument("--apply", action="store_true", help="대사가 대조된 FIELD TOML만 갱신")
    cli.add_argument("--preview", type=Path, help="검토용 판정 결과를 지정한 파일에 저장")
    args = cli.parse_args()
    report = run(args.project, args.apply)
    if args.preview:
        args.preview.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
