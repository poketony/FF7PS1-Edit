from string import ascii_uppercase, digits
from struct import pack

from font.name_menu import DRAW_STRING, MENU_RAM
from font.psx_test import Program
from font.stage import native_fonts
from text.ff7tools.ff7text import normalCharsJP


TABLES = ((0x8EEC, 90), (0x8F48, 90), (0x8FA4, 50))
PICK_KEY = 0x801D05D8
TRAIL_BYTES = 0x801D0640
INSERT_KEY = 0x801D0688
DRAW_KEY = 0x801D0EE4
NEXT_KEY = 0x801D0F78
SPACE_CODE = 0x3F
LATIN_CODES = tuple(bytes.fromhex(code) for code in """
    B4 B5 B6 B7 B8 FC58 FB9D DA FB2E FC26 FA72 FB6E 1C
    FCA0 FA92 C3 FBDB FCC1 FC68 FA0D FCB0 FC3B FA10 FB9B FBE0 FB52
""".split())

# The stock 8px/12px pairs for these four were overwritten in the Korean font.
# This order is append-only: the F8 ordinals follow the frozen 1,180 Hangul.
RESTORED_SYMBOLS = {0x3D: "、", 0x3E: "。", 0xD0: "ー", 0xB2: "．"}
RELOCATED_SYMBOLS = {
    0xD7: bytes.fromhex("FDCB"), 0xD8: bytes.fromhex("FDCC"),
    0xE0: bytes.fromhex("FC05"), 0xDB: bytes.fromhex("FD6E"),
    0xDC: bytes.fromhex("FDC7"), 0xCF: bytes.fromhex("FDCA"),
    0xD9: bytes.fromhex("FDCD"), 0xDA: bytes.fromhex("FD40"),
}
EXTRA_SYMBOL_ORDER = (0xE6, 0xD9, 0xDA, 0xDB, 0xDC, 0xCF, 0xD3, 0xD2, 0xCE, 0xD1,
                      0xD7, 0xD8)


def original_keys(menu, japanese=True):
    values = (value for at, size in TABLES for value in menu[at:at + size])
    # The Japanese tables include hiragana/katakana and six punctuation
    # categories across all three pages. Long and middle-dot marks are keys.
    def is_printable_key(value):
        if 0x33 <= value <= 0x3F or 0xAE <= value <= 0xE6:
            return value not in (0xE3, 0xE4, 0xE5)
        return False
    if not japanese:
        small_latin = menu[TABLES[2][0]:TABLES[2][0] + 26]
        from font.small_latin import KO_CODES

        expected = bytes(0x9F if char == "J" else KO_CODES[char] for char in ascii_uppercase)
        if small_latin != expected:
            raise ValueError("the Korean patch's original naming Latin slots changed")
        return set(value for value in menu[TABLES[2][0] + 26:TABLES[2][0] + 50])
    return {value for value in values if is_printable_key(value)}


def symbol_code(slot, charset):
    if slot in RESTORED_SYMBOLS:
        return charset.codes[RESTORED_SYMBOLS[slot]]
    return RELOCATED_SYMBOLS.get(slot, bytes((slot,)))


def source_coverage(japanese_menu, korean_menu, charset, latin_keys):
    expected = original_keys(japanese_menu)
    korean_symbols = original_keys(korean_menu, japanese=False) - set(range(0x33, 0x3D)) - {0x3F}
    symbol_slots = sorted(expected - set(range(0x33, 0x3D)) - set(range(0xB4, 0xCE)) - {0x3F})
    covered = set(LATIN_CODES) | {bytes((value,)) for value in range(0x33, 0x3D)}
    covered |= {symbol_code(slot, charset) for slot in symbol_slots if slot not in RESTORED_SYMBOLS}
    full_source = set(range(0xB4, 0xCE)) | set(range(0x33, 0x3D)) | set(symbol_slots) | {0x3F}
    if expected != full_source or len(symbol_slots) != 23 or not korean_symbols <= set(symbol_slots):
        raise ValueError("the original naming symbol inventory changed")
    if not covered <= set(latin_keys):
        raise ValueError("an original Latin, digit, or symbol key is missing")
    return {("XIII" if slot == 0xE6 else normalCharsJP[slot]): symbol_code(slot, charset).hex().upper()
            for slot in symbol_slots if slot not in RESTORED_SYMBOLS}


