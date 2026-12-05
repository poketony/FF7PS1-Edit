"""Real-MIPS 8px resource rendering, GPU packets and pool bounds; no gameplay."""
from struct import pack, unpack_from

from font import name_render, name_runtime, small_latin, small_render, small_resource
from font.small_font_codebook import NativeSmall, sprite_tiles
from font.small_resource_test import COMMANDS, source, arbitrary_overrides

BASE = 0x80000000
GP, SP, STOP = 0x80062B94, 0x801FE000, 0x801F0000
SOURCE, OT = 0x800A2000, 0x80095000


def verify(project, arbitrary=False):
    from unicorn import UC_HOOK_CODE
    from unicorn import mips_const as reg

    resource, charset, executable, window = source(project)
    if arbitrary:
        j = bytearray(small_latin.tile(small_latin.atlas(window)[0], small_latin.J_TILE))
        j[0] = 15
        resource, charset, executable, window = source(project, arbitrary_overrides(resource),
                                                       {0x2D: bytes(j), 0x44: bytes(64)})
    atlas, _ = small_latin.atlas(window)
    j = small_latin.tile(atlas, small_latin.J_TILE)
    stock_j = bytes(j[i] | j[i + 1] << 4 for i in range(0, 64, 2))
    fallback = resource.fallback(COMMANDS)
    metadata = name_runtime.runtime_metadata(0x80063704)
    metadata.update(draw=0x800A4000, header=0x800A3000, preview_range=0x800A3010, small_mode=True)
    shared, shared_entries = name_render.build(metadata)
    code, entries = small_render.build(0x800A6000, metadata, shared_entries["packet_room"],
                                      stock_j, fallback.entries, fallback.sidecar)
    native = NativeSmall(executable)
    cpu = native.cpu
    cpu.mem_write(metadata["draw"] - BASE, shared)
    cpu.mem_write(0xA6000, code)
    cpu.mem_write(small_render.BANK - BASE, resource.raw_data)
    saved = tuple(getattr(reg, "UC_MIPS_REG_" + name) for name in
                  ("S0", "S1", "S2", "S3", "S4", "S5", "S6", "S7", "FP"))
    canaries = {register: 0x13570000 + index for index, register in enumerate(saved)}

    def no_cd(*args):
        raise AssertionError("8px draw attempted disc I/O")
    cpu.hook_add(UC_HOOK_CODE, no_cd, begin=0x80033EB0, end=0x80033EB0)

    def draw(raw, *, pointer=name_render.BUFFER_START, mode=1, ready=True, limit=255,
             x=100, y=120, color=7, guard=None):
        cpu.mem_write(SOURCE - BASE, raw + bytes([255]) * 32)
        cpu.mem_write(pointer - BASE, bytes([0xCC]) * 256)
        if guard is not None:
            cpu.mem_write(guard - BASE, bytes([0xA7]) * 16)
        cpu.mem_write(0x80062DA4 - BASE, pack("<I", pointer))
        cpu.mem_write(GP + 0x2C0 - BASE, pack("<I", OT))
        cpu.mem_write(OT - BASE, pack("<I", 0xFFFFFF))
        cpu.mem_write(GP + 0xB8 - BASE, bytes((limit,)))
        cpu.mem_write(metadata["header"] + 24 - BASE, pack("<I", int(ready)))
        cpu.mem_write(name_render.GAME_STATE - BASE, pack("<h", mode))
        for register, value in canaries.items():
            cpu.reg_write(register, value)
        for name, value in (("A0", x), ("A1", y), ("A2", SOURCE), ("A3", color),
                            ("GP", GP), ("SP", SP), ("RA", STOP)):
            cpu.reg_write(getattr(reg, "UC_MIPS_REG_" + name), value & 0xFFFFFFFF)
        cpu.emu_start(entries["small_draw"], STOP, count=2_000_000)
        assert cpu.reg_read(reg.UC_MIPS_REG_PC) == STOP
        assert cpu.reg_read(reg.UC_MIPS_REG_SP) == SP and cpu.reg_read(reg.UC_MIPS_REG_GP) == GP
        assert all(cpu.reg_read(register) == value for register, value in canaries.items())
        end = unpack_from("<I", cpu.mem_read(0x80062DA4 - BASE, 4))[0]
        assert pointer <= end <= pointer + 0x6000
        if guard is not None:
            assert bytes(cpu.mem_read(guard - BASE, 16)) == bytes([0xA7]) * 16
        packets = bytes(cpu.mem_read(pointer - BASE, end - pointer))
        # Walk the actual OT chain so one packet really owns upload/draw/restore.
        chain, cursor = [], unpack_from("<I", cpu.mem_read(OT - BASE, 4))[0] & 0xFFFFFF
        while cursor != 0xFFFFFF:
            assert cursor not in chain
            chain.append(cursor)
            cursor = unpack_from("<I", cpu.mem_read(cursor, 4))[0] & 0xFFFFFF
        assert len(chain) <= limit
        return packets, cpu.reg_read(reg.UC_MIPS_REG_V0), chain

    def pixels(packet, glyph_id, *, x=100, y=120, color=7):
        record = resource.record(glyph_id)
        target = small_resource.unpack2(resource.raw16[glyph_id * 16:(glyph_id + 1) * 16])
        if record[0] == small_resource.FLAG_NATIVE:
            assert len(packet) == 16
            tile = sprite_tiles(packet, y)[0]
            actual = small_latin.tile(atlas, int(tile["physical_tile"], 16))
            assert tile["relative_y"] == 0
            assert unpack_from("<hh", packet, 8) == (x, y)
        else:
            assert len(packet) == 112 and packet[3] == 27
            assert unpack_from("<3I", packet, 4) == (0xA0000000, small_render.DEST, 0x00080002)
            actual = bytes(value >> shift & 15 for value in packet[16:48] for shift in (0, 4))
            assert unpack_from("<2I", packet, 48) == (0x01000000, 0x75000000)
            assert unpack_from("<hh", packet, 56) == (x, y)
            assert packet[60:62] == bytes((232, 144))
            assert unpack_from("<H", packet, 62)[0] == ((480 + color) << 6 | 16)
            assert unpack_from("<3I", packet, 64) == (0xA0000000, small_render.DEST, 0x00080002)
            assert packet[76:108] == stock_j
            assert unpack_from("<I", packet, 108)[0] == 0x01000000
        assert actual == target, (glyph_id, resource.labels[glyph_id])

    native_count, bitmap_count, unsupported_count = 0, 0, 0
    for glyph_id in range(small_resource.RECORD_COUNT):
        raw = (small_resource.native_codes()[glyph_id] if glyph_id < 1302 else
               name_runtime.encode_rare(glyph_id - 1302))
        packet, advance, chain = draw(raw)
        if resource.records[glyph_id * 17] == small_resource.FLAG_UNSUPPORTED:
            assert packet == b"" and advance == 100 and not chain
            unsupported_count += 1
        else:
            pixels(packet, glyph_id)
            assert advance == 108 and len(chain) == 1
            if len(packet) == 16:
                native_count += 1
            else:
                bitmap_count += 1
    def encode(text):
        result = []
        native_codes = small_resource.native_codes()
        for character in text:
            glyph_id = resource.label_index(character)
            result.append(native_codes[glyph_id] if glyph_id < 1302 else name_runtime.encode_rare(glyph_id - 1302))
        return b"".join(result)

    for text in COMMANDS:
        raw = encode(text)
        packets, advance, chain = draw(raw, ready=False)
        position = 0
        for index, character in enumerate(text):
            glyph_id = resource.label_index(character)
            size = 16 if resource.record(glyph_id)[0] == small_resource.FLAG_NATIVE else 112
            pixels(packets[position:position + size], glyph_id, x=100 + 8 * index)
            position += size
        assert position == len(packets) and advance == 100 + 8 * len(text)
        assert len(chain) == len(text)

    # Uncached non-menu characters and malformed multibyte codes fail closed.
    absent = next(c for c in charset.rare if resource.label_index(c) not in fallback.ids)
    assert draw(charset.codes[absent], ready=False)[:2] == (b"", 100)
    for raw in (b"\xE7", b"\xF8\xFF", b"\xF8\x10\xFF", b"\xF8\x0F\x00",
                b"\xF8\x10\xE7", b"\xF8\x15\xE6", b"\xFA\xD2", b"\xFE\xD2"):
        assert draw(raw)[:2] == (b"", 100), raw.hex()
    glyph_id = resource.label_index(absent)
    bitmap_raw = charset.codes[absent]
    for limit in (0, 1, 2):
        packets, advance, chain = draw(bitmap_raw * 3, limit=limit)
        assert len(packets) == 112 * limit and advance == 100 + 8 * limit and len(chain) == limit
    boundary_cases = 0
    pools = ((name_render.BUFFER_START, name_render.BUFFER_MIDDLE, 1),
             (name_render.BUFFER_MIDDLE, name_render.BUFFER_END, 1),
             (name_render.SAVE_BUFFER_START, name_render.SAVE_BUFFER_MIDDLE, 1),
             (name_render.SAVE_BUFFER_MIDDLE, name_render.SAVE_BUFFER_END, 1),
             (name_render.BUFFER_START, name_render.CHOCOBO_BUFFER_MIDDLE, name_render.CHOCOBO_MODE),
             (name_render.CHOCOBO_BUFFER_MIDDLE, name_render.CHOCOBO_BUFFER_END, name_render.CHOCOBO_MODE))
    native_raw = encode("A")
    for start, end, mode in pools:
        for raw, size in ((bitmap_raw, 112), (native_raw, 32)):
            rooms = (size + 4, size, size - 4)
            if end not in (name_render.BUFFER_MIDDLE, name_render.SAVE_BUFFER_MIDDLE,
                           name_render.CHOCOBO_BUFFER_MIDDLE):
                rooms += (0,)
            for room in rooms:
                pointer = end - room
                packets, advance, chain = draw(raw, pointer=pointer, mode=mode, guard=end)
                if room >= size:
                    assert len(packets) == (112 if size == 112 else 16) and advance == 108 and len(chain) == 1
                else:
                    assert packets == b"" and advance == 100 and not chain
                boundary_cases += 1
    return {"arbitrary_shadow_variant": arbitrary, "full_resource_ids": small_resource.RECORD_COUNT, "native_single_pixels": native_count,
            "bitmap_pixels_and_j_restore": bitmap_count, "unsupported_fail_closed": unsupported_count,
            "ks2350_and_saved_name_rare1180": True, "commands_fallback": len(COMMANDS),
            "fallback_unique_glyphs": len(fallback.ids), "real_gp_and_sdk": True,
            "packet_room_actual_native_pools": boundary_cases, "no_disc_io": True,
            "callee_saved_and_advance8": True, "renderer_bytes": len(code),
            "rom_or_translation_writes": 0}
