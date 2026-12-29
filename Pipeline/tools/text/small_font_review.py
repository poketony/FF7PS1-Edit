"""Prepare or import the approved small-font wording review."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from unicodedata import normalize

ROOT = Path(__file__).resolve().parents[3]
METADATA = Path(__file__).parent / "metadata" / "small_ui_review.json"
OUTPUT = ROOT / "codex-lab/검수/작은 글꼴 번역 검수.json"
DEFERRED = "사용처 추가 확인 (이번 확정 대상에서 제외)"


def prepare(project=ROOT):
    project = Path(project)
    data = json.loads((project / "Pipeline/tools/text/metadata/small_ui_review.json").read_text(encoding="utf-8"))
    source = project / "Pipeline/tools/font/small_font_codebook.py"
    if sha256(source.read_bytes()).hexdigest() != data["small_codebook_source_sha256"]:
        raise ValueError("작은 글꼴 해독표가 바뀌었습니다. 검수 원본 목록을 먼저 갱신하세요.")
    review = {}
    public_keys = {}
    labels = {"previous page action": "이전 페이지", "next page action": "다음 페이지",
              "Latin/numeric page action": "영숫자 페이지"}
    for row in data["rows"]:
        screen, japanese = row["screen"], row["japanese"]
        if row.get("asset") == "SAVEMENU.MNU":
            screen = "타이틀" if japanese == "つづきから" else "저장·불러오기"
        if japanese is None:
            screen += " (추가 기능)"
            japanese = labels[row["action_meaning"]]
        group = review.setdefault(screen, {})
        if japanese in group or not isinstance(row["current_translation"], str):
            raise ValueError("중복되거나 잘못된 검수 문구입니다.")
        group[japanese] = row["current_translation"]
        public_keys[row["id"]] = {"screen": screen, "key": japanese}
    if sum(map(len, review.values())) != len(data["rows"]):
        raise ValueError("검수 문구 수가 원본 목록과 다릅니다.")
    if "타이틀" in review:
        title = review.pop("타이틀")
        review = {"타이틀": title, **review}
    english = {}
    for row in data["protected_original_English_numeric_slots"]:
        values = english.setdefault(row["screen"], [])
        if row["japanese"] not in values:
            values.append(row["japanese"])
    review["원래 영문·숫자 (번역하지 않음)"] = english
    review["가변 표시·글자판 (문구 번역 대상 아님)"] = {
        "이름 입력 자판": "원래 8px. 한글 2350자 지원과 저장 코드는 유지 대상.",
        "저장 슬롯의 캐릭터 이름": "원래 8px. 현재 이름 코드를 보존하는 작은 글꼴 출력 연결 필요.",
        "이름 입력의 이름 미리보기·상단 안내": "원래 12px이므로 크기를 유지.",
        "이름 입력 페이지 번호": "추가된 01/27 표시. 현재도 8px.",
        "시간·통화·HP·MP·경험치·게이지": "원래 숫자 크기와 배치 유지. 저장 슬롯 레벨의 +28px 이동은 복원 대상."
    }
    deferred = {}
    for row in data.get("deferred_rows", []):
        group = deferred.setdefault(row["screen"], {})
        group[row["japanese"]] = row["current_translation"]
    if deferred:
        review[DEFERRED] = deferred
    return data, review, public_keys


def _translation(value, label):
    if (not isinstance(value, str) or not value.strip() or any(ord(c) < 32 for c in value)
            or re.search(r"<[0-9A-Fa-f]{2,}>|[{}]", value)):
        raise ValueError(f"{label}: 제어 코드 없이 번역문만 입력하세요")
    return normalize("NFC", value)


def _validate_review(original, edited, allowed, path=()):
    if path in allowed:
        _translation(edited, " / ".join(path))
    elif isinstance(original, dict):
        if not isinstance(edited, dict) or edited.keys() != original.keys():
            raise ValueError("원문 항목이나 화면 이름을 추가·삭제·변경하지 마세요: " + " / ".join(path))
        for key, value in original.items():
            _validate_review(value, edited[key], allowed, (*path, key))
    elif edited != original:
        raise ValueError("영문·숫자·확인용 부록은 변경하지 마세요: " + " / ".join(path))


def prepare_import(project=ROOT, review_path=OUTPUT, expected_sha256=None):
    """Validate all edits and guards before preparing any file writes."""
    from common.disc import Disc, image_path
    from text import kernel, menu_catalog, workspace

    project, review_path = Path(project), Path(review_path)
    review_bytes = review_path.read_bytes()
    digest = sha256(review_bytes).hexdigest()
    if expected_sha256 is not None and digest != expected_sha256:
        raise ValueError("승인받은 뒤 검수 파일이 바뀌었습니다. 반영하지 않습니다.")
    source_metadata = project / "Pipeline/tools/text/metadata/small_ui_review.json"
    source_before = source_metadata.read_bytes()
    data, baseline, keys = prepare(project)
    if source_metadata.read_bytes() != source_before:
        raise ValueError("검수 원본 목록이 준비 중 바뀌었습니다")
    edited = json.loads(review_bytes.decode("utf-8-sig"))
    allowed = {(key["screen"], key["key"]) for key in keys.values()}
    allowed.update((DEFERRED, row["screen"], row["japanese"]) for row in data.get("deferred_rows", []))
    _validate_review(baseline, edited, allowed)
    changed = []
    commands = []
    for row in data["rows"]:
        key = keys[row["id"]]
        text = _translation(edited[key["screen"]][key["key"]], row["id"])
        if row.get("table") == "command":
            commands.append((row, text))
        if text != row["current_translation"]:
            changed.append((row, text, False))
    for row in data.get("deferred_rows", []):
        text = _translation(edited[DEFERRED][row["screen"]][row["japanese"]], row["id"])
        if text != row["current_translation"]:
            changed.append((row, text, True))
    files = {}
    def load(path, kind):
        if path not in files:
            before = path.read_bytes()
            files[path] = {"path": path, "before": before, "value": json.loads(before.decode("utf-8-sig")), "kind": kind}
        return files[path]["value"]
    written_terms = {}
    kernel_changes = {}
    for row, text, deferred in changed:
        if row.get("asset") == "KERNEL.BIN":
            kernel_changes[row["table"], row["index"]] = (row, text)
            continue
        if row["japanese"] is None:
            raise ValueError("추가 페이지 동작 문구가 변경되었습니다. 이름 입력 버튼 연결을 먼저 준비하세요.")
        asset, japanese = row["asset"], row["japanese"]
        target = "ROOT/SLPS.json" if asset == "ROOT" else f"MENU/{asset}.json"
        path = project / "Pipeline/편집할 파일" / target
        view = load(path, "menu")
        if japanese not in view:
            raise ValueError(f"{target}: 대응하는 일본어 원문이 없습니다")
        key = asset, japanese
        if key in written_terms and written_terms[key] != text:
            raise ValueError(f"{target}: 같은 원문에 서로 다른 확정 번역이 있습니다")
        written_terms[key] = text
        previous = view[japanese]
        current = previous if isinstance(previous, str) else previous["번역문"]
        if current not in (row["current_translation"], text):
            raise ValueError(f"{target}: 검수 이후 편집된 번역문은 덮어쓰지 않습니다: {japanese}")
        if isinstance(previous, str):
            view[japanese] = text
        else:
            if previous.keys() != {"일본어", "번역문"} or previous["일본어"] != japanese:
                raise ValueError(f"{target}: 일본어 원문이 다릅니다")
            previous["번역문"] = text
        merged = menu_catalog.default_view(asset)
        merged.update(view)
        menu_catalog.compile_view(asset, merged)
    added = []
    if commands or kernel_changes:
        view_path = project / "Pipeline/편집할 파일/INIT/KERNEL.BIN.json"
        meta_path = workspace.metadata_path(view_path)
        metadata = load(meta_path, "kernel_metadata")
        view = load(view_path, "kernel")
        if metadata.get("version") != 1 or metadata.get("kind") != "kernel":
            raise ValueError("KERNEL 편집 원본 정보가 다릅니다")
        workspace.compile_view(view, metadata, view_path.name)
        requested = dict(kernel_changes)
        requested.update(((row["table"], row["index"]), (row, text)) for row, text in commands)
        sources = []
        for number in (1, 2, 3):
            pair = []
            for folder in ("OriginalROM-JP", "OriginalROM"):
                with image_path(project / folder, number).open("rb") as stream:
                    pair.append(kernel.archive(Disc(stream).file("INIT", "KERNEL.BIN")[1]))
            sources.append(pair)
        for (table, index), (row, text) in requested.items():
            block, count = kernel.TABLES[table]
            pairs = [(kernel.strings(jp[block].data, count, table == "command")[index],
                      kernel.strings(ko[block].data, count, table == "command")[index]) for jp, ko in sources]
            reference = row["references"][0]
            expected_jp = bytes.fromhex(reference["original_japanese_hex"])
            expected_ko = bytes.fromhex(reference["original_korean_hex"])
            if any(not a.terminated or not b.terminated or (a.raw, b.raw) != (expected_jp, expected_ko)
                   or kernel.original_text(a) != row["japanese"] for a, b in pairs):
                raise ValueError(f"KERNEL {table} #{index}: 원본 세 디스크의 일본어/한글 대응이 다릅니다")
            matches = [key for key, info in metadata["rows"].items()
                       if info["seed"].get("table") == table and info["seed"].get("index") == index]
            if len(matches) > 1:
                raise ValueError(f"KERNEL {table} #{index}: 중복된 원문 정보를 확인하세요")
            if matches:
                key = matches[0]
                seed = metadata["rows"][key]["seed"]
                if (bytes.fromhex(seed["japanese_hex"]), bytes.fromhex(seed["patched_hex"])) != (expected_jp, expected_ko):
                    raise ValueError(f"KERNEL {key}: 기존 입력의 원본 byte guard가 다릅니다")
                if view[key]["일본어"] != row["japanese"]:
                    raise ValueError(f"KERNEL {key}: 일본어 원문이 다릅니다")
                if view[key]["번역문"] not in (row["current_translation"], text):
                    raise ValueError(f"KERNEL {key}: 검수 이후 편집된 번역문은 덮어쓰지 않습니다")
            else:
                label = "명령" if table == "command" else "전투"
                key = f"{label}-{index:03d}"
                if key in view or key in metadata["rows"]:
                    raise ValueError(f"KERNEL {key}: 원문 ID가 충돌합니다")
                seed = {"table": table, "index": index, "discs": [1, 2, 3],
                        "japanese_hex": expected_jp.hex(), "patched_hex": expected_ko.hex(),
                        "text": row["current_translation"]}
                info = workspace._scalar_info(seed, "kernel", None)
                metadata["rows"][key] = info
                view[key] = {"일본어": info["japanese"], "번역문": info["baseline"]}
                added.append(key)
            view[key]["번역문"] = text
        workspace.compile_view(view, metadata, view_path.name)
    pending = []
    for item in files.values():
        # Windows' atomic text writer uses CRLF; formatting alone is not an edit.
        if item["value"] != json.loads(item["before"].decode("utf-8-sig")):
            pending.append(item)
    return {"review_path": review_path, "review_before": review_bytes, "review_sha256": digest,
            "metadata_before": source_before, "source_metadata": source_metadata,
            "files": pending, "report": {"review_sha256": digest,
                "confirmed_changes": sum(not extra for _, _, extra in changed),
                "deferred_changes": sum(extra for _, _, extra in changed),
                "approved_command_rows": len(commands), "added_kernel_keys": added,
                "input_files": [str(item["path"]) for item in pending if item["kind"] != "kernel_metadata"]}}


def import_review(project=ROOT, review_path=OUTPUT, expected_sha256=None):
    """Import validated approved values without modifying the review document."""
    from text.workspace import _write_json, read_manifest

    proposal = prepare_import(project, review_path, expected_sha256)
    guarded = [(proposal["review_path"], proposal["review_before"]),
               (proposal["source_metadata"], proposal["metadata_before"])]
    guarded += [(item["path"], item["before"]) for item in proposal["files"]]
    if any(path.read_bytes() != before for path, before in guarded):
        raise ValueError("반영 준비 중 파일이 바뀌었습니다. 현재 편집을 보존합니다.")
    for item in proposal["files"]:
        if item["path"].read_bytes() != item["before"]:
            raise ValueError("반영 도중 바뀐 편집 파일은 덮어쓰지 않습니다: " + str(item["path"]))
        _write_json(item["path"], item["value"])
    if proposal["review_path"].read_bytes() != proposal["review_before"]:
        raise ValueError("검수 파일이 외부에서 변경되었습니다")
    for item in proposal["files"]:
        if item["kind"] == "kernel":
            read_manifest(item["path"])
    return {**proposal["report"], "review_file_preserved": True,
            "current_game_inputs_written": bool(proposal["files"]), "new_runtime_published": False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--import", dest="reviewed_path", type=Path)
    parser.add_argument("--expected-sha256")
    args = parser.parse_args()
    if args.reviewed_path is not None:
        print(json.dumps(import_review(review_path=args.reviewed_path, expected_sha256=args.expected_sha256), ensure_ascii=False))
        return
    data, review, keys = prepare()
    if OUTPUT.exists():
        raise ValueError("기존 검수 파일을 덮어쓰지 않습니다: " + str(OUTPUT))
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(review, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"file": str(OUTPUT), "translation_rows": len(keys),
                      "current_game_inputs_written": False, "build_connected": False}, ensure_ascii=False))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
