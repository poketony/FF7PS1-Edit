"""Native-code Hangul name keyboard and temporary cache for saved names."""
from struct import pack, pack_into, unpack_from

from common.psx import Program, SMALL_DRAW, jump
from font.name_keyboard import EXTRA_SYMBOL_ORDER, SPACE_CODE, TABLES, TRAIL_BYTES, symbol_code
from font.name_runtime import MENU_KEYS_OFFSET, NAME_BYTES as CHOCOBO_NAME_BYTES, PARTY_NAME_BYTES
from font.name_menu import MENU_RAM, NAME_BUFFER, DRAW_STRING

LOAD_SIZE = 0x1C000
UI = MENU_RAM + 0xC800
RARE_DATA = MENU_RAM + 0xE000
KEY_TABLE = MENU_RAM + MENU_KEYS_OFFSET
BACKUPS = MENU_RAM + 0x19D00
OPEN_NAME = MENU_RAM + 0x1B850
RESET_NAME = MENU_RAM + 0x0348
COPY_TO_EDIT_BUFFER = MENU_RAM + 0x0380
STATE = MENU_RAM + 0x1B900
CACHE_PAGE = STATE
CACHE_COUNT = STATE + 4
NAME_SNAPSHOT = STATE + 0xE8
KEY_ALIASES = STATE + 0x20
NAME_TEXT = STATE + 0xD8
TILE_BUFFER = STATE + 0x200
FORBIDDEN = STATE + 0x100
RECTANGLE = STATE + 0x1C0
PAGE_NUMBER = 0x801D8FDC
NAME_BYTES = 0x801D9740
NAME_TARGET = 0x801D8FFC
PARTY_NAMES = 0x8009BD98
RACE_NAME = 0x8009CAD8
LOOKUP = UI
NAME_POLICY = LOOKUP + 0xC0
INSERT = UI + 0x140
SCAN = UI + 0x240
DELETE = UI + 0x340
PAGE_ACTION = UI + 0x400
UNDERLINE = PAGE_ACTION + 0xA0
CLAMP = UI + 0x500
CARET = CLAMP + 0x80
DRAW_KEY = UI + 0x600
DRAW_NAME = UI + 0x700
CACHE_INIT = UI + 0x800
CACHE_ADD = UI + 0xB00
RESTORE = UI + 0x1000
FRAME = UI + 0x1100
INDICATOR = UI + 0x1200
EXIT = UI + 0x1300
INDICATOR_TEXT = STATE + 0x250
FONT_WIDTH_POINTER = 0x80070628
FE_WIDTH_START = 1092
LOAD_IMAGE = 0x80043E38
STORE_IMAGE = 0x80043E9C
DRAW_SYNC = 0x80043C10
HANGUL_KEYS = 1170
KEYS_PER_PAGE = 90
HANGUL_PAGES = HANGUL_KEYS // KEYS_PER_PAGE
LATIN_PAGE = HANGUL_PAGES
LATIN_ROWS = 7
LATIN_TABLE = KEY_TABLE + HANGUL_KEYS * 2
LATIN_CELLS = LATIN_ROWS * 10
NAME_X = 100
NAME_CELL = 13
PARTY_NAME_CELLS = 5
CHOCOBO_NAME_CELLS = 3
LEGACY_NAME_CELLS = 6
KEY_Y = 96


def ordered_characters(charset):
    characters = sorted(char for char, code in charset.codes.items()
                        if "가" <= char <= "힣" and len(code) in (1, 2))
    if len(characters) != HANGUL_KEYS or len(characters) % KEYS_PER_PAGE:
        raise ValueError(f"the name keyboard must contain {HANGUL_KEYS} native Hangul keys in full pages")
    return characters


def key_words(characters, charset):
    words = []
    for char in characters:
        code = charset.codes[char]
        if len(code) == 1:
            word = 0xFF00 | code[0]
        elif len(code) == 2:
            word = int.from_bytes(code, "little")
        else:
            raise ValueError(f"{char!r} has no native name-key encoding")
        words.append(word)
    return pack(f"<{len(words)}H", *words)


def latin_keys(core, charset):
    start, length = TABLES[2]
    first = core[start:start + length]
    trail = TRAIL_BYTES - MENU_RAM
    previous = [bytes((lead,)) if tail == 0xFF else bytes((lead, tail))
                for lead, tail in zip(first, core[trail:trail + length], strict=True)]
    keys = previous + [symbol_code(slot, charset) for slot in EXTRA_SYMBOL_ORDER]
    if any(len(code) not in (1, 2) for code in keys):
        raise ValueError("the name keyboard may only append one- or two-byte glyphs")
    space = bytes((SPACE_CODE,))
    if len(keys) > LATIN_CELLS:
        raise ValueError("the Latin keyboard exceeds its grid")
    return [space if code == b"\xFF" else code for code in keys] + [space] * (LATIN_CELLS - len(keys))


