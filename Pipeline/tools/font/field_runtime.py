import gzip
import os
from hashlib import sha256
from pathlib import Path
from shutil import which
from struct import pack, pack_into, unpack_from
from subprocess import run

from common.psx import Program, emit_merge_tile, jal
from common.disc import DATA_SECTOR, data_allocation, field_relocation_span
from font import brackets
from font.cache_probe import read_tiles
from font.disc_bank import GLYPH_BYTES
from font.field_names import patch_name_copy
from font.stage import glyph_advance, window_sections


FIELD_OVERLAY = "FIELD.BIN"
OVERLAY_RAM = 0x800A0000
OVERLAY_SHA256 = "3fdf278c572097a8f122be583d16561fd27d3eeaa30073fe25667064dfb3f1a3"
FIELD_FILES = 0x30258
FIELD_COUNT = 787
MAP_HEADER_RAM = 0x80114FE4
MAP_TEXTURE_RAM = 0x80128000
MIM_UPLOAD_TAIL = 0x800A220C
MIM_UPLOAD_SYNC = 0x800A22B4
MIM_UPLOAD_SHA256 = "70590fdf6b3b6584d1e57a3995b8a715f28b390344801fc69a62aeae88652147"
MAP_ID_RAM = 0x800996B0
FIELD_LOOP_CALL = 0x800A1330
FIELD_LOOP = 0x800A1668
LOAD_IMAGE = 0x80043E38
DRAW_SYNC = 0x80043C10
SLOTS = tuple(range(0xD1, 0xB3, -1))
MAGIC = b"KFG3"
WIDTH_MAGIC = b"KFG4"
FONT_WIDTH_POINTER = 0x80070628
FE_WIDTH_START = 1092
NATIVE_INK = bytes(value | ((value & 0xAA) >> 1) for value in range(256))


def glyph_records(field, font, sample, *, event_end=None):
    chars, data, widths = font
    variable_widths = 13 in widths
    unique = list(dict.fromkeys(sample))
    available = [slot for slot in SLOTS if bytes((0xFE, slot)) not in field]
    if len(unique) > len(available) and event_end is not None:
        # Dialogue and tutorial text live in the event section. Walkmesh,
        # tilemap and other asset data may contain the same byte pairs.
        event = field[:event_end]
        available.extend(slot for slot in SLOTS
                         if slot not in available and bytes((0xFE, slot)) not in event)
    if len(unique) > len(available):
        raise ValueError(f"map requires {len(unique)} extra glyphs but only {len(available)} native slots are free")
    indices = {char: index for index, char in enumerate(chars)}
    codes = {}
    payload = bytearray((WIDTH_MAGIC if variable_widths else MAGIC) + pack("<I", len(unique)))
    for char, slot in zip(unique, available):
        if char not in indices:
            raise ValueError(f"there is no prepared glyph for U+{ord(char):04X}")
        index = indices[char]
        start = index * GLYPH_BYTES
        advance = widths[index] if variable_widths else 0
        payload.extend(pack("<BB2x", SLOTS.index(slot), advance))
        tile = brackets.field_opening_tile(font) if char == brackets.LEFT else data[start:start + GLYPH_BYTES]
        payload.extend(tile.translate(NATIVE_INK))
        codes[char] = bytes((0xFE, slot))
    return codes, payload


def glyph_characters(*fonts):
    candidates = {}
    for characters, pixels, widths in fonts:
        for i, character in enumerate(characters):
            tile = pixels[i * GLYPH_BYTES:(i + 1) * GLYPH_BYTES].translate(NATIVE_INK)
            forms = (tile,)
            if character == brackets.LEFT:
                forms += (brackets.field_opening_tile((characters, pixels, widths)).translate(NATIVE_INK),)
            for width in (0, widths[i]):
                for shape in forms:
                    candidates.setdefault((width, shape), set()).add(character)
    return {key: next(iter(values)) for key, values in candidates.items() if len(values) == 1}


