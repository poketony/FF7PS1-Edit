"""Literal KERNEL menu labels; source guards and the existing archive allocation stay intact."""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import re
from struct import pack, unpack_from

from font.name_runtime import encode_rare


# The remaining source messages contain controls or belong to other work.
ROWS = {
    0: ("経験値", "경험치", 176),
    9: ("経験値:", "경험치:", 78),
    10: ("名前を決めてください。", "이름을 정하십시오.", 288),
    16: ("経験値・APを獲得。", "경험치와 AP 획득", 288),
    17: ("経験値を獲得。", "경험치 획득", 288),
    18: ("APを獲得。", "AP 획득", 288),
    19: ("経験値", "경험치", 96),
    21: ("ギルとアイテムを獲得。", "길과 아이템 획득", 288),
    22: ("ギルを獲得。", "길 획득", 288),
    23: ("アイテムを獲得。", "아이템 획득", 288),
    24: ("入手ギル", "획득 GIL", 152),
    25: ("ギル", "GIL", 64),
    26: ("全て入手", "모두 획득", 152),
    27: ("終了", "종료", 152),
    28: ("アイテム", "아이템", 112),
    29: ("アイテム無し", "아이템 없음", 280),
    40: ("マテリア穴", "마테리아 슬롯", 80),
    41: ("マテリア成長", "마테리아 성장", 80),
    43: ("レベル", "레벨", 48),
    44: ("つぎのレベルまであと:", "다음 레벨까지:", 120),
    46: ("消費MP", "소비 MP", 96),
    55: ("ウィンドウの背景の4スミの色を決める。", "창 배경의 네 모서리 색을 설정합니다.", 304),
    56: ("サウンドモードの切り替え。", "사운드 모드를 설정합니다.", 304),
    57: ("ボタンの割り振りを自由に。", "버튼 배치를 설정합니다.", 304),
    58: ("ウィンドウを閉じても指の位置を記憶するかどうか。", "창을 닫아도 커서 위치를 기억할지 설정합니다.", 304),
    59: ("バトルの時間の進み方の切り替え。", "배틀 시간의 흐름을 설정합니다.", 304),
    60: ("バトルの時間の進むスピードを決める。", "배틀 시간의 흐름 속도를 설정합니다.", 304),
    61: ("バトルのメッセージのスピードを決める。", "배틀 메시지 속도를 설정합니다.", 304),
    62: ("フィールドのメッセージのスピードを決める。", "필드 메시지 속도를 설정합니다.", 304),
    63: ("バトルの画面の動き方を選ぶ。", "배틀 화면의 움직임을 설정합니다.", 304),
    64: ("魔法のならびかたを選ぶ。", "마법의 정렬 순서를 설정합니다.", 304),
}
RARE_CODES = {"튜": encode_rare(1021), "험": encode_rare(1105)}
LATIN_GUARDS = {
    16: ("fbd7fbd8fbd9ceb4c39bfbdbfbdc3e", "e4fa15fc969eceb4c3e4fca7fa7ee4", "AP"),
    18: ("b4c39bfbdbfbdc3e", "b4c3e4fca7fa7ee4", "AP"),
    46: ("fa98fbe2c0c3", "735ee41cc3e4", "MP"),
}
DYNAMIC_CALLS = {"ROOT": (0x800228B0, 0x800228D4),
                 "FORMMENU.MNU": (0x0840,), "STATMENU.MNU": (0x1178,)}


def is_ui(table, index):
    return table == "battle" and index in ROWS


def allow_latin(table, index, original, patched, text):
    if table != "battle" or index not in LATIN_GUARDS:
        return False
    japanese, korean, word = LATIN_GUARDS[index]
    if (original.raw, patched.raw) != (bytes.fromhex(japanese), bytes.fromhex(korean)):
        return False
    if re.findall(r"[A-Za-z]+", text) != [word]:
        raise ValueError(f"battle #{index}: 원래 영문 {word}는 그대로 유지하세요")
    return True


def font_context(window, japanese_window, font):
    from text.menu_catalog import font_context as menu_font

    return menu_font(window, japanese_window, font, RARE_CODES)