def latin_words(core, charset):
    return b"".join(code.ljust(4, b"\xFF") for code in latin_keys(core, charset))


def lookup_program():
    p = Program()
    index, pointer, temp, word = range(8, 12)
    p.shift(0, index, 6, 3)
    p.shift(0, temp, 6, 1)
    p.reg(0x21, index, index, temp)
    p.reg(0x21, index, index, 5)
    p.imm(0x0D, temp, 0, LATIN_PAGE)
    p.branch(4, temp, "latin")
    # Cache preparation passes a flattened cell in a1 with a2 set to zero.
    p.imm(0x0B, temp, index, KEYS_PER_PAGE)
    p.branch(temp, 0, "empty")
    p.imm(0x0B, temp, 4, HANGUL_PAGES)
    p.branch(temp, 0, "empty")
    p.imm(0x0D, temp, 0, KEYS_PER_PAGE)
    p.reg(0x19, 0, 4, temp)
    p.reg(0x12, pointer, 0)
    p.reg(0x21, index, index, pointer)
    p.shift(0, index, index, 1)
    p.constant(pointer, KEY_TABLE)
    p.reg(0x21, pointer, pointer, index)
    p.imm(0x25, word, pointer, 0)
    p.emit(0)
    p.imm(0x0F, temp, 0, 0xFFFF)
    p.reg(0x25, 2, word, temp)
    p.branch(0, 0, "return")
    p.label("latin")
    p.imm(0x0B, temp, index, LATIN_CELLS)
    p.branch(temp, 0, "empty")
    p.shift(0, index, index, 2)
    p.constant(pointer, LATIN_TABLE)
    p.reg(0x21, pointer, pointer, index)
    p.imm(0x23, 2, pointer, 0)
    p.branch(0, 0, "return")
    p.label("empty")
    p.imm(0x09, 2, 0, -1)
    p.label("return")
    p.reg(0x08, 0, 31)
    p.emit(0)
    return p.binary(LOOKUP)


def policy_program():
    p = Program()
    p.constant(8, NAME_TARGET)
    p.imm(0x23, 9, 8, 0)
    p.imm(0x0D, 10, 0, 9)
    p.imm(0x0D, 2, 0, PARTY_NAME_CELLS)
    p.imm(0x0D, 3, 0, PARTY_NAME_BYTES)
    p.branch(9, 10, "return", equal=False)
    p.imm(0x0D, 2, 0, CHOCOBO_NAME_CELLS)
    p.imm(0x0D, 3, 0, CHOCOBO_NAME_BYTES)
    p.label("return")
    p.reg(8, 0, 31)
    p.emit(0)
    return p.binary(NAME_POLICY)


def insert_program():
    p = Program()
    sp, ra, word, temp, end, length, used, count, pointer, ff = 29, 31, *range(8, 16)
    p.imm(9, sp, sp, -24)
    p.imm(0x2B, ra, sp, 20)
    p.imm(0x2B, 4, sp, 16)
    p.emit(jump(SCAN, link=True), 0)
    p.reg(0x21, used, 7)
    p.reg(0x21, count, 2)
    p.emit(jump(NAME_POLICY, link=True), 0)
    p.reg(0x2B, temp, count, 2)
    p.branch(temp, 0, "return")
    p.imm(0x23, word, sp, 16)
    p.imm(0x0D, ff, 0, 0xFF)
    p.imm(0x0C, temp, word, 0xFF)
    p.branch(temp, ff, "return")
    # Fresh keys are single-byte or native pairs. F8 is kept only when
    # reading existing names, and cannot be appended from this keyboard.
    p.imm(9, length, 0, 1)
    p.shift(2, temp, word, 8)
    p.imm(0x0C, temp, temp, 0xFF)
    p.branch(temp, ff, "fit")
    p.shift(2, temp, word, 16)
    p.imm(0x0C, temp, temp, 0xFF)
    p.branch(temp, ff, "return", equal=False)
    p.imm(9, length, 0, 2)
    p.label("fit")
    p.reg(0x21, end, used, length)
    p.reg(0x2B, temp, 3, end)
    p.branch(temp, 0, "return", equal=False)
    p.constant(pointer, NAME_BUFFER)
    p.reg(0x21, pointer, pointer, used)
    p.label("copy")
    p.imm(0x28, word, pointer, 0)
    p.shift(2, word, word, 8)
    p.imm(9, pointer, pointer, 1)
    p.imm(9, length, length, -1)
    p.branch(length, 0, "copy", equal=False)
    p.imm(0x28, ff, pointer, 0)
    p.constant(pointer, NAME_BYTES)
    p.imm(0x28, end, pointer, 0)
    p.label("return")
    p.imm(0x23, ra, sp, 20)
    p.imm(9, sp, sp, 24)
    p.reg(8, 0, ra)
    p.emit(0)
    return p.binary(INSERT)


