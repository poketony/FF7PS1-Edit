EDITED = "편집할 파일"
WORK = "codex-lab/보고서"


def text_inputs(project):
    from text.workspace import KINDS, UNUSED_FIELD, field_paths

    pipeline = project / "Pipeline"
    edited = pipeline / EDITED
    fields = field_paths(edited / "FIELD")
    unused = edited / "FIELD" / UNUSED_FIELD
    if unused.is_file():
        fields.append(unused)
    # Discovery alone would silently drop the same missing file from both lists.
    expected = {p.stem for p in (pipeline / "tools/text/metadata/FIELD").glob("*.json")}
    missing = expected - {p.stem for p in fields}
    if missing or not fields:
        raise ValueError("FIELD 편집 파일 누락 " + (", ".join(sorted(missing)) or str(edited / "FIELD")))
    return {"field_edits": fields, **{kind + "_edits": edited / path for path, kind in KINDS.items()}}
