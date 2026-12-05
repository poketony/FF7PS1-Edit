import json
from hashlib import sha256
from struct import pack, pack_into, unpack, unpack_from

from build import stage as build_stage
from common.disc import (
    DATA_SECTOR, RAW_SECTOR, Disc, form1_sector, image_path, open_base, ppf_records, write_image,
)
from font.cache_probe import read_tile
from font.disc_bank import (
    GLYPH_BYTES, GLYPHS_PER_SECTOR, JP_LZS_ADDRESS, JP_LZS_BYTES, JP_LZS_SHA256, RECORD_BYTES, read_bank,
)
from font.psx_pages import read_glyph_source
from font.psx_test import Program, emit_merge_tile


# See ff7-decomp's LoadMenuOvl, title.c and SysMenuDraw8widthFont.
# The Japanese International addresses are verified in patch_title.
OVERLAY_BASE = 0x801D0000
OVERLAY_NAME = "SAVEMENU.MNU"
OVERLAY_LOAD_BYTES = 0x1C000
OVERLAY_SHA256 = "fa27f13d7e30aa7a28a45d76d0cbc01233b0a29834c08ea498a9c6ff04734e11"
HOOK_OFFSET = 0x444C
DRAW_8PX = 0x80027300
ADD_PRIM = 0x800465CC
POLY_PTR = 0x80062DA4
OT_GP_OFFSET = 0x2C0
FIRST_X, Y = 16, 24
CD_LOAD_FILE = 0x80033EB0
CD_LOAD_BYTES = 0x84
CD_LOAD_SHA256 = "6e25f4664e6ec08f5eaeb2fb40252a4ffd074c706589f4300ad9f17411d328d6"


def jal(address):
    return 0x0C000000 | ((address >> 2) & 0x03FFFFFF)


