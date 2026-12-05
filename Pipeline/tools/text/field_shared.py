"""Share one editable FIELD text pair between disc copies of the same message."""
from collections import defaultdict
import json

from text import workspace


def _groups(rows, view, metadata):
    groups = defaultdict(list)
    for key, row in rows.items():
        info = metadata["rows"][key]
        seed = info["seed"]
        if workspace.SHARED in row or not info["editable"] or "string_id" not in seed:
            continue
        editor_id = workspace._FIELD_ID.fullmatch(key)
        if editor_id is None or int(editor_id["number"]) != seed["string_id"]:
            continue
        pair = view[key]
        layout = json.dumps((info["parts"], info["latin"], seed.get("flexible_layout", False)))
        signature = (seed["field"], seed["string_id"], seed["japanese_hex"],
                     pair["일본어"], pair["번역문"], layout)
        groups[signature].append(key)

    referenced = {row[workspace.SHARED] for row in rows.values() if workspace.SHARED in row}
    shared = {}
    for members in groups.values():
        source = next((key for key in members if key in referenced), members[0])
        for key in members:
            if key != source and key not in referenced:
                shared[key] = source
    return shared


def _render(text, shared):
    _, columns, _ = workspace._field_positions(text)
    edits = []
    for key, source in shared.items():
        start, stop = workspace._field_assignment(text, columns, key, "일본어")
        edits.append((start, stop, f'"공유" = {workspace._toml_string(source)}'))
        start, stop = workspace._field_assignment(text, columns, key, "번역문")
        line_end = text.find("\n", stop)
        if line_end == -1:
            line_end = len(text)
        if not text[stop:line_end].strip():
            stop = min(line_end + 1, len(text))
        edits.append((start, stop, ""))
    return workspace._replace_spans(text, edits)


def share_duplicates(project):
    directory = project / "Pipeline/편집할 파일/FIELD"
    updates = []
    checked = 0
    for path in workspace.field_paths(directory):
        if path.suffix != ".toml":
            continue
        before = path.read_bytes()
        meta_path = workspace.metadata_path(path)
        meta_raw = meta_path.read_bytes()
        metadata = json.loads(meta_raw)
        rows = workspace.parse_view(path, before, expand_shared=False)
        view = workspace.parse_view(path, before)
        original = workspace.compile_view(view, metadata, path.name)
        checked += 1
        shared = _groups(rows, view, metadata)
        if not shared:
            continue
        revised = _render(before.decode("utf-8"), shared)
        reread = workspace.parse_view(path, revised.encode("utf-8"))
        if (view != reread or list(view) != list(reread)
                or original != workspace.compile_view(reread, metadata, path.name)):
            raise ValueError(f"{path.name}: 본문 연결 전후의 대사 또는 빌드 입력이 다릅니다")
        updates.append((path, before, meta_path, meta_raw, revised, shared))

    for path, before, meta_path, meta_raw, _, _ in updates:
        if path.read_bytes() != before or meta_path.read_bytes() != meta_raw:
            raise ValueError(f"{path.name}: 검증 중 바뀐 편집 내용을 보존합니다. 다시 실행하세요.")
    for path, before, meta_path, meta_raw, revised, _ in updates:
        if path.read_bytes() != before or meta_path.read_bytes() != meta_raw:
            raise ValueError(f"{path.name}: 저장 중 바뀐 편집 내용을 보존합니다. 다시 실행하세요.")
        workspace._write_text(path, revised, newline="")
    return {"checked_files": checked, "updated_files": len(updates),
            "shared_pairs": sum(len(set(shared.values())) for *_, shared in updates),
            "linked_ids": sum(len(shared) for *_, shared in updates)}