def _field_records(raw):
    stride = 4 + GLYPH_BYTES
    for count in range(1, len(SLOTS) + 1):
        start = len(raw) - 8 - count * stride
        if start < 0 or start % 4 or raw[start:start + 4] not in (MAGIC, WIDTH_MAGIC):
            continue
        if unpack_from("<I", raw, start + 4)[0] != count:
            continue
        result = {}
        for at in range(start + 8, len(raw), stride):
            index, advance, padding = unpack_from("<BBH", raw, at)
            if index >= len(SLOTS) or padding:
                raise ValueError("invalid field glyph record")
            code = bytes((0xFE, SLOTS[index]))
            if code in result:
                raise ValueError("duplicate field glyph slot")
            result[code] = advance, bytes(raw[at + 4:at + stride])
        return raw[start:start + 4], result
    return None, {}


def field_font(raw, glyphs, native):
    """Read the map trailer once for both character lookup and text measurement."""
    magic, records = _field_records(raw)
    added = {code: glyphs.get(record) for code, record in records.items()}
    if native is None or not records:
        return added, native
    widths = dict(native)
    for code, (packed, _) in records.items():
        widths[code] = glyph_advance(packed) if magic == WIDTH_MAGIC else 12
    return added, widths


def read_field_glyphs(raw, glyphs):
    return field_font(raw, glyphs, None)[0]


def width_address(program, register):
    program.constant(register, FONT_WIDTH_POINTER)
    program.imm(0x23, register, register, 0)
    program.emit(0)
    program.imm(0x09, register, register, FE_WIDTH_START + SLOTS[0])


