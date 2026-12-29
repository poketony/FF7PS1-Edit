"""Extract uncalled FIELD strings into one explicitly marked editing file."""
import argparse
import json
from pathlib import Path
import sys
from unicodedata import normalize

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from text import field_edits, review, workspace


RELATIVE = Path("Pipeline/편집할 파일/FIELD") / workspace.UNUSED_FIELD


def compact_copies(seed):
    # Source guards are inherited from the seed unless this slot differs.
    for copy in seed["copies"]:
        for name in ("japanese_hex", "patched_hex"):
            if copy.get(name) == seed[name]:
                del copy[name]


def source_rows(project):
    existing = set()
    for path in workspace.field_paths(project / "Pipeline/편집할 파일/FIELD"):
        metadata = json.loads(workspace.metadata_path(path).read_bytes())
        for info in metadata["rows"].values():
            seed = info["seed"]
            if "string_id" in seed:
                existing.update((disc, seed["field"], seed["string_id"]) for disc in seed["discs"])
    with workspace.Sources(project) as sources:
        for number in (1, 2, 3):
            japanese, korean, _, _, reading, _, _ = sources.disc(number)
            files = japanese.directory(*japanese.root["FIELD"]).keys() & korean.directory(*korean.root["FIELD"]).keys()
            for name in sorted(files):
                if not name.endswith(".DAT"):
                    continue
                try:
                    jp = review.read_field(japanese.file("FIELD", name)[1])
                    ko = review.read_field(korean.file("FIELD", name)[1])
                except (ValueError, IndexError):
                    continue
                if jp.warning or ko.warning:
                    raise ValueError(f"{name}: cannot classify unused text with an incomplete event parse")
                for index, source in enumerate(jp.strings):
                    if ((number, name, index) in existing or jp.references.get(index) or ko.references.get(index)
                            or source is None):
                        continue
                    text = review.render(source)
                    if not review.JAPANESE.search(review.CONTROL.sub("", text)):
                        continue
                    if index >= len(ko.strings) or ko.strings[index] is None:
                        raise ValueError(f"{name} #{index}: the unused Korean pointer needs recovery")
                    original = review.join_bytes(source)
                    patched = review.join_bytes(ko.strings[index])
                    current = review.render(ko.strings[index], reading)
                    baseline = "" if (original == patched or workspace.UNMAPPED.search(current or "")) else current
                    yield {"field": name, "string_id": index, "discs": [number],
                           "japanese_hex": original, "patched_hex": patched, "baseline": baseline or ""}
            print(f"Disc {number}: unused FIELD source strings inspected", flush=True)


def prepare(project, output_project=None):
    target = output_project or project
    path = target / RELATIVE
    meta_path = workspace.metadata_path(path)
    if path.exists() or meta_path.exists():
        raise ValueError("미사용 대사 편집 파일이 이미 있습니다. 기존 원고를 보존하므로 자동으로 덮어쓰지 않습니다.")
    groups = {}
    for copy in source_rows(project):
        raw = bytes.fromhex(copy["japanese_hex"]) + b"\xff"
        source = review.read_string(raw, 0, len(raw))
        japanese = review.render(source)
        aliases = workspace._aliases(japanese, copy["baseline"])
        _, spans, _ = field_edits.unreferenced_template(source)
        parts, at = [], 0
        for span in spans:
            parts.extend((workspace._visible(review.render(source[at:span.start]), aliases), None))
            at = span.stop
        parts.append(workspace._visible(review.render(source[at:]), aliases))
        shown = workspace._visible(japanese, aliases)
        baseline = workspace._visible(copy.pop("baseline"), aliases)
        latin = review.LATIN.findall(normalize("NFKC", review.CONTROL.sub("", japanese)))
        identity = json.dumps((shown, baseline, parts, latin), ensure_ascii=False)
        info = groups.setdefault(identity, {"japanese": shown, "baseline": baseline, "parts": parts,
                                            "latin": latin, "copies": {}})
        key = tuple(copy[k] for k in ("field", "string_id", "japanese_hex", "patched_hex"))
        if key in info["copies"]:
            info["copies"][key]["discs"].extend(copy["discs"])
        else:
            info["copies"][key] = copy
    view, rows, comments = {}, {}, []
    for index, (_, info) in enumerate(sorted(groups.items()), 1):
        key = f"U{index:04d}"
        copies = list(info.pop("copies").values())
        first = copies[0]
        seed = {**first, "copies": copies, "unreferenced": True, "japanese_layout": True,
                "flexible_layout": True, "rewrite_runs": []}
        compact_copies(seed)
        rows[key] = {**info, "seed": seed, "editable": True, "emit": False}
        view[key] = {"일본어": info["japanese"], "번역문": info["baseline"]}
        locations = ", ".join(f'{c["field"]} #{c["string_id"]}' for c in copies[:3])
        comments.append(f"# 미사용 대사 | {locations} | 복사본 {sum(len(c['discs']) for c in copies)}곳\n"
                        + workspace.format_field_view({key: view[key]}))
    metadata = {"version": 1, "kind": "field", "unreferenced": True, "rows": rows}
    if workspace.compile_view(view, metadata, path.name):
        raise ValueError("unchanged unused editor would change the game")
    header = ("# 미사용 대사 — 이벤트에서 호출하지 않는 문자열\n"
              "# 같은 원문·기존 문구를 묶었습니다. 수정하면 확인된 미사용 복사본에 반영됩니다.\n"
              "# 빈 번역 칸은 일본어가 남았거나 판독되지 않은 항목입니다. 채우기 전에는 기존 데이터를 유지합니다.\n"
              "# 이름·수치·색상 태그를 유지하세요. 줄바꿈과 페이지는 번역문 안에서 조정할 수 있습니다.\n\n")
    workspace._write_text(path, header + "\n".join(comments), newline="\n")
    meta_path.parent.mkdir(parents=True, exist_ok=True)
    meta_path.write_text(json.dumps(metadata, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
    return {"groups": len(rows), "copies": sum(len(c["discs"]) for row in rows.values() for c in row["seed"]["copies"]),
            "baseline_build_edits": 0, "file": str(path)}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--project", type=Path, default=Path(__file__).resolve().parents[3])
    args = cli.parse_args()
    print(json.dumps(prepare(args.project), ensure_ascii=False))


if __name__ == "__main__":
    main()