def letter_glyph(banks, code):
    label, index = ("base", code[0]) if len(code) == 1 else (f"{code[0]:02X}", code[1])
    _, count, image = next(bank for bank in banks if bank[0] == label)
    if index >= count:
        raise ValueError("name key references a glyph outside the native bank")
    x, y = index % 21 * 12, index // 21 * 12
    return image.crop((x, y, x + 12, y + 12)).tobytes()


def pages(menu, codes, window, japanese_window):
    former = set().union(*(menu[at:at + length] for at, length in TABLES[:2]))
    hangul = [char for char, code in codes.items() if len(code) == 1 and "가" <= char <= "힣"]
    # Retain the available Korean keys already present, filling the remaining slots with useful name syllables.
    priority = "강수시연조종체란레매돈돌격번변침터판혼섬슬묵암쵸탈톱픔흑"
    hangul.sort(key=lambda char: (codes[char][0] not in former, (priority + char).index(char), char))
    letters = sorted(hangul[:180])
    if len(letters) != 180 or len({codes[char] for char in letters}) != 180:
        raise ValueError("the naming screen needs 180 distinct native Korean glyphs")
    korean, japanese = native_fonts(window)[1], native_fonts(japanese_window)[1]
    for letter, code in zip(ascii_uppercase, LATIN_CODES, strict=True):
        if letter_glyph(korean, code) != letter_glyph(japanese, bytes((normalCharsJP.index(letter),))):
            raise ValueError(f"name key {letter}: the large native glyph changed")
    close = b"\xfc\x05"
    if letter_glyph(korean, close) != letter_glyph(japanese, bytes((normalCharsJP.index(")"),))):
        raise ValueError("the native closing parenthesis changed")
    latin = list(LATIN_CODES) + [b"\xff"] * 4
    latin.extend(close if char == ")" else codes[char] for char in digits + ".,!?()/:&+")
    if len(latin) != 50:
        raise ValueError("the third keyboard page has an unexpected size")
    return tuple([codes[char] for char in letters[at:at + 90]] for at in (0, 90)) + (latin,)


def jump(address, link=False):
    return (0x0C000000 if link else 0x08000000) | ((address >> 2) & 0x03FFFFFF)


def lookup_program():
    lookup = Program()
    index, page_offset, address, temp, page_three = range(8, 13)
    lookup.shift(0, index, 6, 2)
    lookup.reg(0x21, index, index, 6)
    lookup.shift(0, index, index, 1)
    lookup.reg(0x21, index, index, 5)  # row * 10 + column
    lookup.shift(0, page_offset, 4, 5)
    lookup.shift(0, temp, 4, 6)
    lookup.reg(0x21, page_offset, page_offset, temp)
    lookup.shift(0, temp, 4, 2)
    lookup.reg(0x23, page_offset, page_offset, temp)  # page * 92
    lookup.reg(0x21, page_offset, page_offset, index)
    lookup.constant(address, MENU_RAM + TABLES[0][0])
    lookup.reg(0x21, address, address, page_offset)
    lookup.imm(0x24, 2, address, 0)
    lookup.imm(0x0D, page_three, 0, 2)
    lookup.branch(4, page_three, "return", equal=False)
    lookup.words.pop()  # Supply the default second byte in the branch delay slot.
    lookup.imm(0x0D, temp, 0, 0xFF)
    lookup.constant(address, TRAIL_BYTES)
    lookup.reg(0x21, address, address, index)
    lookup.imm(0x24, temp, address, 0)
    lookup.emit(0)
    lookup.label("return")
    lookup.shift(0, temp, temp, 8)
    lookup.reg(0x08, 0, 31)
    lookup.reg(0x25, 2, 2, temp)
    return lookup.binary(PICK_KEY)


