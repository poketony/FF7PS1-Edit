"""Annotate the actual field editing files with build-time window exclusions."""
from collections import Counter, defaultdict
import json
from struct import error

from text import field_layout, review, workspace
from text.field_edits import restore_split_messages


WIDTH_ONLY = "가로만 자동 조정"


def _disc_reasons(sources, number, name, manifest):
    try:
        _, ko, _, _, _, _, prepared = sources.disc(number)
        data = prepared.get(name) or ko.file("FIELD", name)[1]
        layout = review.read_field(restore_split_messages(name, data))
    except (KeyError, ValueError, IndexError, error):
        return None

    if layout.warning:
        return None
    groups, exclusions = field_layout.window_usage(layout, include_choices=True)
    fixed = {adjacent[0] for edit in manifest if number in edit["discs"] and "string_id" in edit and
             (edit.get("window_size") or edit.get("window_width"))
             for ref in layout.references.get(edit["string_id"], ())
             if (adjacent := review.adjacent_window(layout, ref)) is not None}

    reasons = defaultdict(set)
    for address, uses in groups.items():
        reason = ""
        if address in fixed:
            reason = "수동 고정 크기"
        elif field_layout.ordinary_geometry(layout, address) is None:
            reason = "창 크기·위치 확인 불가"
        elif field_layout.width_only_group(layout, uses, exclusions):
            reason = WIDTH_ONLY
        for at, _ in uses:
            exclusions[at] = reason
    for index, refs in layout.references.items():
        reasons[index] = {("장소명" if ref["opcode"] == "mpnam"
                           else exclusions.get(28 + int(ref["script_offset"], 16), "창 설정 확인 불가"))
                          for ref in refs}
    return reasons


def _display(reasons):
    if reasons == {""}:
        return "자동 조정 가능"
    excluded = " · ".join(sorted(reasons - {"", WIDTH_ONLY}))
    if not excluded:
        return WIDTH_ONLY if reasons == {WIDTH_ONLY} else "호출에 따라 가로만 자동 조정"
    if reasons & {"", WIDTH_ONLY}:
        return "일부 호출만 자동 조정 (" + excluded + ")"
    return excluded + " · 자동 조정 제외"


def window_notes(sources, name, metadata, view):
    manifest = workspace.compile_view(view, metadata, name)
    discs = {disc for row in metadata["rows"].values() if "string_id" in row["seed"] for disc in row["seed"]["discs"]}
    uses = {number: _disc_reasons(sources, number, name, manifest) for number in sorted(discs)}
    notes = {}
    for key, row in metadata["rows"].items():
        seed = row["seed"]
        if "tutorial_block" in seed:
            notes[key] = "별도 튜토리얼 · 자동 조정 제외"
            continue
        by_status = defaultdict(list)
        for disc in seed["discs"]:
            reasons = uses[disc]
            status = ({"창 설정 확인 불가"} if reasons is None else
                      reasons.get(seed["string_id"], {"필드 대사창 호출 확인 안 됨"}))
            by_status[_display(status)].append(str(disc))
        if by_status.keys() == {"자동 조정 가능"}:
            continue
        if len(by_status) == 1:
            notes[key] = next(iter(by_status))
        else:
            notes[key] = " / ".join("디스크 " + "·".join(disc_ids) + " " + status
                                    for status, disc_ids in by_status.items())
    return notes


def annotate_fields(project):
    directory = project / "Pipeline/편집할 파일/FIELD"
    pending = []
    counts = Counter()
    with workspace.Sources(project) as sources:
        for path in workspace.field_paths(directory):
            if path.suffix != ".toml":
                continue
            raw = path.read_bytes()
            meta_path = workspace.metadata_path(path)
            meta_raw = meta_path.read_bytes()
            metadata = json.loads(meta_raw)
            view = workspace.parse_view(path, raw)
            notes = window_notes(sources, path.stem, metadata, view)
            text = workspace.render_window_notes(raw.decode("utf-8"), notes)
            annotated = workspace.parse_view(path, text.encode("utf-8"))
            if (view != annotated or workspace.compile_view(annotated, metadata, path.name) != workspace.read_manifest(path)
                    or workspace.render_window_notes(raw.decode("utf-8"), {}) != workspace.render_window_notes(text, {})
                    or workspace.render_window_notes(text, notes) != text):
                raise ValueError(f"{path.name}: 주석 전후의 원문·번역문 또는 컴파일 입력이 다릅니다")
            counts.update(files=1, rows=len(view), annotated_rows=len(notes))
            if raw != text.encode("utf-8"):
                pending.append((path, raw, meta_path, meta_raw, text))
    for path, raw, meta_path, meta_raw, _ in pending:
        if path.read_bytes() != raw or meta_path.read_bytes() != meta_raw:
            raise ValueError(f"{path.name}: 검증 중 바뀐 편집 파일을 보존합니다. 주석 갱신을 다시 실행하세요.")
    for path, raw, meta_path, meta_raw, text in pending:
        if path.read_bytes() != raw or meta_path.read_bytes() != meta_raw:
            raise ValueError(f"{path.name}: 갱신 중 바뀐 편집 파일을 보존합니다.")
        workspace._write_text(path, text, newline="")
    return dict(counts, updated_files=len(pending))