def encode(index, text, codes, metric):
    if index not in ROWS or any(character in text for character in "\r\n{}"):
        raise ValueError("this KERNEL UI entry must remain a literal single line")
    if index in (43, 44):
        # These labels already use the original 8px Korean atlas in every
        # consumer, including save previews. Keep their codec and draw path.
        small = {char: bytes((value,)) for char, value in
                 zip("레벨다음 까지:", (0xDC, 0xA4, 0x79, 0x92, 0x3F, 0x5D, 0x9B, 0xD5), strict=True)}
        missing = sorted(set(text) - small.keys())
        if missing:
            raise ValueError("KERNEL small UI: 지원되지 않는 글자 " + "".join(missing))
        if len(text) * 8 > ROWS[index][2]:
            raise ValueError(f"battle #{index}: original 8px UI width exceeded")
        return b"".join(small[char] for char in text)
    missing = sorted(set(text) - codes.keys())
    if missing:
        raise ValueError("KERNEL UI: 지원되지 않는 글자 " + "".join(missing))
    result = b"".join(codes[char] for char in text)
    width = sum(metric[codes[char]] for char in text)
    if width > ROWS[index][2]:
        raise ValueError(f"battle #{index}: UI width {width}px exceeds {ROWS[index][2]}px")
    return result


def patch_asset(asset, data):
    """Keep four original dynamic level-label consumers on their 8px path."""
    key = "ROOT" if asset is None or str(asset).upper().startswith("SLPS_") else Path(asset).name.upper()
    addresses = DYNAMIC_CALLS.get(key, ())
    result = bytearray(data)
    if key == "ROOT":
        if result[:8] != b"PS-X EXE":
            raise ValueError("KERNEL UI requires the native PS-X executable")
        load = unpack_from("<I", result, 0x18)[0]
    old = pack("<I", 0x0C000000 | ((0x80027300 >> 2) & 0x3FFFFFF))
    new = pack("<I", 0x0C000000 | ((0x80026EF0 >> 2) & 0x3FFFFFF))
    changed = 0
    for address in addresses:
        at = address - load + 0x800 if key == "ROOT" else address
        current = result[at:at + 4]
        if current not in (old, new):
            raise ValueError(f"{key}: the KERNEL UI draw call at {address:#x} changed")
        if current == new:
            result[at:at + 4] = old
            changed += 1
    return bytes(result), {"asset": key, "large_calls": [], "small_calls": list(addresses), "changed_calls": changed}


def prepare(project):
    from text import kernel, workspace

    path = Path(project) / "Pipeline" / "편집할 파일" / "INIT" / "KERNEL.BIN.json"
    meta_path = workspace.metadata_path(path)
    before, meta_before = path.read_bytes(), meta_path.read_bytes()
    view = json.loads(before.decode("utf-8-sig"))
    metadata = json.loads(meta_before.decode("utf-8"))
    workspace.compile_view(view, metadata, path.name)
    if metadata.get("kind") != "kernel" or metadata.get("version") != 1:
        raise ValueError("the existing KERNEL paired-text metadata differs")
    view, metadata = deepcopy(view), deepcopy(metadata)
    added = []
    with workspace.Sources(Path(project)) as sources:
        tables = []
        for number in (1, 2, 3):
            jp, ko, *_ = sources.disc(number)
            block, count = kernel.TABLES["battle"]
            japanese = kernel.strings(kernel.archive(jp.file("INIT", "KERNEL.BIN")[1])[block].data, count)
            korean = kernel.strings(kernel.archive(ko.file("INIT", "KERNEL.BIN")[1])[block].data, count)
            tables.append((japanese, korean))
        for index, (expected_jp, translation, _) in ROWS.items():
            key = f"전투-{index:03d}"
            if key in metadata["rows"]:
                continue
            pairs = [(jp[index], ko[index]) for jp, ko in tables]
            if any(not jp.terminated or not ko.terminated or kernel.original_text(jp) != expected_jp
                   for jp, ko in pairs):
                raise ValueError(f"battle #{index}: original source text/termination differs")
            if len({(jp.raw, ko.raw) for jp, ko in pairs}) != 1:
                raise ValueError(f"battle #{index}: the three source discs need separate guards")
            jp, ko = pairs[0]
            state = kernel.status(jp, ko, expected_jp)
            if state != "editable" and not (state == "protected_latin" and
                                            allow_latin("battle", index, jp, ko, translation)):
                raise ValueError(f"battle #{index}: source English/control/empty text is protected")
            seed = {"table": "battle", "index": index, "discs": [1, 2, 3],
                    "japanese_hex": jp.raw.hex(), "patched_hex": ko.raw.hex(), "text": translation}
            info = workspace._scalar_info(seed, "kernel", sources)
            metadata["rows"][key] = info
            view[key] = {"일본어": info["japanese"], "번역문": info["baseline"]}
            added.append(key)
    workspace.compile_view(view, metadata, path.name)
    return {"path": path, "metadata_path": meta_path, "before": before, "meta_before": meta_before,
            "view": view, "metadata": metadata, "added": added}