def lifecycle(address, maps, tiles, variable_widths=False):
    program = Program()
    registry = [0] * (max(maps) + 1)
    for index, trailer in maps.items():
        registry[index] = (trailer - MAP_HEADER_RAM) // 4
    sp, ra, v0 = 29, 31, 2
    a0, a1, a2 = 4, 5, 6
    ptr, target, check, temp, rect = range(8, 13)
    records, count, active, table, result = range(16, 21)
    width_cursor = 21
    frame, tile_buffer = 120 if variable_widths else 112, 16
    saved = (records, count, active, table, result, ra)
    if variable_widths:
        saved += (width_cursor,)
    program.imm(0x09, sp, sp, -frame)
    for index, register in enumerate(saved):
        program.imm(0x2B, register, sp, 88 + index * 4)
    program.constant(target, MAP_ID_RAM)
    program.imm(0x25, target, target, 0)
    program.address(ptr, "registry")
    program.imm(0x0B, check, target, len(registry))
    program.branch(check, 0, "run_field")
    program.shift(0, target, target, 1)
    program.reg(0x21, ptr, ptr, target)
    program.imm(0x25, records, ptr, 0)
    program.emit(0)
    program.branch(records, 0, "run_field")
    program.shift(0, records, records, 2)
    program.constant(ptr, MAP_HEADER_RAM)
    program.reg(0x21, records, records, ptr)
    program.imm(0x23, check, records, 0)
    program.constant(temp, unpack_from("<I", WIDTH_MAGIC if variable_widths else MAGIC)[0])
    program.branch(check, temp, "run_field", equal=False)
    program.imm(0x23, count, records, 4)
    program.imm(0x09, records, records, 8)
    program.imm(0x0B, check, count, len(SLOTS) + 1)
    program.branch(check, 0, "run_field")
    if variable_widths:
        program.emit(0)
    program.branch(count, 0, "run_field")
    program.reg(0x21, active, 0)
    program.address(table, "native_tiles")

    program.label("upload_next")
    program.imm(0x24 if variable_widths else 0x23, ptr, records, 0)
    program.imm(0x09, a0, records, 4)
    program.imm(0x0B, check, ptr, len(SLOTS))
    program.branch(check, 0, "run_and_restore")
    program.imm(0x09, check, 0, 1)
    program.reg(0x04, check, ptr, check)  # sllv: one bit per uploaded native slot.
    program.reg(0x25, active, active, check)
    if variable_widths:
        width_address(program, temp)
        program.reg(0x23, temp, temp, ptr)
        program.imm(0x24, check, records, 1)
        program.emit(0)
        program.imm(0x28, check, temp, 0)
    program.shift(0, rect, ptr, 6)
    program.shift(0, temp, ptr, 4)
    program.reg(0x21, rect, rect, temp)
    program.reg(0x21, rect, rect, table)
    program.imm(0x09, a1, rect, 8)
    program.imm(0x09, a2, sp, tile_buffer)
    # The leaf merge routine uses t0–t4, so keep the rectangle in the outgoing argument area.
    program.imm(0x2B, rect, sp, 0)
    program.call("merge_tile")
    program.imm(0x23, a0, sp, 0)
    program.imm(0x09, a1, sp, tile_buffer)
    program.emit(jal(LOAD_IMAGE), 0)
    program.emit(jal(DRAW_SYNC))
    program.reg(0x21, a0, 0)
    program.imm(0x09, records, records, GLYPH_BYTES + 4)
    program.imm(0x09, count, count, -1)
    program.branch(count, 0, "upload_next", equal=False)

    program.label("run_and_restore")
    program.emit(jal(FIELD_LOOP), 0)
    program.reg(0x21, result, v0)
    if variable_widths:
        width_address(program, width_cursor)
    program.label("restore_next")
    program.branch(active, 0, "restore_done")
    program.imm(0x0C, check, active, 1)
    program.branch(check, 0, "advance_restore")
    program.reg(0x21, a0, table)
    if variable_widths:
        program.imm(0x09, check, 0, 12)
        program.imm(0x28, check, width_cursor, 0)
    program.emit(jal(LOAD_IMAGE))
    program.imm(0x09, a1, table, 8)
    program.emit(jal(DRAW_SYNC))
    program.reg(0x21, a0, 0)
    program.label("advance_restore")
    program.shift(2, active, active, 1)
    program.imm(0x09, table, table, 80)
    if variable_widths:
        program.imm(0x09, width_cursor, width_cursor, -1)
    program.branch(0, 0, "restore_next")
    program.label("restore_done")
    program.reg(0x21, v0, result)
    program.branch(0, 0, "return")
    program.label("run_field")
    program.emit(jal(FIELD_LOOP), 0)
    program.label("return")
    for index, register in enumerate(saved):
        program.imm(0x23, register, sp, 88 + index * 4)
    program.imm(0x09, sp, sp, frame)
    program.reg(0x08, 0, ra)
    program.emit(0)
    emit_merge_tile(program)
    program.data("registry", pack(f"<{len(registry)}H", *registry).ljust((len(registry) * 2 + 3) & ~3, b"\0"))
    program.data("native_tiles", b"".join(pack("<4h", x, y, 3, 12) + tile
                                          for x, y, tile in tiles.values()))
    return program.binary(address)


def pack_overlay(raw, *, capacity=None):
    programs = Path(os.environ.get("ProgramFiles", r"C:\Program Files"))
    seven_zip = which("7z") or str(programs / "7-Zip" / "7z.exe")
    if not Path(seven_zip).is_file():
        raise ValueError("7-Zip is required to pack the field overlay into its original allocation")
    def compress(options):
        result = run([seven_zip, "a", "-tgzip", "-mx=9", *options, "-si", "-so",
                      "-bso0", "-bsp0", "-bse2", "ff7-field.gz"], input=raw, capture_output=True)
        stream = result.stdout
        if result.returncode or stream[:4] != b"\x1F\x8B\x08\x00":
            raise ValueError("7-Zip could not build the field overlay gzip stream")
        return stream[:4] + bytes(4) + stream[8:]

    stream = compress(())
    if capacity is not None and len(stream) > capacity:
        stream = min(stream, compress(("-mfb=258", "-mpass=15")), key=len)
    if gzip.decompress(stream) != raw:
        raise ValueError("compressed field overlay failed verification")
    return stream