def scan_program():
    p = Program()
    base, limit, last, cursor, char, temp, follower, width = range(8, 16)
    p.constant(base, NAME_BUFFER)
    p.imm(0x09, limit, base, PARTY_NAME_BYTES)
    p.reg(0x21, last, base)
    p.reg(0x21, cursor, base)
    p.reg(0x21, 2, 0)
    p.label("next")
    p.reg(0x2B, temp, cursor, limit)
    p.branch(temp, 0, "done")
    p.imm(0x24, char, cursor, 0)
    p.imm(0x0D, temp, 0, 0xFF)
    p.branch(char, temp, "done")
    p.reg(0x21, last, cursor)
    p.imm(0x0D, width, 0, 1)
    p.imm(0x0D, temp, 0, 0xF8)
    p.branch(char, temp, "native", equal=False)
    p.reg(0x23, temp, limit, cursor)
    p.imm(0x0B, temp, temp, 3)
    p.branch(temp, 0, "advance", equal=False)
    p.imm(0x24, follower, cursor, 1)
    p.emit(0)
    p.imm(0x09, temp, follower, -0x10)
    p.imm(0x0B, temp, temp, 6)
    p.branch(temp, 0, "advance")
    p.imm(0x24, follower, cursor, 2)
    p.emit(0)
    p.imm(0x0B, temp, follower, 231)
    p.branch(temp, 0, "advance")
    p.imm(0x0D, width, 0, 3)
    p.branch(0, 0, "advance")
    p.label("native")
    p.imm(0x09, temp, char, -0xFA)
    p.imm(0x0B, temp, temp, 5)
    p.branch(temp, 0, "advance")
    p.reg(0x23, temp, limit, cursor)
    p.imm(0x0B, temp, temp, 2)
    p.branch(temp, 0, "advance", equal=False)
    p.imm(0x24, follower, cursor, 1)
    p.emit(0)
    p.imm(0x0B, temp, follower, 0xE7)
    p.branch(temp, 0, "advance")
    p.imm(0x0D, width, 0, 2)
    p.label("advance")
    p.reg(0x21, cursor, cursor, width)
    p.imm(0x09, 2, 2, 1)
    p.branch(0, 0, "next")
    p.label("done")
    p.reg(0x23, 3, last, base)
    p.reg(0x23, 7, cursor, base)
    p.reg(0x08, 0, 31)
    p.emit(0)
    return p.binary(SCAN)


def delete_program():
    p = Program()
    p.imm(0x09, 29, 29, -0x18)
    p.imm(0x2B, 31, 29, 0x10)
    p.emit(jump(SCAN, link=True), 0)
    p.constant(8, NAME_BUFFER)
    p.reg(0x21, 9, 8, 3)
    p.imm(0x0D, 10, 0, 0xFF)
    p.imm(0x28, 3, 8, 0x10)
    p.label("clear")
    p.imm(0x28, 10, 9, 0)
    p.imm(9, 9, 9, 1)
    p.imm(0x09, 3, 3, 1)
    p.reg(0x2B, 11, 3, 7)
    p.branch(11, 0, "clear", equal=False)
    p.imm(0x23, 31, 29, 0x10)
    p.imm(0x09, 29, 29, 0x18)
    p.reg(0x08, 0, 31)
    p.emit(0)
    return p.binary(DELETE)


def caret_program():
    p = Program()
    p.imm(9, 29, 29, -24)
    p.imm(0x2B, 31, 29, 20)
    p.emit(jump(SCAN, link=True), 0)
    p.reg(0x21, 11, 2)
    p.emit(jump(NAME_POLICY, link=True), 0)
    p.reg(0x2B, 8, 11, 2)
    p.branch(8, 0, "return", equal=False)
    p.imm(9, 11, 2, -1)
    p.label("return")
    p.reg(0x21, 2, 11)
    p.imm(0x23, 31, 29, 20)
    p.imm(9, 29, 29, 24)
    p.reg(8, 0, 31)
    p.emit(0)
    return p.binary(CARET)


