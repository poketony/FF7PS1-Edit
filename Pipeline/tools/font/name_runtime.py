"""Name-only Hangul extension; renderer lookup never performs disc I/O."""

import gzip
from dataclasses import dataclass
from hashlib import sha256
from struct import pack, unpack_from

from common import lzss
from common.disc import DATA_SECTOR, RAW_SECTOR, form1_sector
from font.disc_bank import GLYPHS_PER_SECTOR, JP_LZS_ADDRESS, RECORD_BYTES, decompress_sector
from font.name_keyboard import RESTORED_SYMBOLS, letter_glyph
from font.psx_pages import read_glyph_source
from font.psx_test import Program
from font.rasterize import ks_hangul
from font.stage import native_fonts, window_sections


NAME_BYTES = 6  # Fixed stable and race payload.
PARTY_NAME_BYTES = 10  # Existing 12-byte party slot leaves room for FF and its final byte.
RARE_PREFIX = 0xF8
RARE_RADIX = 231
RARE_HIGH = 0x10
RARE_COUNT = 1180
SCALAR_SYMBOLS = ("~",)  # Append only; existing saved-name and symbol IDs stay fixed.
GLYPH_COUNT = RARE_COUNT + len(RESTORED_SYMBOLS) + len(SCALAR_SYMBOLS)
RARE_REPERTOIRE_SHA256 = "6ee534d070d812670d6bd7a4b7f6145a01d7c3e39999ac0d8e4dc5461ba0ca8b"
CACHE_SLOTS = 84
CACHE_STRIDE = 37
RESIDENT_CACHE_SLOTS = 32
# The CRT reserves this prefix of its original heap before any allocation.
# Keep it below 0x800A0000, where the low native overlays start.
OVERFLOW_CACHE_RAM = 0x8009F4E8
OVERFLOW_CACHE_BYTES = (CACHE_SLOTS - RESIDENT_CACHE_SLOTS) * CACHE_STRIDE
KERNEL_RAM = 0x80063524
KERNEL_CAPACITY = 0x5DEC
KERNEL_MEMBER = 9
CD_LOAD_FILE = 0x80033EB0
MENU_RAM = 0x801D0000
MENU_CORE_BYTES = 0xC800
MENU_CODE_OFFSET = 0xC800
MENU_RARE_OFFSET = 0xE000
MENU_KEYS_OFFSET = 0x18B60
MENU_BACKUP_OFFSET = 0x19D00
MENU_LOAD_LIMIT = 0x1C000
HEADER_OFFSET = 0
ORDINALS_OFFSET = 0x40
RECORDS_OFFSET = (ORDINALS_OFFSET + CACHE_SLOTS * 2 + 3) & ~3
TILE_OFFSET = (RECORDS_OFFSET + RESIDENT_CACHE_SLOTS * CACHE_STRIDE + 3) & ~3
DRAW_OFFSET = TILE_OFFSET + 72
DRAW_BYTES = 0x850
CODE_OFFSET = 0x12D0
TILE_X, TILE_Y = 832, 388
STATIC_MENU_ORDINALS = (1021, 1105, 188)  # 튜, 험, 눕; fixed by RARE_REPERTOIRE_SHA256.
SAVE_HEADER_NAMES = 0x801E38D0
SAVE_HEADER_COUNT = 15
SAVE_HEADER_STRIDE = 0x54
# JP Savemap party[9].name, stable names[6], race temporary name[1].
NAME_RANGES = ((0x8009BD98, 9, 0x84), (0x8009CBF8, 6, 6), (0x8009CAD8, 1, 6))


@dataclass(frozen=True)
class Charset:
    codes: dict
    rare: tuple
    records: bytes