def guard_mim_upload():
    """Keep the optional texture block within the GPU's representable size."""
    p = Program()
    v0, v1, a0, a1, a2, a3, t0, t1, t2, t3 = range(2, 12)
    at, sp = 1, 29

    def read_dimensions(start):
        p.imm(0x0F, t3, 0, 0x800D)
        p.imm(0x25, v1, t3, start + 12)
        p.imm(0x25, t0, t3, start + 14)

    def upload(start):
        p.imm(0x23, a0, t3, start)
        p.imm(0x21, a3, t3, start + 8)
        p.imm(0x21, v0, t3, start + 10)
        p.imm(0x0D, a1, 0, 1)
        p.reg(0x21, a2, 0)
        p.imm(0x2B, v0, sp, 0x10)
        p.imm(0x2B, v1, sp, 0x14)
        p.emit(jal(0x800434F8))
        p.imm(0x2B, t0, sp, 0x18)
        p.imm(0x0F, at, 0, 0x800D)
        p.imm(0x29, v0, at, start + 16)

    read_dimensions(0x6F08)
    upload(0x6F08)  # second block is the original mandatory texture
    p.imm(0x23, v1, at, 0x6F3C)
    p.emit(0)
    p.branch(v1, 0, "sync")
    p.emit(jal(DRAW_SYNC), 0x00002021)

    read_dimensions(0x6F38)
    # Width is stored doubled for native LoadTImage(mode=1). Reject zero,
    # as the GPU interprets zero as full size, and values that would wrap.
    # Combine width 1..2048 (doubled) and height 1..512 as an unsigned check.
    p.imm(9, t1, v1, -1)
    p.imm(9, t2, t0, -1)
    p.shift(0, t2, t2, 2)
    p.reg(0x25, t1, t1, t2)
    p.imm(0x0B, t1, t1, 2048)
    p.branch(t1, 0, "sync")
    upload(0x6F38)

    room = (MIM_UPLOAD_SYNC - MIM_UPLOAD_TAIL) // 4
    if len(p.words) > room:
        raise ValueError("MIM upload guard exceeds the original function range")
    p.emit(*([0] * (room - len(p.words))))
    p.label("sync")  # actual native DrawSync, including the no-third path
    return p.binary(MIM_UPLOAD_TAIL)