def underline_program():
    p = Program()
    p.constant(8, NAME_TARGET)
    p.imm(0x23, 9, 8, 0)
    p.imm(0x0D, 10, 0, 9)
    p.imm(0x0D, 11, 0, PARTY_NAME_CELLS)
    p.branch(9, 10, "compare", equal=False)
    p.imm(0x0D, 11, 0, CHOCOBO_NAME_CELLS)
    p.label("compare")
    p.reg(0x2B, 2, 18, 11)
    p.imm(9, 16, 16, NAME_CELL)
    p.branch(2, 0, "finish")
    p.emit(jump(MENU_RAM + 0x104C), 0)
    p.label("finish")
    p.emit(jump(MENU_RAM + 0x10A4), 0)
    return p.binary(UNDERLINE)


def initial_name_program(unnamed_cloud):
    p = Program()
    p.constant(8, NAME_TARGET)
    p.imm(0x23, 9, 8, 0)
    p.emit(0)
    p.imm(0x0B, 8, 9, 9)
    p.branch(8, 0, "default")
    p.shift(0, 8, 9, 5)
    p.reg(0x21, 8, 8, 9)
    p.shift(0, 8, 8, 2)
    p.constant(4, PARTY_NAMES)
    p.reg(0x21, 4, 4, 8)
    p.branch(9, 0, "load", equal=False)
    # New Game initially calls Cloud "ex-SOLDIER". Keep the original name
    # prompt for that role string, and use a stored Cloud name on re-entry.
    for at in range(0, len(unnamed_cloud), 4):
        word = unnamed_cloud[at:at + 4]
        p.imm(0x23, 10, 4, at)
        if len(word) < 4:
            p.constant(11, (1 << (len(word) * 8)) - 1)
            p.reg(0x24, 10, 10, 11)
        p.constant(11, int.from_bytes(word, "little"))
        p.branch(10, 11, "load", equal=False)
    p.label("default")
    p.emit(jump(RESET_NAME), 0)
    p.label("load")
    p.imm(0x24, 8, 4, 0)
    p.imm(0x0D, 11, 0, 0xFF)
    p.branch(8, 11, "default")
    p.emit(jump(COPY_TO_EDIT_BUFFER), 0)
    return p.binary(OPEN_NAME)


def reset_program():
    p = Program()
    p.constant(8, NAME_TARGET)
    p.imm(0x23, 9, 8, 0)
    p.emit(0)
    p.shift(0, 8, 9, 1)
    p.reg(0x21, 8, 8, 9)
    p.shift(0, 8, 8, 2)
    p.constant(4, MENU_RAM + 0x8E34)
    p.reg(0x21, 4, 4, 8)
    p.emit(jump(COPY_TO_EDIT_BUFFER), 0)
    return p.binary(RESET_NAME)


def load_buffer_program():
    p = Program()
    p.constant(8, NAME_BUFFER)
    p.reg(0x21, 9, 0)
    p.imm(0x0D, 10, 0, 0xFF)
    p.label("copy")
    p.imm(0x24, 11, 4, 0)
    p.imm(9, 4, 4, 1)
    p.branch(11, 10, "done")
    p.imm(0x28, 11, 8, 0)
    p.imm(9, 8, 8, 1)
    p.imm(9, 9, 9, 1)
    p.imm(0x0B, 11, 9, PARTY_NAME_BYTES)
    p.branch(11, 0, "copy", equal=False)
    p.label("done")
    p.imm(0x28, 10, 8, 0)
    p.reg(0x21, 11, 9)
    p.label("pad")
    p.imm(0x0B, 12, 11, CHOCOBO_NAME_BYTES)
    p.branch(12, 0, "length")
    p.imm(9, 8, 8, 1)
    p.imm(9, 11, 11, 1)
    p.imm(0x28, 10, 8, 0)
    p.branch(0, 0, "pad")
    p.label("length")
    p.constant(8, NAME_BYTES)
    p.imm(0x28, 9, 8, 0)
    p.reg(8, 0, 31)
    p.emit(0)
    return p.binary(COPY_TO_EDIT_BUFFER)