def preflight(project, proposal=None):
    from common import scene_data
    from common.disc import Disc, PatchedDisc, image_path, open_base
    from font.psx_pages import dialogue_source, read_glyph_source
    from text import kernel, workspace

    project = Path(project)
    proposal = prepare(project) if proposal is None else proposal
    old_view = json.loads(proposal["before"].decode("utf-8-sig"))
    old_metadata = json.loads(proposal["meta_before"].decode("utf-8"))
    baseline = kernel.load_rows(workspace.compile_view(old_view, old_metadata))
    plans = kernel.load_rows(workspace.compile_view(proposal["view"], proposal["metadata"]))
    font = read_glyph_source(dialogue_source(project / "Pipeline"))
    report = []
    for number in (1, 2, 3):
        with open_base(image_path(project / "OriginalROM", number), number) as stream:
            ko = Disc(stream)
            source = ko.file("INIT", "KERNEL.BIN")[1]
            release = project / "빌드 결과" / f"FF7-Korean-Revision-Disc{number}.ppf"
            built = PatchedDisc(stream, release.read_bytes())
            scene_index = scene_data.block_starts(scene_data.archive(built.file("BATTLE", "SCENE.BIN")[1])[0])
            stock_index = kernel.archive(source)[2].data[kernel.SCENE_TABLE]
            scene_index = scene_index if scene_index != stock_index else None
            before = kernel.edit_asset(project, number, ko, font, baseline.get(number, {}),
                                       defaults=True, scene_index=scene_index)[2]
            after = kernel.edit_asset(project, number, ko, font, plans.get(number, {}),
                                      defaults=True, scene_index=scene_index)[2]
            old, new = kernel.archive(before), kernel.archive(after)
            if len(after) != len(source) or len(source) != 20312:
                raise ValueError("KERNEL UI changed the original 20312-byte source allocation")
            if [len(chunk.data) for chunk in old] != [len(chunk.data) for chunk in new]:
                raise ValueError("KERNEL UI changed a resident raw block length")
            differences = []
            for table, (block, count) in kernel.TABLES.items():
                a = kernel.strings(old[block].data, count, table == "command")
                b = kernel.strings(new[block].data, count, table == "command")
                for index, (first, second) in enumerate(zip(a, b, strict=True)):
                    if (first.raw, first.terminated) != (second.raw, second.terminated):
                        if not is_ui(table, index):
                            raise ValueError(f"KERNEL UI changed protected {table} #{index}")
                        differences.append(index)
            if any(old[i].data != new[i].data for i in range(len(old)) if i != kernel.TABLES["battle"][0]):
                raise ValueError("KERNEL UI changed an unrelated archive member")
            report.append({"disc": number, "source_bytes": len(source), "ui_rows_changed": differences,
                           "raw_block_lengths_preserved": True, "kernel_sha256": sha256(after).hexdigest()})
    return {"added_rows": len(proposal["added"]), "keys": proposal["added"], "discs": report}


def register(project):
    from text import workspace

    proposal = prepare(project)
    report = preflight(project, proposal)
    path, meta_path = proposal["path"], proposal["metadata_path"]
    if path.read_bytes() != proposal["before"] or meta_path.read_bytes() != proposal["meta_before"]:
        raise ValueError("KERNEL UI: 편집 중 바뀐 파일은 덮어쓰지 않습니다")
    workspace._write_json(meta_path, proposal["metadata"])
    workspace._write_json(path, proposal["view"])
    if workspace.read_manifest(path) != workspace.compile_view(proposal["view"], proposal["metadata"]):
        raise ValueError("KERNEL UI: 저장 후 실제 빌드 입력이 준비 결과와 다릅니다")
    return report