def _install_runtime(source, raw, maps, window, variable_widths, fix_names):
    if sha256(source).hexdigest() != OVERLAY_SHA256:
        raise ValueError("the field overlay is not the verified Japanese International revision")
    size, bss = unpack_from("<2I", source)
    offset = FIELD_LOOP_CALL - OVERLAY_RAM
    if len(raw) != size or unpack_from("<II", raw, offset) != (jal(FIELD_LOOP), 0):
        raise ValueError("the field loop call changed")
    start = MIM_UPLOAD_TAIL - OVERLAY_RAM
    end = MIM_UPLOAD_SYNC - OVERLAY_RAM
    if sha256(raw[start:end]).hexdigest() != MIM_UPLOAD_SHA256:
        raise ValueError("the verified native MIM upload path changed")
    raw[start:end] = guard_mim_upload()
    registry = {}
    for (lba, file_size), (trailer, revised_size) in maps.items():
        entry = pack("<II", lba, file_size)
        indices = [i for i in range(1, FIELD_COUNT) if raw[FIELD_FILES + 24 * i:FIELD_FILES + 24 * i + 8] == entry]
        if len(indices) != 1:
            raise ValueError(f"could not identify the native field entry at LBA {lba}")
        if trailer is not None and (not MAP_HEADER_RAM <= trailer < MAP_TEXTURE_RAM or trailer & 3):
            raise ValueError(f"invalid field glyph trailer at LBA {lba}")
        if not file_size <= revised_size <= data_allocation(file_size):
            raise ValueError(f"the edited field exceeds its CD sectors at LBA {lba}")
        index = indices[0]
        pack_into("<I", raw, FIELD_FILES + 24 * index + 4, revised_size)
        if trailer is not None:
            registry[index] = trailer
    address = OVERLAY_RAM + size + bss
    payload = bytearray()
    if registry:
        widths = window_sections(window)[-1]
        if any(widths[FE_WIDTH_START + slot] != 12 for slot in SLOTS):
            raise ValueError("the native field glyph widths changed")
        tiles = read_tiles(window, SLOTS)
        if fix_names:
            from font.dialogue import SHOP_EOT_ALIAS, shop_eot_tile

            # FIELD can still borrow this FE slot. Restore the installed shop
            # glyph alongside the neighbouring FD data when the field returns.
            slot = SHOP_EOT_ALIAS[1]
            x, y, _ = tiles[slot]
            tiles[slot] = x, y, shop_eot_tile(window_sections(window)[2])
        payload.extend(lifecycle(address, registry, tiles, variable_widths))
        pack_into("<I", raw, offset, jal(address))
    if fix_names:
        payload.extend(patch_name_copy(raw, OVERLAY_RAM, address + len(payload)))
    if payload:
        if address & 3 or address + len(payload) > MAP_HEADER_RAM:
            raise ValueError("the field font overlay overlaps the map data")
        raw.extend(bytes(bss))
        raw.extend(payload)


def patch_overlay(source, maps=None, window=None, variable_widths=False, fix_names=False, *,
                  changes=(), relocations=(), backgrounds=()):
    raw = bytearray(gzip.decompress(source[8:]))
    if maps is not None:
        _install_runtime(source, raw, maps, window, variable_widths, fix_names)
    if len(raw) < FIELD_FILES + FIELD_COUNT * 24:
        raise ValueError("the field overlay has no complete DAT file table")
    changed = maps is not None
    updates = [(lba, before, lba, after) for lba, before, after in changes]
    updates.extend(relocations)
    for lba, before, target, after in updates:
        entries = [FIELD_FILES + row * 24 for row in range(1, FIELD_COUNT)
                   if unpack_from("<I", raw, FIELD_FILES + row * 24)[0] == lba]
        if len(entries) != 1:
            raise ValueError(f"could not identify the DAT loader entry at LBA {lba}")
        at = entries[0]
        previous = unpack_from("<I", raw, at + 4)[0]
        if target == lba:
            valid = before <= previous <= after <= data_allocation(before)
        else:
            # The text pass may already have updated this row within its original
            # sectors before the alignment pass makes relocation necessary.
            valid = (before <= previous <= data_allocation(before) < after
                     and field_relocation_span(target, data_allocation(after) // DATA_SECTOR))
        if not valid:
            raise ValueError(f"could not safely update the DAT loader entry at LBA {lba}")
        if (lba, previous) != (target, after):
            pack_into("<II", raw, at, target, after)
            changed = True
    for lba, before, after in backgrounds:
        offsets = (FIELD_FILES + row * 24 + 8 for row in range(1, FIELD_COUNT))
        entries = [at for at in offsets if unpack_from("<2I", raw, at) == (lba, before)]
        if len(entries) != 1 or not before < after <= data_allocation(before):
            raise ValueError(f"could not safely resize the MIM entry at LBA {lba}")
        pack_into("<I", raw, entries[0] + 4, after)
        changed = True
    if not changed:
        return source
    result = source[:8] + pack_overlay(raw, capacity=len(source) - 8)
    if len(result) > len(source):
        raise ValueError("the updated field overlay exceeds its original allocation")
    return result.ljust(len(source), b"\0")
