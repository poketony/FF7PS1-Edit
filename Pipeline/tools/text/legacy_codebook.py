"""Verified read-only labels for the original Korean 12px WINDOW slots.

The supplied TBL is editor data, not a string decoder. Tokenize FIELD, KERNEL,
and WORLD with their own control rules before using this map. Never use this
map to regenerate the name-v1 charset: saved rare-character ordinals are fixed.
"""
from hashlib import sha256

from font.stage import native_fonts
from text import field_edits, translation_tables

TABLE_SHA256 = "62821ed07e537b3dc5a0dac9d8cfe69905abf5dbea33f33622395a7e4f6826f4"
TABLE_CORRECTIONS = {
    "FB91": "얻", "FB99": "엘", "FC01": "맘", "FC07": "핥",
    "FC0B": "질", "FCB3": "흠", "FE50": "렷",
}
# Inspected against the actual 12x12 foreground, not inferred from word spelling.
# The first group uses a different ㅎ shape from the canonical raster. The final
# three syllables are outside KS X 1001, so a KS2350-only raster cannot match them.
VERIFIED_EXTRA = {
    "2E": "행", "FA36": "혈", "FC93": "허", "FC94": "헉", "FC95": "헌",
    "FC96": "험", "FC98": "헬", "FC9A": "혀", "FC9B": "현", "FC9C": "협",
    "FC9D": "형", "FCB9": "힌", "FCBA": "힐", "FCBB": "힘", "FDBC": "헥",
    "FDBD": "헴", "FDBE": "혔", "FDCE": "혜", "FE01": "헛", "FE0A": "헷",
    "FE46": "힉", "FE59": "헹", "FE87": "힛",
    "FB29": "쟛", "FE5B": "봣", "FE7D": "깄",
}
# Unicode/editor aliases are explicit: ^ is a blank editor placeholder; E6 is
# the single native XIII ligature. FE42's supplied 怪 label has no Korean ink.
SYMBOL_ALIASES = {
    "3F": " ", "CE": "・", "D5": ":", "DF": "(", "FC05": ")",
    "E4": " ", "E6": "XIII", "FDCA": "*", "FE42": "　",
}


def _book(window, japanese_window, font, table_path):
    if sha256(window).hexdigest() != field_edits.KOREAN_WINDOW_SHA256:
        raise ValueError("legacy codebook requires the immutable original Korean WINDOW")
    table = translation_tables.read_table(table_path)
    if table.sha256 != TABLE_SHA256:
        raise ValueError("the verified original Korean TBL changed")
    _, known = field_edits.native_codes(window, japanese_window, font)
    widths, banks = native_fonts(window)
    slots, at = {}, 0
    for bank, count, image in banks:
        for index in range(count):
            raw = bytes((index,)) if bank == "base" else bytes.fromhex(bank) + bytes((index,))
            x, y = index % 21 * 12, index // 21 * 12
            tile = image.crop((x, y, x + 12, y + 12)).tobytes()
            slots[raw] = {"width": widths[at + index], "blank": not any(tile),
                          "bitmap_sha256": sha256(tile).hexdigest()}
        at += count
    if len(slots) != 1302 or set(table.entries) - slots.keys():
        raise ValueError("original font slot inventory changed")
    reading, entries = {}, []
    for raw, slot in slots.items():
        code, supplied = raw.hex().upper(), table.entries.get(raw)
        if supplied is None:
            if raw[0] != 0xFE or not 0xB4 <= raw[1] <= 0xD1 or not slot["blank"]:
                raise ValueError(f"unclassified native slot {code}")
            text, evidence = "　", "original blank tile; context may overlay it"
        elif len(supplied) == 1 and "가" <= supplied <= "힣":
            if code in VERIFIED_EXTRA:
                if VERIFIED_EXTRA[code] != supplied:
                    raise ValueError(f"verified TBL extra changed: {code}")
                text, evidence = supplied, "native bitmap inspected; TBL confirmed"
            else:
                text = known.get(raw)
                expected = TABLE_CORRECTIONS.get(code, supplied)
                if text != expected:
                    raise ValueError(f"native Hangul/TBL proof changed: {code}")
                evidence = "native exact bitmap match" if text == supplied else "TBL typo; native exact bitmap match"
        else:
            text = SYMBOL_ALIASES.get(code, supplied)
            evidence = "native symbol bitmap inspected"
        if raw == bytes.fromhex("FE42") and not slot["blank"]:
            raise ValueError("the original FE42 blank proof changed")
        reading[raw] = text
        entries.append({"code": code, "text": text, "table": supplied,
                        "table_line": table.lines.get(raw), "evidence": evidence, **slot})
    return reading, entries, table


def large_reading(window, japanese_window, font, table_path):
    """Decode-only native slot labels; callers handle controls and overlays."""
    return _book(window, japanese_window, font, table_path)[0]


def large_text_codes(window, japanese_window, font, table_path=None, extended=False):
    """Use verified original scalar-text slots, never regenerate saved-name IDs."""
    if table_path is None:
        from pathlib import Path
        table_path = Path(__file__).resolve().parents[2] / "원본자료/한글패치-인코딩/ff7K(PS).tbl"
    codes, _ = field_edits.native_codes(window, japanese_window, font)
    for raw, text in large_reading(window, japanese_window, font, table_path).items():
        if len(text) == 1 and ("가" <= text <= "힣" or text in "『』【】()・:*!?.,-"):
            codes.setdefault(text, raw)
    from string import ascii_uppercase
    from font.name_keyboard import LATIN_CODES, letter_glyph
    from text.ff7tools.ff7text import normalCharsJP
    korean, japanese = native_fonts(window)[1], native_fonts(japanese_window)[1]
    if letter_glyph(korean, b"\xce") != letter_glyph(japanese, b"\xce"):
        raise ValueError("unverified original middle-dot glyph")
    codes["・"] = b"\xce"
    if extended:
        from font import name_runtime
        from font.psx_pages import dialogue_source
        from pathlib import Path
        native, _ = field_edits.native_codes(window, japanese_window, font)
        charset = name_runtime.build_charset(native, dialogue_source(Path(__file__).resolve().parents[2]), japanese_window)
        for char, raw in charset.codes.items():
            codes.setdefault(char, raw)
    for letter, raw in zip(ascii_uppercase, LATIN_CODES, strict=True):
        if letter_glyph(korean, raw) != letter_glyph(japanese, bytes((normalCharsJP.index(letter),))):
            raise ValueError(f"unverified original large Latin glyph: {letter}")
        codes.setdefault(letter, raw)
    return codes


def large_audit(window, japanese_window, font, table_path):
    reading, entries, table = _book(window, japanese_window, font, table_path)
    return {
        "original_window_sha256": sha256(window).hexdigest(),
        "table": table.summary(), "native_slot_count": len(entries),
        "hangul_slots": sum(len(value) == 1 and "가" <= value <= "힣" for value in reading.values()),
        "hangul_characters": len({value for value in reading.values() if len(value) == 1 and "가" <= value <= "힣"}),
        "blank_slots": [row["code"] for row in entries if row["blank"]],
        "table_typo_corrections": TABLE_CORRECTIONS,
        "verified_additions": VERIFIED_EXTRA,
        "name_v1_charset_modified": False, "encode_api": False,
        "scope": "original WINDOW glyph slots only; not control tokens or per-field/current name overlays",
        "entries": entries,
    }