def confirm_program():
    address = MENU_RAM + 0xD5C
    p = Program()
    src, dst, mirror, length, ff, value, target = range(8, 15)
    p.constant(src, NAME_BUFFER)
    p.imm(0x24, value, src, 0)
    p.imm(0x0D, ff, 0, 0xFF)
    p.branch(value, ff, "return")
    p.constant(target, NAME_TARGET)
    p.imm(0x23, target, target, 0)
    p.imm(0x0D, length, 0, 9)
    p.reg(0x21, mirror, 0)
    p.branch(target, length, "chocobo")
    p.shift(0, length, target, 5)
    p.reg(0x21, length, length, target)
    p.shift(0, length, length, 2)
    p.constant(dst, PARTY_NAMES)
    p.reg(0x21, dst, dst, length)
    p.imm(0x0D, length, 0, PARTY_NAME_BYTES)
    p.branch(target, 0, "copy", equal=False)
    p.constant(mirror, PARTY_NAMES + 6 * 0x84)
    p.branch(0, 0, "copy")
    p.label("chocobo")
    p.constant(dst, RACE_NAME)
    p.imm(0x0D, length, 0, CHOCOBO_NAME_BYTES)
    p.label("copy_race")
    p.imm(0x24, value, src, 0)
    p.imm(9, src, src, 1)
    p.imm(0x28, value, dst, 0)
    p.imm(9, dst, dst, 1)
    p.imm(9, length, length, -1)
    p.branch(length, 0, "copy_race", equal=False)
    p.imm(0x28, ff, dst, 0)
    p.branch(0, 0, "saved")
    p.label("copy")
    # Write a complete bounded name and its terminator. Keep the original
    # party stride, Cloud's mirror and the race input's separate FF byte.
    p.imm(0x24, value, src, 0)
    p.imm(9, src, src, 1)
    p.imm(0x28, value, dst, 0)
    p.imm(9, dst, dst, 1)
    p.branch(mirror, 0, "copied")
    p.imm(0x28, value, mirror, 0)
    p.imm(9, mirror, mirror, 1)
    p.label("copied")
    p.branch(value, ff, "saved")
    p.imm(9, length, length, -1)
    p.branch(length, 0, "copy", equal=False)
    p.imm(0x28, ff, dst, 0)
    p.branch(mirror, 0, "saved")
    p.imm(0x28, ff, mirror, 0)
    p.label("saved")
    p.constant(8, 0x801DC028)
    p.imm(0x0D, 9, 0, 2)
    p.imm(0x2B, 9, 8, 0)
    p.label("return")
    p.emit(jump(MENU_RAM + 0xE8C), 0)
    return p.binary(address)


def page_action_program():
    p = Program()
    p.constant(8, PAGE_NUMBER)
    p.imm(0x23, 9, 8, 0)
    p.emit(0)
    p.branch(4, 0, "latin")
    p.reg(0x21, 9, 9, 4)
    p.imm(0x0B, 10, 9, LATIN_PAGE + 1)
    p.branch(10, 0, "wrap")
    p.branch(0, 0, "save")
    p.label("wrap")
    p.imm(0x0A, 10, 9, 0)
    p.branch(10, 0, "zero")
    p.label("latin")
    p.imm(0x0D, 9, 0, LATIN_PAGE)
    p.branch(0, 0, "save")
    p.label("zero")
    p.reg(0x21, 9, 0)
    p.label("save")
    p.imm(0x2B, 9, 8, 0)
    p.emit(jump(CLAMP), 0)
    return p.binary(PAGE_ACTION)


def clamp_program():
    p = Program()
    p.constant(8, PAGE_NUMBER)
    p.imm(0x23, 9, 8, 0)
    p.imm(0x0D, 10, 0, 9)
    p.imm(0x0D, 11, 0, LATIN_PAGE)
    p.branch(9, 11, "apply", equal=False)
    p.imm(0x0D, 10, 0, LATIN_ROWS)
    p.label("apply")
    p.constant(8, MENU_RAM + 0x9703)
    p.imm(0x28, 10, 8, 2)
    p.imm(0x29, 10, 8, -5)
    p.imm(0x24, 9, 8, 0)
    p.emit(0)
    p.reg(0x2B, 11, 9, 10)
    p.branch(11, 0, "limit")
    p.reg(0x08, 0, 31)
    p.emit(0)
    p.label("limit")
    p.imm(0x09, 10, 10, -1)
    p.imm(0x28, 10, 8, 0)
    p.reg(0x08, 0, 31)
    p.emit(0)
    return p.binary(CLAMP)


