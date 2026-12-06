import json
from dataclasses import dataclass, replace
from pathlib import Path
from struct import pack_into

from common.disc import Disc, image_path
from common.paths import EDITED
from font.psx_pages import dialogue_source, read_glyph_source
from font.stage import advances
from text import field_edits, review
from text.ff7tools.ff7text import decodeKernel


@dataclass(frozen=True)
class Label:
    offset: int
    size: int
    japanese: str
    current: str
    pixels: int
    small_hex: str = ""
    revised: str = ""


# Remake and Rebirth Resident_TxtRes use 저장 and 불러오기 in Korean prompts.
# Their separate English SAVE and LOAD titles do not alter original PS1 English labels.
MAIN = (
    Label(0x398EC, 12, "セーブ", "세이브", 72),
    Label(0x398C8, 12, "リミット", "리미트", 72),
)
SAVE = (
    Label(0x0F070, 8, "セーブ", "세이브", 74),
    Label(0x12E98, 34, "ロード", "로드 ", 74),
    Label(0x12EBA, 34, "スロットをえらんでください。", "슬롯을 선택해주세요.", 352),
    Label(0x12EDC, 34, "ファイルをえらんでください。", "파일을 선택해주세요.", 352),
    Label(0x12F64, 34, "ロードしています。カードをぬかないでください。",
          "로드 중입니다.카드를 빼지마세요…", 352),
    Label(0x12F86, 34, "セーブしています。カードをぬかないでください。",
          "세이브 중입니다.카드를 빼지마세요… ", 352),
    Label(0x13250, 34, "セーブしました。", "세이브했습니다.", 352),
    Label(0x13272, 34, "セーブできませんでした。", "세이브에 실패했습니다.", 352),
    Label(0x13294, 34, "ロードできませんでした。", "로드에 실패했습니다.", 352),
    Label(0x132FA, 34, "ほんとうにセーブしますか?", "정말로 세이브합니까? ", 352),
    Label(0x1333E, 34, "いいえ", "아니오", 72),
    Label(0x13382, 34, "使えなくなります。ほんとうにセーブしますか?",
          "못쓰게됩니다.정말로 세이브합니까?!", 352),
    Label(0x1350C, 30, "べつなメモリーカードとこうかんするか",
          "다른 메모리 카드로 교환이나", 352),
    Label(0x1352A, 30, "1ブロックぶんのセーブデータをけしてください。",
          "1블록 정도 데이터를 지워주세요.", 352),
)
ITEM = (
    Label(0x3ED8, 4, "つかう", "사용", 56),
    Label(0x3EDC, 4, "せいとん", "정리", 56),
    Label(0x3EE0, 16, "キーアイテム", "키ー아이템", 210),
)
ITEM_STRIDE = 4
LARGE_DRAW = bytes.fromhex("bc9b000c")
SMALL_DRAW = bytes.fromhex("c09c000c")


def equipment_labels(start, stride, indent_accessory=False):
    return (
        Label(start, stride, "ぶ き:", "무기:", 72, "80 3f 71 d5 ff"),
        Label(start + stride, stride, "ぼうぐ:", "방어구:", 72, "83 49 62 d5 ff"),
        Label(start + stride * 2, stride, "アクセサリ:", "악세사리:", 72,
              ("3f " if indent_accessory else "") + "8b 6b ea 88 d5 ff"),
    )


EQUIPMENT_ACTIONS = (
    Label(0x8434, 16, "せいとん", "정리", 56, "98 88 3f 3f ff"),
    Label(0x8444, 16, "クイック", "퀵", 56, "f0 3f 3f 3f ff"),
    Label(0x8454, 16, "すべてはずす", "전체 해제", 56, "95 bd d6 56 3f 3f ff"),
    Label(0x8464, 16, "すてる", "버리다", 56, "40 88 79 ff"),
)


# These call sites draw only the corresponding equipment labels or popup entries.
DRAW_CALLS = {
    "EQIPMENU.MNU": (0x11B4, 0x421C),
    "STATMENU.MNU": (0x09E0, 0x09F4, 0x0A08),
    "FORMMENU.MNU": (0x062C, 0x0640, 0x0654),
}
EQUIPMENT_INDENTS = {"STATMENU.MNU": 0x09FC, "FORMMENU.MNU": 0x0648}


def replace_labels(raw, reference, entries, codes, reading, metric, asset=None):
    changed = bytearray(raw)
    for label in entries:
        old = raw[label.offset:label.offset + label.size]
        japanese = reference[label.offset:label.offset + label.size]
        if not old or b"\xff" not in old or b"\xff" not in japanese:
            raise ValueError(f"menu text at {label.offset:#x} has no end marker")
        if label.small_hex:
            matches = old.startswith(bytes.fromhex(label.small_hex))
        else:
            matches = review.render(review.read_string(old, 0, len(old)), reading) == label.current
        if decodeKernel(japanese, japanese=True) != label.japanese or not matches:
            raise ValueError(f"the menu text at {label.offset:#x} does not match the source")
        glyphs = [codes[character] for character in label.revised]
        revised = b"".join(glyphs) + b"\xff"
        from text.menu_catalog import output_width
        width = output_width(asset, label.japanese, label.revised, glyphs, metric)
        if len(revised) > label.size or width > label.pixels:
            raise ValueError(f"the revised menu text at {label.offset:#x} exceeds its slot or window")
        used = max(len(revised), old.index(0xFF) + 1)
        if any(byte not in (0, 0xFF) for byte in old[old.index(0xFF) + 1:used]):
            raise ValueError(f"the revised menu text at {label.offset:#x} overlaps live data")
        changed[label.offset:label.offset + used] = revised.ljust(used, b"\0")
    return bytes(changed)