def encode_rare(ordinal):
    if not 0 <= ordinal < GLYPH_COUNT:
        raise ValueError("rare name ordinal is outside the fixed repertoire")
    return bytes((RARE_PREFIX, RARE_HIGH + ordinal // RARE_RADIX, ordinal % RARE_RADIX))


def decode_rare(raw):
    if len(raw) != 3 or raw[0] != RARE_PREFIX or raw[2] >= RARE_RADIX:
        return None
    ordinal = (raw[1] - RARE_HIGH) * RARE_RADIX + raw[2]
    return ordinal if 0 <= ordinal < GLYPH_COUNT else None


def name_ordinals(raw):
    """Read at most the saved six bytes, ignoring native trailing bytes."""
    result = []
    at = 0
    raw = raw[:NAME_BYTES]
    while at < len(raw) and raw[at] != 0xFF:
        ordinal = decode_rare(raw[at:at + 3])
        if ordinal is not None:
            result.append(ordinal)
            at += 3
        elif (0xFA <= raw[at] <= 0xFE and at + 1 < len(raw)
              and raw[at + 1] < (0xD2 if raw[at] == 0xFE else 0xE7)):
            at += 2
        else:
            at += 1
    return result


def build_charset(codes, glyph_source, japanese_window):
    characters, packed, widths = read_glyph_source(glyph_source)
    hangul = ks_hangul()
    native = {char: codes[char] for char in hangul if char in codes}
    rare = tuple(char for char in hangul if char not in native)
    if len(native) != 1170 or len(rare) != RARE_COUNT:
        raise ValueError("the native name-font repertoire changed; do not silently renumber saved rare names")
    if sha256("".join(rare).encode("utf-8")).hexdigest() != RARE_REPERTOIRE_SHA256:
        raise ValueError("the fixed rare name codebook changed; existing save names would be renumbered")
    lookup = {char: i for i, char in enumerate(characters)}
    # Generated glyphs use ink2; native WINDOW CLUTs use ink3. FIELD
    # insertions already make this conversion. Keep the advance byte intact.
    from font.field_runtime import NATIVE_INK
    records = b"".join(packed[lookup[char] * 36:(lookup[char] + 1) * 36].translate(NATIVE_INK)
                       + bytes((widths[lookup[char]],)) for char in rare)
    merged = dict(codes)
    merged.update((char, encode_rare(i)) for i, char in enumerate(rare))
    if len({merged[char] for char in hangul}) != 2350:
        raise ValueError("the Hangul name encoding contains a collision")
    from font.brackets import shifted

    metrics, japanese_banks = native_fonts(japanese_window)
    for ordinal, (slot, symbol) in enumerate(RESTORED_SYMBOLS.items(), RARE_COUNT):
        pixels = letter_glyph(japanese_banks, bytes((slot,)))
        if not any(pixels):
            raise ValueError(f"original name symbol {symbol} has no large glyph pixels")
        bearing = metrics[slot] >> 5
        levels = shifted(bytes(value // 85 for value in pixels), bearing)
        bitmap = bytes(sum(levels[at + shift] << (2 * shift) for shift in range(4))
                       for at in range(0, len(levels), 4))
        records += bitmap + bytes(((metrics[slot] & 31) + bearing,))
        merged[symbol] = encode_rare(ordinal)
    for ordinal, symbol in enumerate(SCALAR_SYMBOLS, RARE_COUNT + len(RESTORED_SYMBOLS)):
        slot = lookup[symbol]
        records += packed[slot * 36:(slot + 1) * 36].translate(NATIVE_INK) + bytes((widths[slot],))
        merged[symbol] = encode_rare(ordinal)
    return Charset(merged, rare, records)


def packed_bank(charset):
    if len(charset.rare) != RARE_COUNT or len(charset.records) != GLYPH_COUNT * RECORD_BYTES:
        raise ValueError("incomplete rare name glyph bank")
    blocks = []
    for first in range(0, GLYPH_COUNT, GLYPHS_PER_SECTOR):
        count = min(GLYPHS_PER_SECTOR, GLYPH_COUNT - first)
        raw = charset.records[first * RECORD_BYTES:(first + count) * RECORD_BYTES]
        data = lzss.compress(raw)
        if len(data) + 4 > DATA_SECTOR:
            raise ValueError("a rare name glyph group exceeds its one-sector allocation")
        block = (pack("<I", len(data)) + data).ljust(DATA_SECTOR, b"\0")
        if decompress_sector(block, count) != raw:
            raise ValueError("rare name glyph sector did not round trip")
        blocks.append(block)
    return b"".join(blocks)


def resource_bytes(charset, menu_bundle, first_lba, small_bank=b""):
    if not MENU_CORE_BYTES <= len(menu_bundle) <= MENU_LOAD_LIMIT:
        raise ValueError("expanded name menu exceeds the established overlay load range")
    if menu_bundle[MENU_RARE_OFFSET:MENU_RARE_OFFSET + len(charset.records)] != charset.records:
        raise ValueError("the menu preview blob and resident font bank differ")
    bank = packed_bank(charset)
    bank_at = (len(menu_bundle) + DATA_SECTOR - 1) // DATA_SECTOR
    if len(small_bank) not in (0, 43008):
        raise ValueError("invalid full small-font resource size")
    data = menu_bundle.ljust(bank_at * DATA_SECTOR, b"\0") + bank + small_bank
    raw = b"".join(form1_sector(first_lba + i // DATA_SECTOR, data[i:i + DATA_SECTOR])
                   for i in range(0, len(data), DATA_SECTOR))
    return raw, {"bank_lba": first_lba + bank_at, "bank_sectors": len(bank) // DATA_SECTOR,
                 "menu_lba": first_lba, "menu_bytes": len(menu_bundle),
                 "small_bank_lba": first_lba + bank_at + len(bank) // DATA_SECTOR,
                 "small_bank_sectors": len(small_bank) // DATA_SECTOR,
                 "track_sectors": len(raw) // RAW_SECTOR, "track_sha256": sha256(raw).hexdigest(),
                 "rare_repertoire_sha256": sha256("".join(charset.rare).encode("utf-8")).hexdigest()}


def track2_cue(filename, source_sectors, common_lba):
    gap = common_lba - source_sectors
    if gap < 0 or '"' in filename or "\n" in filename or "\r" in filename:
        raise ValueError("invalid shared font track or pregap")
    lines = [f'FILE "{filename}" BINARY', '  TRACK 02 MODE2/2352']
    if gap:
        seconds, frames = divmod(gap, 75)
        minutes, seconds = divmod(seconds, 60)
        lines.append(f"    PREGAP {minutes:02}:{seconds:02}:{frames:02}")
    lines.append('    INDEX 01 00:00:00')
    return "\n".join(lines) + "\n"


def scratch_tile(window):
    """Return the full original FE00 tile, including its existing lower plane."""
    texture = window_sections(window)[2]
    header = 8 + unpack_from("<I", texture, 8)[0]
    _, x, y, width, height = unpack_from("<I4H", texture, header)
    if (x, y, width, height) != (TILE_X, TILE_Y, 64, 120):
        raise ValueError("the naming renderer scratch texture changed")
    pixels = texture[header + 12:]
    tile = b"".join(pixels[row * width * 2:row * width * 2 + 6] for row in range(12))
    if len(tile) != 72:
        raise ValueError("the naming renderer scratch tile is incomplete")
    return tile


def _jal(address):
    return 0x0C000000 | (address >> 2 & 0x03FFFFFF)


def runtime_bytes(base, bank_lba, stock_tile=bytes(72), draw_code=b"", small=None, scalar_ordinals=()):
    if base & 3 or len(stock_tile) != 72 or len(draw_code) > DRAW_BYTES:
        raise ValueError("invalid resident name-runtime alignment, scratch tile or renderer size")
    if TILE_OFFSET + 72 > DRAW_OFFSET:
        raise ValueError("name cache overwrites the resident renderer reservation")
    p = Program()
    draw_bytes = 0x740 if small is not None else DRAW_BYTES
    if len(draw_code) > draw_bytes:
        raise ValueError("renderer exceeds the selected resident reservation")
    p.emit(*([0] * ((DRAW_OFFSET + draw_bytes) // 4)))
    # Header: count, ready, bank LBA, repertoire count, version, magic.
    p.words[:6] = [0, 0, bank_lba, GLYPH_COUNT, 1, 0x4E374646]
    p.words[ORDINALS_OFFSET // 4:RECORDS_OFFSET // 4] = [0xFFFFFFFF] * ((CACHE_SLOTS + 1) // 2)
    p.words[TILE_OFFSET // 4:(TILE_OFFSET + 72) // 4] = unpack_from("<18I", stock_tile)
    padded_draw = draw_code.ljust((len(draw_code) + 3) & ~3, b"\0")
    p.words[DRAW_OFFSET // 4:(DRAW_OFFSET + len(padded_draw)) // 4] = unpack_from(f"<{len(padded_draw) // 4}I", padded_draw)
    v0, v1, a0, a1, a2, a3 = 2, 3, 4, 5, 6, 7
    t0, t1, t2, t3, t4, t5, t6, t7 = range(8, 16)
    s0, s1, s2, s3, s4, s5, s6, s7 = range(16, 24)
    sp, ra = 29, 31

    def load(op, target, source, offset):
        p.imm(op, target, source, offset)
        p.emit(0)  # Real R3000 load delay, also exercised by the narrow CPU checks.

    def finish(frame, saved):
        for index, register in enumerate(saved):
            p.imm(0x23, register, sp, 16 + index * 4)
        p.imm(0x23, ra, sp, 16 + len(saved) * 4)
        p.imm(0x09, sp, sp, frame)
        p.reg(0x08, 0, ra)
        p.emit(0)

    def start(frame, saved):
        p.imm(0x09, sp, sp, -frame)
        for index, register in enumerate((*saved, ra)):
            p.imm(0x2B, register, sp, 16 + index * 4)

    def cache_pointer(target, slot, stem):
        p.shift(0, t0, slot, 5)
        p.shift(0, t3, slot, 2)
        p.reg(0x21, t0, t0, t3)
        p.reg(0x21, t0, t0, slot)
        p.constant(target, base + RECORDS_OFFSET)
        p.imm(0x0B, t3, slot, RESIDENT_CACHE_SLOTS)
        p.branch(t3, 0, stem + "_record_bank", equal=False)
        p.constant(target, OVERFLOW_CACHE_RAM - RESIDENT_CACHE_SLOTS * CACHE_STRIDE)
        p.label(stem + "_record_bank")
        p.reg(0x21, target, target, t0)

    p.label("lookup")
    p.constant(t0, base)
    load(0x23, t1, t0, 4)
    p.branch(t1, 0, "lookup_miss")
    p.imm(0x0B, t1, a0, GLYPH_COUNT)
    p.branch(t1, 0, "lookup_miss")
    load(0x23, t1, t0, 0)
    p.imm(0x0B, t2, t1, CACHE_SLOTS + 1)
    p.branch(t2, 0, "lookup_miss")
    p.imm(0x09, t0, t0, ORDINALS_OFFSET)
    p.reg(0x21, t2, 0)
    p.label("lookup_loop")
    p.branch(t2, t1, "lookup_miss")
    load(0x25, t3, t0, 0)
    p.branch(t3, a0, "lookup_hit")
    p.imm(0x09, t0, t0, 2)
    p.imm(0x09, t2, t2, 1)
    p.branch(0, 0, "lookup_loop")
    p.label("lookup_hit")
    cache_pointer(v0, t2, "lookup")
    load(0x24, v1, v0, 36)
    p.branch(v1, 0, "lookup_miss")
    p.imm(0x0B, t0, v1, 14)
    p.branch(t0, 0, "lookup_miss")
    p.reg(0x08, 0, ra)
    p.emit(0)
    p.label("lookup_miss")
    p.reg(0x21, v0, 0)
    p.reg(0x08, 0, ra)
    p.reg(0x21, v1, 0)

    # Normal modes cache 16 names and the fixed menu syllables. Save preview swaps
    # to 15 leaders plus 15 bounded place names, without the battle text range.
    p.label("collect")
    start(64, (*range(s0, s7 + 1), 30))
    p.constant(t0, base)
    # Exact positional ID comparison: keep the previous ready count, or -1.
    # Every changed slot poisons it; count equality is checked after collection.
    p.imm(0x23, t1, t0, 0)
    p.imm(0x23, t2, t0, 4)
    p.emit(0)
    p.imm(9, t2, t2, -1)
    p.imm(0x0B, t2, t2, 1)
    p.imm(9, t2, t2, -1)
    p.reg(0x25, t1, t1, t2)
    p.imm(0x2B, t1, sp, 60)
    p.imm(0x2B, 0, t0, 0)
    p.imm(0x2B, 0, t0, 4)
    p.address(s0, "name_ranges")
    p.address(t0, "preview_range")
    load(0x23, t1, t0, 12)
    p.branch(t1, 0, "ranges_ready")
    p.address(s0, "static_ranges")
    p.label("ranges_ready")
    p.reg(0x21, s6, 0)
    p.constant(s7, base + ORDINALS_OFFSET)
    p.label("range_loop")
    load(0x23, s1, s0, 0)
    p.branch(s1, 0, "collect_done")
    load(0x23, s2, s0, 4)
    p.shift(2, t0, s2, 16)
    p.imm(0x2B, t0, sp, 56)
    p.imm(0x0C, s2, s2, 0xFFFF)
    load(0x23, s3, s0, 8)
    load(0x23, 30, s0, 12)
    p.label("name_loop")
    p.imm(0x0C, t0, 30, 1)
    p.branch(t0, 0, "next_name")
    p.reg(0x21, s4, 0)
    p.label("scan_loop")
    load(0x23, t0, sp, 56)
    p.reg(0x2B, t0, s4, t0)
    p.branch(t0, 0, "next_name")
    p.reg(0x21, t1, s1, s4)
    load(0x24, t2, t1, 0)
    p.imm(0x09, t3, 0, 0xFF)
    p.branch(t2, t3, "next_name")
    p.imm(0x09, t3, 0, RARE_PREFIX)
    p.branch(t2, t3, "native_token", equal=False)
    load(0x23, t3, sp, 56)
    p.imm(9, t5, s4, 3)
    p.reg(0x2B, t3, t3, t5)
    p.branch(t3, 0, "native_token", equal=False)
    load(0x24, t3, t1, 1)
    load(0x24, t4, t1, 2)
    p.imm(0x09, t3, t3, -RARE_HIGH)
    p.imm(0x0B, t5, t3, 6)
    p.branch(t5, 0, "native_token")
    p.imm(0x0B, t5, t4, RARE_RADIX)
    p.branch(t5, 0, "native_token")
    # 231 = 256 - 16 - 8 - 1.
    p.shift(0, s5, t3, 8)
    for shift in (4, 3, 0):
        p.shift(0, t5, t3, shift)
        p.reg(0x23, s5, s5, t5)
    p.reg(0x21, s5, s5, t4)
    p.imm(0x0B, t5, s5, GLYPH_COUNT)
    p.branch(t5, 0, "native_token")
    p.reg(0x21, t0, 0)
    p.reg(0x21, t1, s7)
    p.label("duplicate_loop")
    p.branch(t0, s6, "append_ordinal")
    load(0x25, t2, t1, 0)
    p.branch(t2, s5, "rare_consumed")
    p.imm(0x09, t0, t0, 1)
    p.imm(0x09, t1, t1, 2)
    p.branch(0, 0, "duplicate_loop")
    p.label("append_ordinal")
    p.imm(0x0B, t0, s6, CACHE_SLOTS)
    p.branch(t0, 0, "rare_consumed")
    load(0x25, t2, t1, 0)
    p.branch(t2, s5, "same_cached_id")
    p.imm(9, t2, 0, -1)
    p.imm(0x2B, t2, sp, 60)
    p.label("same_cached_id")
    p.imm(0x29, s5, t1, 0)
    p.imm(0x09, s6, s6, 1)
    p.label("rare_consumed")
    p.imm(0x09, s4, s4, 3)
    p.branch(0, 0, "scan_loop")
    p.label("native_token")
    p.imm(0x09, t3, t2, -0xFA)
    p.imm(0x0B, t3, t3, 5)
    p.branch(t3, 0, "one_byte")
    load(0x23, t3, sp, 56)
    p.imm(9, t5, s4, 2)
    p.reg(0x2B, t3, t3, t5)
    p.branch(t3, 0, "one_byte", equal=False)
    load(0x24, t4, t1, 1)
    p.imm(0x09, t3, 0, 0xFE)
    p.branch(t2, t3, "ordinary_bank", equal=False)
    p.imm(0x0B, t3, t4, 0xD2)
    p.branch(0, 0, "bank_checked")
    p.label("ordinary_bank")
    p.imm(0x0B, t3, t4, 0xE7)
    p.label("bank_checked")
    p.branch(t3, 0, "one_byte")
    p.imm(0x09, s4, s4, 1)
    p.label("one_byte")
    p.imm(0x09, s4, s4, 1)
    p.branch(0, 0, "scan_loop")
    p.label("next_name")
    p.shift(2, 30, 30, 1)
    p.reg(0x21, s1, s1, s3)
    p.imm(0x09, s2, s2, -1)
    p.branch(s2, 0, "name_loop", equal=False)
    p.imm(0x09, s0, s0, 16)
    p.branch(0, 0, "range_loop")
    p.label("collect_done")
    p.constant(t0, base)
    p.imm(0x2B, s6, t0, 0)
    load(0x23, t1, sp, 60)
    p.reg(0x26, t1, t1, s6)
    p.imm(0x0B, t1, t1, 1)
    p.imm(0x2B, t1, t0, 4)
    p.reg(0x21, v0, s6)
    finish(64, (*range(s0, s7 + 1), 30))

    p.label("rebuild_blob")
    start(40, (s0, s1, s2, s3))
    p.reg(0x21, s0, a0)
    p.call("collect")
    p.reg(0x21, s3, v0)
    p.constant(s1, base + ORDINALS_OFFSET)
    p.reg(0x21, s2, 0)
    p.label("blob_loop")
    p.branch(s3, 0, "blob_done")
    load(0x25, t0, s1, 0)
    p.shift(0, t1, t0, 5)
    p.shift(0, t2, t0, 2)
    p.reg(0x21, t0, t0, t1)
    p.reg(0x21, t0, t0, t2)
    p.reg(0x21, a0, s0, t0)
    cache_pointer(a1, s2, "blob")
    p.call("copy_record")
    p.imm(0x09, s1, s1, 2)
    p.imm(0x09, s2, s2, 1)
    p.imm(0x09, s3, s3, -1)
    p.branch(0, 0, "blob_loop")
    p.label("blob_done")
    p.constant(t0, base)
    p.imm(0x09, v0, 0, 1)
    p.imm(0x2B, v0, t0, 4)
    load(0x23, v0, t0, 0)
    finish(40, (s0, s1, s2, s3))

    # Caller must choose a CD-idle mode boundary. This is never called by lookup
    # or either renderer. Temporary CD/LZSS buffers occupy a balanced stack frame.
    frame, input_at, output_at = 6848, 64, 2112
    p.label("preload_cd")
    start(frame, tuple(range(s0, s7 + 1)))
    p.call("collect")
    p.reg(0x21, s2, v0)
    p.constant(s0, base + ORDINALS_OFFSET)
    load(0x23, t0, s0, 4 - ORDINALS_OFFSET)
    p.branch(t0, 0, "cd_done", equal=False)
    p.reg(0x21, s3, 0)
    p.imm(0x09, s4, 0, -1)
    p.constant(s5, bank_lba)
    p.label("cd_loop")
    p.branch(s3, s2, "cd_done")
    load(0x25, s6, s0, 0)
    p.shift(2, t0, s6, 7)
    p.branch(t0, s4, "sector_ready")
    p.reg(0x21, s4, t0)
    p.reg(0x21, a0, s5, s4)
    p.imm(0x09, a1, 0, DATA_SECTOR)
    p.imm(0x09, a2, sp, input_at)
    p.reg(0x21, a3, 0)
    p.imm(0x2B, 0, sp, input_at)
    p.emit(_jal(CD_LOAD_FILE), 0)
    load(0x23, t0, sp, input_at)
    p.imm(0x09, t0, t0, -1)
    p.imm(0x0B, t0, t0, DATA_SECTOR - 4)
    p.branch(t0, 0, "cd_failed")
    p.imm(0x09, a0, sp, input_at)
    p.imm(0x09, a1, sp, output_at)
    p.emit(_jal(JP_LZS_ADDRESS), 0)
    p.label("sector_ready")
    p.imm(0x0C, t0, s6, GLYPHS_PER_SECTOR - 1)
    p.shift(0, t1, t0, 5)
    p.shift(0, t2, t0, 2)
    p.reg(0x21, t0, t0, t1)
    p.reg(0x21, t0, t0, t2)
    p.imm(0x09, a0, sp, output_at)
    p.reg(0x21, a0, a0, t0)
    cache_pointer(a1, s3, "cd")
    p.call("copy_record")
    p.imm(0x09, s0, s0, 2)
    p.imm(0x09, s3, s3, 1)
    p.branch(0, 0, "cd_loop")
    p.label("cd_done")
    p.constant(t0, base)
    p.imm(0x09, v0, 0, 1)
    p.imm(0x2B, v0, t0, 4)
    p.branch(0, 0, "cd_return")
    p.label("cd_failed")
    p.constant(t0, base)
    p.imm(0x2B, 0, t0, 0)
    p.imm(0x2B, 0, t0, 4)
    p.reg(0x21, v0, 0)
    p.label("cd_return")
    finish(frame, tuple(range(s0, s7 + 1)))

    p.label("copy_record")
    p.imm(0x09, t0, 0, RECORD_BYTES)
    p.label("copy_record_loop")
    load(0x24, t1, a0, 0)
    p.imm(0x28, t1, a1, 0)
    p.imm(0x09, a0, a0, 1)
    p.imm(0x09, a1, a1, 1)
    p.imm(0x09, t0, t0, -1)
    p.branch(t0, 0, "copy_record_loop", equal=False)
    p.reg(0x08, 0, ra)
    p.emit(0)
    scalar_ordinals = tuple(sorted(set(scalar_ordinals) - set(STATIC_MENU_ORDINALS)))
    # Nine 10-byte party names and seven 6-byte stable/race names need at most 41 slots.
    if 41 + len(STATIC_MENU_ORDINALS) + len(scalar_ordinals) > CACHE_SLOTS:
        raise ValueError("scalar glyph preload exceeds the cache alongside saved names")
    scalar_data = b"".join(encode_rare(i) for i in scalar_ordinals)
    static_name = b"".join(encode_rare(i) for i in STATIC_MENU_ORDINALS) + b"\xff"
    static_name = static_name.ljust((len(static_name) + 3) & ~3, b"\0")
    static_at = base + len(p.words) * 4 + 8 * 16
    ranges = [(first, ((PARTY_NAME_BYTES if stride == 0x84 else NAME_BYTES) << 16) | count,
               stride, 0xFFFFFFFF) for first, count, stride in NAME_RANGES]
    ranges += [(static_at + len(static_name), (len(scalar_data) << 16) | 1, len(scalar_data), bool(scalar_data)),
               (static_at, (len(static_name) << 16) | 1, len(static_name), 1),
               (0, (PARTY_NAME_BYTES << 16) | SAVE_HEADER_COUNT, SAVE_HEADER_STRIDE, 0),
               (0, (32 << 16) | SAVE_HEADER_COUNT, SAVE_HEADER_STRIDE, 0), (0, 0, 0, 0)]
    p.data("name_ranges", b"".join(pack("<4I", *row) for row in ranges))
    p.labels["static_ranges"] = p.labels["name_ranges"] + 4 * 4
    p.labels["preview_range"] = p.labels["name_ranges"] + 5 * 4
    p.data("static_menu_name", static_name)
    p.data("scalar_glyphs", scalar_data.ljust((len(scalar_data) + 3) & ~3, b"\0"))
    result = p.binary(base)
    metadata = {name: base + offset for name, offset in (
        ("header", HEADER_OFFSET), ("ordinals", ORDINALS_OFFSET), ("records", RECORDS_OFFSET),
        ("tile72", TILE_OFFSET), ("draw", DRAW_OFFSET))}
    metadata.update((name, base + p.labels[name] * 4) for name in
                    ("lookup", "collect", "rebuild_blob", "preload_cd"))
    metadata.update({"address": base, "bytes": len(result), "draw_bytes": draw_bytes, "small_mode": small is not None,
                     "record_bytes": CACHE_STRIDE, "record_width_offset": 36,
                     "cache_slots": CACHE_SLOTS, "resident_cache_slots": RESIDENT_CACHE_SLOTS,
                     "overflow_cache_ram": OVERFLOW_CACHE_RAM, "overflow_cache_bytes": OVERFLOW_CACHE_BYTES,
                     "tile_x": TILE_X, "tile_y": TILE_Y,
                     "preview_range": base + p.labels["name_ranges"] * 4 + 5 * 16,
                     "preview_place_range": base + p.labels["name_ranges"] * 4 + 6 * 16,
                     "static_menu_ordinals": list(STATIC_MENU_ORDINALS), "scalar_ordinals": list(scalar_ordinals),
                     "preload_stack_bytes": frame, "tile_sha256": sha256(stock_tile).hexdigest()})
    if small is not None:
        from font import small_runtime, small_render, name_render
        metadata["small_ready"] = base + 24
        extension, entries = small_runtime.runtime_code(base + len(result), base + 24, small["bank_lba"])
        result += extension
        metadata.update(entries)
        _, large_entries = name_render.build(metadata)
        extension, entries = small_render.build(base + len(result), metadata, large_entries["packet_room"],
                                                 small["stock_j"], small["fallback"], small["sidecar"])
        result += extension
        metadata.update(entries)
        # The rainbow LIMIT caption is an original fixed four-cell native8
        # consumer. Give that consumer its own byte-compatible view, retaining
        # its color loop and coordinates while ordinary consumers use big codes.
        limit_label = small.get("limit_label", bytes.fromhex("88 7E 66 3F FF"))
        if len(limit_label) != 5 or limit_label[-1] != 255 or 255 in limit_label[:-1]:
            raise ValueError("rainbow LIMIT caption requires four native8 cells")
        getter = Program()
        getter.address(2, "label")
        getter.reg(8, 0, 31)
        getter.emit(0)
        getter.data("label", limit_label.ljust(8, b"\0"))
        metadata["native_limit_getter"] = base + len(result)
        metadata["native_limit_label"] = base + len(result) + 16
        result += getter.binary(metadata["native_limit_getter"])
        from text import battle_title

        extension, entries = battle_title.runtime_code(base + len(result), large_entries)
        result += extension
        metadata.update(entries)
        from text.menu_catalog import mixed_draw_program, custom_button_draw_program
        for key, generator in (("equipment_mixed", mixed_draw_program),
                               ("custom_button_draw", custom_button_draw_program)):
            metadata[key] = base + len(result)
            result += generator(metadata[key], metadata["small_draw"])
    from font.name_mode import runtime_code

    extension, mode_entries = runtime_code(metadata, base + len(result))
    result += extension
    metadata.update(mode_entries)
    from font.name_save import runtime_code as save_runtime_code

    extension, save_entries = save_runtime_code(metadata, base + len(result))
    result += extension
    metadata.update(save_entries)
    metadata["bytes"] = len(result)
    return result, metadata


def runtime_metadata(base):
    return runtime_bytes(base, 0)[1]


def plan_resident_kernel(members, bank_lba, stock_tile, draw_code, small, scalar_ordinals):
    first = sum(map(len, members[9:KERNEL_MEMBER]))
    prefix = members[KERNEL_MEMBER]
    aligned = (len(prefix) + 3) & ~3
    base = KERNEL_RAM + first + aligned
    payload, metadata = runtime_bytes(base, bank_lba, stock_tile, draw_code, small=small, scalar_ordinals=scalar_ordinals)
    usage = sum(map(len, members[9:])) + aligned - len(prefix) + len(payload)
    if usage > KERNEL_CAPACITY:
        raise ValueError(f"name runtime needs {usage} of {KERNEL_CAPACITY} resident KERNEL bytes")
    return prefix.ljust(aligned, b"\0") + payload, metadata, usage


def kernel_payload(data, charset, bank_lba, stock_tile=bytes(72), draw_code=b"", file_limit=None, small=None, scalar_ordinals=()):
    from font.field_runtime import pack_overlay
    from text import kernel

    capacity = len(data) if file_limit is None else file_limit
    if not isinstance(capacity, int) or capacity < len(data):
        raise ValueError("the KERNEL capacity cannot shrink below its existing file size")
    chunks = kernel.archive(data)
    old = {name: [(e.raw, e.terminated) for e in kernel.strings(chunks[index].data, count, name == "command")]
           for name, (index, count) in kernel.TABLES.items()}
    raw = [chunk.data for chunk in chunks]
    resident, metadata, usage = plan_resident_kernel(raw, bank_lba, stock_tile, draw_code, small, scalar_ordinals)

    def member(kind, raw):
        encoded = min(gzip.compress(raw, compresslevel=9, mtime=0), pack_overlay(raw), key=len)
        return pack("<3H", len(encoded), len(raw), kind) + encoded

    encoded = [chunk.encoded for chunk in chunks]
    raw[KERNEL_MEMBER] = resident
    encoded[KERNEL_MEMBER] = member(chunks[KERNEL_MEMBER].kind, raw[KERNEL_MEMBER])
    recompressed, compacted = [], []
    if sum(map(len, encoded)) > capacity:
        for i, chunk in enumerate(chunks):
            smaller = member(chunk.kind, raw[i])
            if len(smaller) < len(encoded[i]):
                encoded[i] = smaller
                recompressed.append(i)
    if sum(map(len, encoded)) > capacity:
        candidates = []
        for name, (i, count) in kernel.TABLES.items():
            if i == KERNEL_MEMBER:
                continue
            entries = kernel.strings(raw[i], count, name == "command")
            if not all(entry.terminated for entry in entries):
                continue
            compact = bytes(kernel.compact_strings(len(raw[i]), entries, {}, name == "command"))
            smaller = member(chunks[i].kind, compact)
            saved = len(encoded[i]) - len(smaller)
            if saved > 0:
                candidates.append((saved, i, compact, smaller))
        for _, i, compact, smaller in sorted(candidates, reverse=True):
            raw[i], encoded[i] = compact, smaller
            compacted.append(i)
            if sum(map(len, encoded)) <= capacity:
                break
    used = sum(map(len, encoded))
    metadata.update({"kernel_member": KERNEL_MEMBER, "kernel_text_bytes": usage,
                     "kernel_text_capacity": KERNEL_CAPACITY, "kernel_encoded_bytes": used,
                     "kernel_source_bytes": len(data), "kernel_capacity_bytes": capacity,
                     "kernel_file_bytes": max(len(data), used), "recompressed_members": recompressed,
                     "compacted_members": compacted,
                     "rare_repertoire_sha256": sha256("".join(charset.rare).encode("utf-8")).hexdigest()})
    if used > capacity:
        raise ValueError(f"resident name code exceeds the KERNEL file allocation by {used - capacity} bytes")
    revised = b"".join(encoded).ljust(max(len(data), used), b"\0")
    checked = kernel.archive(revised)
    for name, (i, count) in kernel.TABLES.items():
        current = [(e.raw, e.terminated) for e in kernel.strings(checked[i].data, count, name == "command")]
        if current != old[name]:
            raise ValueError(f"resident name code changed the {name} text")
    return revised, metadata