def commands(tile, glyph_count):
    x, y, original = tile
    tpage = (x // 64) | ((y // 256) << 4)
    uv = (x % 64 * 4) | ((y % 256) << 8)
    dest = x | (y << 16)
    clut = ((496 + 7) << 6) | (272 // 16)
    start = [0xE1000400 | tpage]
    for n in range(glyph_count):
        start.extend((0xA0000000, dest, 0x000C0003, *([0] * 18), 0x01000000,
                      0x65000000, (FIRST_X + n * 14) | (Y << 16), uv | (clut << 16), 0x000C000C))
    # The title's Buster Sword draw mode precedes this packet in the reverse OT.
    start.extend((0xA0000000, dest, 0x000C0003, *unpack("<18I", original), 0x01000000,
                  0xE100027F))
    return start


def emit_cd_glyph(program, sector):
    """Read one bank block and cache its chosen bitmap and width in the overlay."""
    lba, record, compressed = sector
    stack = 29
    a0, a1, a2, a3 = 4, 5, 6, 7
    glyph, value, expected, source, count = range(8, 13)
    # Reserve the ABI argument area as well as the CD and LZSS buffers.
    input_at = 32
    output_at = input_at + DATA_SECTOR
    frame = output_at + GLYPHS_PER_SECTOR * RECORD_BYTES
    program.address(glyph, "packed_glyphs")
    program.imm(0x24, value, glyph, GLYPH_BYTES)
    program.emit(0)  # R3000 load delay before inspecting the cached width.
    program.branch(value, 0, "glyph_ready", equal=False)
    program.imm(0x09, stack, stack, -frame)
    program.imm(0x2B, 0, stack, input_at)
    program.constant(a0, lba)
    program.imm(0x09, a1, 0, DATA_SECTOR)
    program.imm(0x09, a2, stack, input_at)
    program.emit(jal(CD_LOAD_FILE))
    program.reg(0x21, a3, 0)
    program.imm(0x23, value, stack, input_at)
    program.imm(0x09, expected, 0, compressed)
    program.branch(value, expected, "bad_sector", equal=False)
    program.imm(0x09, a0, stack, input_at)
    program.emit(jal(JP_LZS_ADDRESS))
    program.imm(0x09, a1, stack, output_at)
    program.address(glyph, "packed_glyphs")
    program.imm(0x09, source, stack, output_at + record * RECORD_BYTES)
    program.imm(0x09, count, 0, RECORD_BYTES)
    program.label("copy_glyph")
    program.imm(0x24, value, source, 0)
    program.imm(0x09, source, source, 1)
    program.imm(0x28, value, glyph, 0)
    program.imm(0x09, glyph, glyph, 1)
    program.imm(0x09, count, count, -1)
    program.branch(count, 0, "copy_glyph", equal=False)
    program.imm(0x09, stack, stack, frame)
    program.branch(0, 0, "glyph_ready")
    program.label("bad_sector")
    program.imm(0x09, stack, stack, frame)
    program.branch(0, 0, "draw_done")
    program.label("glyph_ready")


def hook_program(address, tile, packed_glyphs, sector=None):
    program = Program()
    stack, ra, gp = 29, 31, 28
    a0, a1, a2 = 4, 5, 6
    table, ptr, end, template, count, value, glyph_count, packet = range(8, 16)
    n = len(packed_glyphs) // 36
    words = commands(tile, n)
    program.imm(0x09, stack, stack, -24)
    program.imm(0x2B, ra, stack, 20)
    program.emit(jal(DRAW_8PX), 0)  # Keep the stock Continue label and its color.
    if sector is not None:
        emit_cd_glyph(program, sector)
    program.constant(table, POLY_PTR)
    program.imm(0x23, ptr, table, 0)
    program.address(template, "packet_template")
    program.reg(0x21, packet, ptr)
    program.reg(0x21, end, ptr)
    program.constant(count, len(words) + 1)
    program.label("queue_packet")
    program.imm(0x23, value, template, 0)
    program.imm(0x09, template, template, 4)
    program.imm(0x2B, value, end, 0)
    program.imm(0x09, end, end, 4)
    program.imm(0x09, count, count, -1)
    program.branch(count, 0, "queue_packet", equal=False)
    program.imm(0x2B, end, table, 0)
    program.address(a0, "packed_glyphs")
    program.imm(0x09, a2, packet, 20)  # Tag, TPage and three GP0 upload words.
    program.constant(glyph_count, n)
    program.label("compose_packet")
    program.address(a1, "stock_tile")
    program.call("merge_tile")
    program.imm(0x09, a2, a2, 32)  # Eight command words between glyph upload payloads.
    program.imm(0x09, glyph_count, glyph_count, -1)
    program.branch(glyph_count, 0, "compose_packet", equal=False)
    program.imm(0x23, a0, gp, OT_GP_OFFSET)
    program.reg(0x21, a1, packet)
    program.emit(jal(ADD_PRIM), 0)
    program.label("draw_done")
    program.imm(0x23, ra, stack, 20)
    program.imm(0x09, stack, stack, 24)
    program.reg(0x08, 0, ra)
    program.emit(0)
    emit_merge_tile(program)
    program.data("packed_glyphs", packed_glyphs if sector is None else packed_glyphs + bytes(4))
    program.label("packet_template")
    # Reuse the restoration payload as the source of the original lower plane.
    stock_at = 1 + 26 * n + 3
    program.emit(len(words) << 24, *words[:stock_at])
    program.label("stock_tile")
    program.emit(*words[stock_at:])
    return program.binary(address)


def select_glyphs(source, sample):
    if not 1 <= len(sample) <= 3:
        raise ValueError("the title test can display one to three extension glyphs")
    chars, bank, _ = read_glyph_source(source)
    lookup = {char: n for n, char in enumerate(chars)}
    missing = next((char for char in sample if char not in lookup), None)
    if missing is not None:
        raise ValueError(f"the prepared font has no glyph for {missing!r} (U+{ord(missing):04X})")
    return b"".join(bank[lookup[char] * 36:(lookup[char] + 1) * 36] for char in sample)


def patch_title(disc, glyphs, sector=None):
    lba, address_size = disc.directory(*disc.root["MENU"])[OVERLAY_NAME]
    base = disc.read(lba, OVERLAY_LOAD_BYTES)
    exe = disc.read(*disc.root["SLPS_010.57"])
    if (sha256(base).hexdigest() != OVERLAY_SHA256
            or exe.count(pack("<II", lba, OVERLAY_LOAD_BYTES)) != 2
            or base[HOOK_OFFSET:HOOK_OFFSET + 8] != pack("<II", jal(DRAW_8PX), 0)
            or any(base[address_size:])):
        raise ValueError("the title overlay or its reserved sector padding does not match")
    if sector is not None:
        load, = unpack_from("<I", exe, 0x18)
        for address, size, digest in (
            (CD_LOAD_FILE, CD_LOAD_BYTES, CD_LOAD_SHA256),
            (JP_LZS_ADDRESS, JP_LZS_BYTES, JP_LZS_SHA256),
        ):
            start = address - load + 0x800
            if sha256(exe[start:start + size]).hexdigest() != digest:
                raise ValueError(f"unexpected CD load or LZSS routine at {address:#010x}")
    tile = read_tile(disc.file("INIT", "WINDOW.BIN")[1])
    payload_address = OVERLAY_BASE + address_size
    payload = hook_program(payload_address, tile, glyphs, sector)
    if address_size & 3 or len(payload) > OVERLAY_LOAD_BYTES - address_size:
        raise ValueError("title glyph test does not fit the unused sector padding")
    revised = bytearray(base)
    pack_into("<I", revised, HOOK_OFFSET, jal(payload_address))
    revised[address_size:address_size + len(payload)] = payload
    return ppf_records(disc, lba, revised), payload_address, len(payload)


def build(project, source, sample, output, bank_path=None):
    if output.exists():
        raise ValueError(f"choose a new output folder: {output}")
    path = image_path(project / "OriginalROM", 1)
    tail, sector = b"", None
    if bank_path is None:
        glyphs = select_glyphs(source, sample)
    else:
        chars, packed, widths = read_glyph_source(source)
        if len(sample) != 1 or sample not in chars:
            raise ValueError("choose one character in the prepared font for the CD title test")
        blocks = read_bank(bank_path, packed, widths)
        first_lba, remainder = divmod(path.stat().st_size, RAW_SECTOR)
        if remainder:
            raise ValueError("the source does not end at a complete CD sector")
        group, record = divmod(chars.index(sample), GLYPHS_PER_SECTOR)
        compressed, = unpack_from("<I", blocks[group])
        sector = first_lba + group, record, compressed
        tail = b"".join(form1_sector(first_lba + index, block) for index, block in enumerate(blocks))
        glyphs = bytes(GLYPH_BYTES)
    with open_base(path, 1) as input_stream:
        disc = Disc(input_stream)
        records = build_stage.records_for_disc(disc, 1, False, [])
        title_records, addr, size = patch_title(disc, glyphs, sector)
        records.extend(title_records)
    output.mkdir(parents=True, exist_ok=False)
    name = f"{build_stage.STEM}-Disc1"
    write_image(path, output / f"{name}.bin", records, tail)
    (output / f"{name}.cue").write_text(
        f'FILE "{name}.bin" BINARY\n  TRACK 01 MODE2/2352\n    INDEX 01 00:00:00\n',
        encoding="utf-8", newline="\n",
    )
    build_stage.verify({1: (path, records)}, output, check_playlist=False, tails={1: tail})
    report = {
        "sample": sample, "title_call": f"{OVERLAY_BASE + HOOK_OFFSET:#x}",
        "payload_ram": f"{addr:#x}", "payload_bytes": size,
        "uses_native_ordering_table": True, "changes_dialogue": False,
    }
    if sector is not None:
        with (output / f"{name}.bin").open("rb") as stream:
            disc = Disc(stream)
            if disc.read(first_lba, len(blocks) * DATA_SECTOR) != b"".join(blocks):
                raise ValueError("could not read back the appended font bank")
        report["cd_font"] = {
            "start_lba": first_lba, "sectors": len(blocks), "sample_lba": sector[0], "sample_record": record,
            "load_address": f"{CD_LOAD_FILE:#010x}", "decompress_address": f"{JP_LZS_ADDRESS:#010x}",
        }
    (output / "title-glyph-test.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8",
    )
    return output / f"{name}.cue"