def draw_key_program(runtime=None):
    if runtime and runtime.get("small_mode"):
        from font import name_small_cache

        cache = name_small_cache.entries(runtime)
        p = Program()
        p.constant(8, PAGE_NUMBER)
        p.imm(0x23, 4, 8, 0)
        p.reg(0x21, 5, 18)
        p.reg(0x21, 6, 19)
        p.emit(jump(LOOKUP, link=True), 0)
        # Empty grid cells are input keys, but emit no glyph or GPU packet.
        p.imm(9, 8, 0, (0xFF00 | SPACE_CODE) - 0x10000)
        p.branch(2, 8, "next")
        p.imm(0x2B, 2, 29, 0x30)
        p.reg(0x21, 4, 16)
        p.imm(9, 5, 20, KEY_Y)
        p.constant(8, name_small_cache.STATE)
        p.imm(0x23, 9, 8, 12)
        p.emit(0)
        p.branch(9, 0, "uncached")
        p.shift(0, 9, 19, 3)
        p.shift(0, 10, 19, 1)
        p.reg(0x21, 9, 9, 10)
        p.reg(0x21, 9, 9, 18)
        p.reg(0x21, 8, 8, 9)
        p.imm(0x24, 6, 8, 16)
        p.emit(0)
        p.imm(0x0B, 9, 6, name_small_cache.SLOTS)
        p.branch(9, 0, "uncached")
        p.emit(jump(cache["draw"], link=True), 0)
        p.emit(jump(0x801D0F78), 0)
        p.label("uncached")
        p.imm(9, 6, 29, 0x30)
        p.emit(jump(runtime["small_draw"], link=True), 0x34070007)
        p.label("next")
        p.emit(jump(0x801D0F78), 0)
        return p.binary(DRAW_KEY)
    p = Program()
    p.shift(0, 8, 19, 3)
    p.shift(0, 9, 19, 1)
    p.reg(0x21, 8, 8, 9)
    p.reg(0x21, 8, 8, 18)
    p.shift(0, 8, 8, 1)
    p.constant(9, KEY_ALIASES)
    p.reg(0x21, 8, 8, 9)
    p.imm(0x25, 2, 8, 0)
    p.imm(0x0D, 9, 0, 0xFFFF)
    p.branch(2, 9, "next")
    p.imm(0x0D, 9, 0, 0xFF00 | SPACE_CODE)
    p.branch(2, 9, "next")
    p.imm(0x29, 2, 29, 0x30)
    p.imm(0x0D, 9, 0, 0xFF)
    p.imm(0x28, 9, 29, 0x32)
    p.reg(0x21, 4, 16)
    p.imm(0x09, 5, 20, KEY_Y)
    p.imm(0x09, 6, 29, 0x30)
    p.emit(jump(DRAW_STRING, link=True))
    p.imm(0x0D, 7, 0, 7)
    p.label("next")
    p.emit(jump(0x801D0F78), 0)
    return p.binary(DRAW_KEY)


def draw_name_program():
    p = Program()
    sp, ra = 29, 31
    cursor, x = 16, 17
    glyph, trail, end = 8, 9, 10
    p.imm(9, sp, sp, -0x20)
    p.imm(0x2B, cursor, sp, 0x14)
    p.imm(0x2B, x, sp, 0x18)
    p.constant(cursor, NAME_TEXT)
    p.imm(9, x, 0, NAME_X)
    p.label("next")
    p.imm(0x24, glyph, cursor, 0)
    p.imm(9, end, 0, 255)
    p.branch(glyph, end, "finish")
    p.imm(0x28, glyph, sp, 0x10)
    p.imm(9, cursor, cursor, 1)
    # The page cache has already converted rare glyphs to two-byte FE aliases.
    p.imm(0x0B, trail, glyph, 0xFA)
    p.branch(trail, 0, "single", equal=False)
    p.imm(0x24, trail, cursor, 0)
    p.imm(9, cursor, cursor, 1)
    p.imm(0x28, trail, sp, 0x11)
    p.imm(0x28, end, sp, 0x12)
    p.branch(0, 0, "draw")
    p.label("single")
    p.imm(0x28, end, sp, 0x11)
    p.label("draw")
    p.reg(0x21, 4, x)
    p.imm(9, 5, 0, 52)
    p.imm(9, 6, sp, 0x10)
    p.emit(jump(DRAW_STRING, link=True), 0x34070007)
    p.imm(9, x, x, NAME_CELL)
    p.imm(0x0B, end, x, NAME_X + LEGACY_NAME_CELLS * NAME_CELL)
    p.branch(end, 0, "next", equal=False)
    p.label("finish")
    p.imm(0x23, cursor, sp, 0x14)
    p.imm(0x23, x, sp, 0x18)
    p.imm(9, sp, sp, 0x20)
    p.emit(jump(0x801D10E8), 0)
    return p.binary(DRAW_NAME)


def frame_program(runtime=None):
    p = Program()
    p.imm(0x09, 29, 29, -0x18)
    p.imm(0x2B, 31, 29, 0x10)
    p.emit(jump(CLAMP, link=True), 0)
    p.emit(jump(CACHE_INIT, link=True), 0)
    if runtime and runtime.get("small_mode"):
        from font import name_small_cache

        p.emit(jump(name_small_cache.entries(runtime)["prepare"], link=True), 0)
    p.emit(jump(INDICATOR, link=True), 0)
    p.imm(0x23, 31, 29, 0x10)
    p.constant(23, MENU_RAM + 0x8EEC)
    p.imm(0x09, 29, 29, 0x18)
    p.reg(0x08, 0, 31)
    p.emit(0)
    return p.binary(FRAME)