def insert_program():
    insert = Program()
    base, count, target, first, second, ff, fits, prior = range(8, 16)
    insert.imm(0x0D, ff, 0, 0xFF)
    insert.imm(0x0C, first, 4, 0xFF)
    insert.branch(first, ff, "return")
    insert.words.pop()
    insert.imm(0x0F, base, 0, 0x801E)
    insert.imm(0x24, count, base, -0x68C0)
    insert.shift(2, second, 4, 8)
    insert.imm(0x09, target, base, -0x68D0)
    insert.imm(0x0B, fits, count, 6)
    insert.branch(fits, 0, "return")
    insert.words.pop()
    insert.reg(0x21, target, target, count)
    insert.imm(0x24, prior, target, 0)
    insert.imm(0x0B, fits, count, 5)
    insert.branch(prior, ff, "return", equal=False)
    insert.branch(second, ff, "write")
    insert.words.pop()
    insert.reg(0x21, count, count, fits)
    insert.branch(fits, 0, "return")
    insert.imm(0x28, first, target, 0)
    insert.imm(0x09, target, target, 1)
    insert.imm(0x0B, fits, count, 5)
    insert.reg(0x21, count, count, fits)
    insert.reg(0x21, first, second)
    insert.label("write")
    insert.imm(0x28, first, target, 0)
    insert.imm(0x28, ff, target, 1)
    insert.imm(0x28, count, base, -0x68C0)
    insert.label("return")
    insert.reg(0x08, 0, 31)
    insert.emit(0)
    return insert.binary(INSERT_KEY)


def draw_program():
    draw = Program()
    draw.imm(0x0F, 8, 0, 0x801E)
    draw.imm(0x23, 4, 8, -0x7024)
    draw.imm(0x0D, 9, 0, 2)
    draw.branch(4, 9, "draw_cell", equal=False)
    draw.words.pop()
    draw.imm(0x0B, 8, 19, 5)  # Page 3 has exactly five rows.
    draw.branch(8, 0, "next_cell")
    draw.label("draw_cell")
    draw.reg(0x21, 5, 18)
    draw.emit(jump(PICK_KEY, link=True))
    draw.reg(0x21, 6, 19)
    draw.imm(0x29, 2, 29, 0x30)
    draw.imm(0x0D, 8, 0, 0xFF)
    draw.imm(0x28, 8, 29, 0x32)
    draw.reg(0x21, 4, 16)
    draw.imm(0x09, 5, 20, 0x62)
    draw.imm(0x09, 6, 29, 0x30)
    draw.emit(jump(DRAW_STRING, link=True))
    draw.imm(0x0D, 7, 0, 7)
    draw.label("next_cell")
    draw.emit(jump(NEXT_KEY), 0)
    return draw.binary(DRAW_KEY)


def install_name_keyboard(menu, codes, window, japanese_window):
    if menu[0x0D38:0x0D4C] != bytes.fromhex("2120000008000534040006347641070c00000000"):
        raise ValueError("the original name-menu space handler differs")
    if menu[0x8EAC:0x8EBC] != bytes.fromhex("ea643f8dff000000c370b235ff000000"):
        raise ValueError("the original name-menu page labels differ")
    layout = pages(menu, codes, window, japanese_window)
    result = bytearray(menu)
    for (at, size), page in zip(TABLES, layout, strict=True):
        if len(page) != size:
            raise ValueError("the keyboard page does not fit its original table")
        result[at:at + size] = bytes(code[0] for code in page)
    updates = (
        (PICK_KEY, lookup_program(), TRAIL_BYTES),
        (TRAIL_BYTES, bytes(code[1] if len(code) == 2 else 0xFF for code in layout[2]), INSERT_KEY),
        (INSERT_KEY, insert_program(), 0x801D06F8),
        (DRAW_KEY, draw_program(), NEXT_KEY),
        (0x801D0D38, pack("<II", jump(0x801D0D4C), 0x3402FF00 | SPACE_CODE), 0x801D0D44),
    )
    for address, data, limit in updates:
        if address + len(data) > limit:
            raise ValueError(f"name-keyboard code exceeds its allocation at {address:#x}")
        at = address - MENU_RAM
        result[at:at + len(data)] = data
    result[0x8EAC:0x8EB1] = b"\xc3\x70\xb2\x34\xff"  # PG.1 in the original small font.
    return bytes(result)