def replace_item_tabs(raw, reference, entries, codes, metric):
    start = entries[0].offset
    original = raw[start:start + 24]
    if original != bytes.fromhex("ea643fff00000000 98883f3fff000000 edd0eb6cd93fff00"):
        raise ValueError("the Korean item submenu tabs changed")
    for index, label in enumerate(entries):
        at = start + index * 8
        if decodeKernel(reference[at:at + 8], japanese=True) != label.japanese:
            raise ValueError("the Japanese item submenu tabs changed")
    if (raw[0x14A8:0x14B0] != bytes.fromhex("c09c000c07000734")
            or raw[0x14B0:0x14B4] != bytes.fromhex("08003126")):
        raise ValueError("the original item submenu draw loop changed")
    tabs = bytearray()
    for label in entries:
        glyphs = [codes[character] for character in label.revised]
        text = b"".join(glyphs) + b"\xff"
        if len(text) > label.size or len(label.revised) * 8 > label.pixels:
            raise ValueError(f"the item tab {label.revised} exceeds its slot or window")
        tabs.extend(text.ljust(label.size, b"\0"))
    changed = bytearray(raw)
    changed[start:start + 24] = tabs
    changed[0x14A8:0x14AC] = SMALL_DRAW  # Final name_build connects the current-code8 renderer.
    pack_into("<I", changed, 0x14B0, 0x26310000 | ITEM_STRIDE)
    return bytes(changed)


def label_entries(number, edited=None, only=None):
    executable = f"SLPS_010.{56 + number}"
    original = {
        (None, executable): MAIN,
        ("MENU", "SAVEMENU.MNU"): SAVE,
        ("MENU", "ITEMMENU.MNU"): ITEM,
        ("MENU", "EQIPMENU.MNU"): equipment_labels(0x81D0, 14) + EQUIPMENT_ACTIONS,
        ("MENU", "STATMENU.MNU"): equipment_labels(0x1752, 10, indent_accessory=True),
        ("MENU", "FORMMENU.MNU"): equipment_labels(0x1E69, 15, indent_accessory=True),
    }
    edited = edited or Path(__file__).resolve().parents[2] / EDITED
    result = {}
    for (directory, asset), labels in original.items():
        if only is not None and (directory, asset) != only:
            continue
        source = edited / ("ROOT/SLPS.json" if directory is None else f"{directory}/{asset}.json")
        values = json.loads(source.read_text(encoding="utf-8-sig"))
        from text.menu_catalog import default_view
        allowed = default_view("ROOT" if directory is None else asset)
        required = {label.japanese for label in labels}
        if (not isinstance(values, dict) or not required <= values.keys() or not values.keys() <= allowed.keys()
                or any(not isinstance(text, str) or not text for text in values.values())):
            raise ValueError(f"{source}: edit only the Korean menu text values")
        result[directory, asset] = tuple(replace(label, revised=values[label.japanese]) for label in labels)
    return result


def prepare_small_labels(asset, raw):
    changed = bytearray(raw)
    for at in DRAW_CALLS[asset]:
        if raw[at:at + 4] not in (SMALL_DRAW, LARGE_DRAW):
            raise ValueError(f"{asset}: unexpected original text renderer at {at:#x}")
        changed[at:at + 4] = SMALL_DRAW
    if asset in EQUIPMENT_INDENTS:
        at = EQUIPMENT_INDENTS[asset]
        if raw[at:at + 4] != bytes.fromhex("21208002"):
            raise ValueError(f"{asset}: the accessory label position changed")
        pack_into("<I", changed, at, 0x26840008)  # Replace the old leading 8px blank with an x offset.
    return bytes(changed)


def edits_for_disc(project, number, stock, source=None, font=None, *, cache=None, version=None):
    from build.cache import key, remember

    source = stock if source is None else source
    if font is None:
        font = read_glyph_source(dialogue_source(project / "Pipeline"))
    edited = project / "Pipeline" / EDITED
    targets = [(None, f"SLPS_010.{56 + number}")]
    targets.extend(("MENU", f"{name}MENU.MNU") for name in ("SAVE", "ITEM", "EQIP", "STAT", "FORM"))
    context = None
    with image_path(project / "OriginalROM-JP", number).open("rb") as stream:
        reference = Disc(stream)
        assets = []
        for directory, asset in targets:
            relative = "ROOT/SLPS.json" if directory is None else f"{directory}/{asset}.json"
            stamp = key(version, cache.files((edited / relative,))) if cache else None

            def edit():
                nonlocal context
                if context is None:
                    window = stock.file("INIT", "WINDOW.BIN")[1]
                    japanese = reference.file("INIT", "WINDOW.BIN")[1]
                    context = (*field_edits.native_codes(window, japanese, font), advances(window))
                codes, reading, metric = context
                entries = label_entries(number, edited, (directory, asset))[directory, asset]
                raw = source.file(directory, asset)[1]
                jp_data = reference.file(directory, asset)[1]
                updated = (replace_item_tabs(raw, jp_data, entries, codes, metric) if asset == "ITEMMENU.MNU"
                           else replace_labels(raw, jp_data, entries, codes, reading, metric,
                                               "ROOT" if directory is None else asset))
                if asset in DRAW_CALLS:
                    updated = prepare_small_labels(asset, updated)
                return directory, asset, updated

            assets.append(remember(cache, "메뉴", (number, asset), stamp, edit))
        return assets