def indicator_program():
    p = Program()
    p.imm(0x09, 29, 29, -0x18)
    p.imm(0x2B, 31, 29, 0x10)
    p.constant(8, PAGE_NUMBER)
    p.imm(0x23, 8, 8, 0)
    p.imm(0x0D, 9, 0, LATIN_PAGE)
    p.branch(8, 9, "done")
    p.imm(0x09, 8, 8, 1)
    p.imm(0x0D, 9, 0, 10)
    p.reg(0x1B, 0, 8, 9)
    p.reg(0x12, 10, 0)
    p.reg(0x10, 11, 0)
    p.imm(0x09, 10, 10, 0x33)
    p.imm(0x09, 11, 11, 0x33)
    p.constant(6, INDICATOR_TEXT)
    p.imm(0x28, 10, 6, 0)
    p.imm(0x28, 11, 6, 1)
    p.imm(0x0D, 10, 0, 0xD4)
    p.imm(0x28, 10, 6, 2)
    p.imm(0x0D, 10, 0, 0x33 + HANGUL_PAGES // 10)
    p.imm(0x28, 10, 6, 3)
    p.imm(0x0D, 10, 0, 0x33 + HANGUL_PAGES % 10)
    p.imm(0x28, 10, 6, 4)
    p.imm(0x0D, 10, 0, 0xFF)
    p.imm(0x28, 10, 6, 5)
    p.imm(0x0D, 4, 0, 240)
    p.imm(0x0D, 5, 0, KEY_Y)
    p.emit(jump(SMALL_DRAW, link=True))
    p.imm(0x0D, 7, 0, 7)
    # The ordering table executes backwards: queue this mode after the small
    # indicator so it executes before it, independently of the large key grid.
    p.reg(0x21, 4, 0)
    p.imm(0x09, 5, 0, 1)
    p.imm(0x0D, 6, 0, 0x7F)
    p.address(7, "page_rectangle")
    p.emit(jump(0x800269E0, link=True), 0)
    p.label("done")
    p.imm(0x23, 31, 29, 0x10)
    p.imm(0x09, 29, 29, 0x18)
    p.reg(0x08, 0, 31)
    p.emit(0)
    p.data("page_rectangle", pack("<4H", 0, 0, 256, 256))
    return p.binary(INDICATOR)


def exit_program(runtime):
    p = Program()
    p.emit(jump(RESTORE, link=True), 0)
    if runtime and runtime.get("small_mode"):
        from font import name_small_cache

        p.emit(jump(name_small_cache.entries(runtime)["restore"], link=True), 0)
    p.constant(4, RARE_DATA)
    p.emit(jump(runtime["rebuild_blob"], link=True), 0)
    p.imm(0x23, 31, 29, 0x18)
    p.imm(0x23, 17, 29, 0x14)
    p.imm(0x23, 16, 29, 0x10)
    p.imm(0x09, 29, 29, 0x20)
    p.reg(0x08, 0, 31)
    p.emit(0)
    return p.binary(EXIT)


def bundle(core, charset, characters, runtime, protected_slots=(), *, unnamed_name=None):
    from font import name_page_cache
    from text import default_names

    if len(core) > 0xC800 or core[0x12EC:0x12F0] != pack("<I", 0x27BDFFE0):
        raise ValueError("the native name-menu main entry differs")
    out = bytearray(LOAD_SIZE)
    out[:len(core)] = core
    if unnamed_name is None:
        unnamed_name = default_names.INIT[0][1]
    unnamed = default_names.official_name(unnamed_name, charset.codes) + b"\xFF"
    programs = [(LOOKUP, lookup_program(), NAME_POLICY), (NAME_POLICY, policy_program(), INSERT),
                (INSERT, insert_program(), SCAN), (SCAN, scan_program(), DELETE),
                (DELETE, delete_program(), PAGE_ACTION),
                (PAGE_ACTION, page_action_program(), UNDERLINE), (UNDERLINE, underline_program(), CLAMP),
                (CLAMP, clamp_program(), CARET), (CARET, caret_program(), DRAW_KEY),
                (DRAW_KEY, draw_key_program(runtime), DRAW_NAME),
                (DRAW_NAME, draw_name_program(), CACHE_INIT),
                (FRAME, frame_program(runtime), INDICATOR),
                (INDICATOR, indicator_program(), EXIT),
                (EXIT, exit_program(runtime), MENU_RAM + 0xE000),
                (MENU_RAM + 0xD5C, confirm_program(), MENU_RAM + 0xE84),
                (RESET_NAME, reset_program(), COPY_TO_EDIT_BUFFER),
                (COPY_TO_EDIT_BUFFER, load_buffer_program(), MENU_RAM + 0x420),
                (OPEN_NAME, initial_name_program(unnamed), STATE)]
    if runtime and runtime.get("small_mode"):
        from font import name_small_cache, name_render

        code, _ = name_small_cache.build(runtime, name_render.build(runtime)[1]["packet_room"])
        programs = [(addr, code, name_small_cache.ADDRESS if addr == EXIT else limit)
                    for addr, code, limit in programs]
        programs.append((name_small_cache.ADDRESS, code, name_small_cache.LIMIT))
        out[name_small_cache.RECT - MENU_RAM:name_small_cache.RECT - MENU_RAM + 8] = pack("<4H", *name_small_cache.RECTANGLE)
    programs.extend(((CACHE_INIT, name_page_cache.cache_init_program(protected_slots), CACHE_ADD),
                     (CACHE_ADD, name_page_cache.cache_add_program(), RESTORE),
                     (RESTORE, name_page_cache.restore_program(), FRAME)))
    for address, code, limit in programs:
        if address + len(code) > limit:
            raise ValueError(f"extended name helper exceeds its allocation at {address:#x}")
        at = address - MENU_RAM
        out[at:at + len(code)] = code

    def words(at, *items):
        pack_into(f"<{len(items)}I", out, at, *items)

    words(0x05C0, jump(OPEN_NAME, link=True))
    words(0x05D8, jump(LOOKUP), 0)
    words(0x0688, jump(INSERT), 0)
    words(0x06F8, jump(DELETE), 0)
    words(0x1034, jump(CARET, link=True))
    words(0x0EE4, jump(DRAW_KEY), 0)
    words(0x10A4, jump(DRAW_NAME), 0)
    words(0x0EC4, jump(FRAME, link=True), 0)
    words(0x1498, jump(EXIT), 0)
    for at, direction in ((0xA10, -1), (0xA50, 1)):
        words(at, jump(PAGE_ACTION, link=True), 0x24040000 | (direction & 0xFFFF), jump(MENU_RAM + 0xA88), 0)
    words(0xA88, jump(CLAMP, link=True), 0, jump(MENU_RAM + 0xABC), 0)
    for at, direction in ((0xD00, -1), (0xD10, 1), (0xD24, 0)):
        words(at, jump(PAGE_ACTION, link=True), 0x24040000 | (direction & 0xFFFF), jump(MENU_RAM + 0xE8C), 0)
    words(0xB14, 0x24A50000 | (KEY_Y + 2))
    words(0xC2C, 0x24A50000 | (KEY_Y + 1))
    words(0xFA8, 0x34100000 | KEY_Y)
    # Start, stride and count are shared with the fixed-cell preview.
    words(0x1040, 0x34100000 | NAME_X)
    words(0x1098, jump(UNDERLINE), 0, 0)
    # Prev/next are actions. Only the Latin page button represents a current mode.
    color = Program()
    color.imm(0x0F, 2, 0, 0x801E)
    color.imm(0x23, 2, 2, -0x7024)
    color.imm(0x0E, 3, 19, 2)  # Independent instruction fills the R3000 load delay.
    color.imm(0x0E, 2, 2, LATIN_PAGE)
    color.imm(0x0B, 3, 3, 1)
    color.imm(0x0B, 2, 2, 1)
    color.reg(0x24, 2, 2, 3)
    color.imm(0x0D, 7, 0, 7)
    color.reg(0x23, 7, 7, 2)
    words(0xFB8, *unpack_from("<9I", color.binary(MENU_RAM + 0xFB8)))
    for at, label in ((0x8EAC, "이전"), (0x8EB4, "다음"), (0x8EBC, "영숫자")):
        encoded = b"".join(charset.codes[char] for char in label) + b"\xFF"
        if len(encoded) > 8:
            raise ValueError("the name-page button exceeds its native slot")
        out[at:at + 8] = encoded.ljust(8, b"\0")
    out[RARE_DATA - MENU_RAM:RARE_DATA - MENU_RAM + len(charset.records)] = charset.records
    if len(characters) != HANGUL_KEYS:
        raise ValueError("the name keyboard table has the wrong number of keys")
    keys = key_words(characters, charset)
    out[KEY_TABLE - MENU_RAM:KEY_TABLE - MENU_RAM + len(keys)] = keys
    latin = latin_words(core, charset)
    if RARE_DATA + len(charset.records) > KEY_TABLE or LATIN_TABLE + len(latin) > BACKUPS:
        raise ValueError("name glyphs or keyboard tables overlap the next resource")
    at = LATIN_TABLE - MENU_RAM
    out[at:at + len(latin)] = latin
    pack_into("<I", out, CACHE_PAGE - MENU_RAM, 0xFFFFFFFF)
    return bytes(out)
