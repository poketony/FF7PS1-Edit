"""CPU and GP0 checks for rare names; no emulator UI or game saves."""

import gzip
from pathlib import Path
from struct import pack, pack_into, unpack, unpack_from

from common.disc import Disc, PatchedDisc, image_path
from font import name_render as render, name_runtime
from font.cache_probe import compose_tile
from font.field_runtime import NATIVE_INK
from font.psx_pages import dialogue_source, read_glyph_source
from font.stage import window_sections
from text.field_edits import native_codes


BASE = 0x80000000
SOURCE = 0x800A2000
METRICS = 0x800A0000
STOP = 0x801F0000
GP = 0x80070000
STACK = 0x801FE000
OT = 0x80095000


def verify(project):
    from unicorn import Uc, UC_ARCH_MIPS, UC_MODE_MIPS32, UC_MODE_LITTLE_ENDIAN, UC_HOOK_CODE
    from unicorn.mips_const import (
        UC_MIPS_REG_A0, UC_MIPS_REG_A1, UC_MIPS_REG_A2, UC_MIPS_REG_A3,
        UC_MIPS_REG_RA, UC_MIPS_REG_PC, UC_MIPS_REG_SP, UC_MIPS_REG_GP, UC_MIPS_REG_V0, UC_MIPS_REG_V1,
        UC_MIPS_REG_S0, UC_MIPS_REG_S1, UC_MIPS_REG_S2, UC_MIPS_REG_S3,
        UC_MIPS_REG_S4, UC_MIPS_REG_S5, UC_MIPS_REG_S6, UC_MIPS_REG_S7, UC_MIPS_REG_FP,
    )
    saved = (UC_MIPS_REG_S0, UC_MIPS_REG_S1, UC_MIPS_REG_S2, UC_MIPS_REG_S3,
             UC_MIPS_REG_S4, UC_MIPS_REG_S5, UC_MIPS_REG_S6, UC_MIPS_REG_S7, UC_MIPS_REG_FP)
    canaries = {reg: 0x12345600 + n for n, reg in enumerate(saved)}
    def restore_dispatch(executable):
        # The published resident address changes when text blocks compact.
        # Recover only its three known dispatch jumps for this fixed CPU fixture;
        # patch_executable still checks the complete recovered native SHA anchors.
        result = bytearray(executable)
        load = unpack_from("<I", executable, 0x18)[0]
        for site, original, _ in render.HOOKS:
            at = site - load + 0x800
            if result[at:at + 8] != original:
                word, delay = unpack_from("<II", result, at)
                target = 0x80000000 | (word & 0x3FFFFFF) << 2
                assert word >> 26 == 2 and delay == 0 and 0x80063524 <= target < 0x80069310
                result[at:at + 8] = original
        return bytes(result)

    with image_path(project / "OriginalROM", 1).open("rb") as stream:
        source_window = Disc(stream).file("INIT", "WINDOW.BIN")[1]
        disc = PatchedDisc(stream, (project / "빌드 결과" / "FF7-Korean-Revision-Disc1.ppf").read_bytes())
        executable = restore_dispatch(disc.file(None, "SLPS_010.57")[1])
        window = disc.file("INIT", "WINDOW.BIN")[1]
        chocobo = gzip.decompress(disc.file("MINI", "CHOCOBO.BIN")[1][8:])
    with image_path(project / "OriginalROM-JP", 1).open("rb") as stream:
        japanese = Disc(stream).file("INIT", "WINDOW.BIN")[1]
    metrics = window_sections(window)[-1]
    texture = window_sections(window)[2]
    header = 8 + unpack_from("<I", texture, 8)[0]
    _, x, y, stride, height = unpack_from("<I4H", texture, header)
    assert (x, y, stride, height) == (832, 388, 64, 120)
    pixels = texture[header + 12:]
    tile = b"".join(pixels[row * stride * 2:row * stride * 2 + 6] for row in range(12))
    chars, glyphs, widths = read_glyph_source(dialogue_source(project / "Pipeline"))
    sample = ("험", "힝")
    codes, _ = native_codes(source_window, japanese, (chars, glyphs, widths))
    charset = name_runtime.build_charset(codes, dialogue_source(project / "Pipeline"), japanese)
    records = []
    for char in sample:
        index = chars.index(char)
        # Match the native CLUT ink used by the production bank, not the
        # editable source's normalized ink2. The width byte is not pixel data.
        record = glyphs[index * 36:(index + 1) * 36].translate(NATIVE_INK) + bytes((widths[index],))
        ordinal = charset.rare.index(char)
        assert charset.records[ordinal * 37:(ordinal + 1) * 37] == record
        assert {byte >> shift & 3 for byte in record[:36] for shift in (0, 2, 4, 6)} == {0, 1, 3}
        assert record[36] == widths[index]
        records.append(record)
    metadata = name_runtime.runtime_metadata(0x80063704)
    revised, code, report = render.patch_executable(executable, metadata)
    assert render.patch_executable(revised, metadata) == (revised, code, report)
    runtime, actual = name_runtime.runtime_bytes(metadata["address"], 0, tile, code)
    assert {k: v for k, v in actual.items() if k != "tile_sha256"} == {k: v for k, v in metadata.items() if k != "tile_sha256"}
    runtime = bytearray(runtime)
    pack_into("<II", runtime, 0, 2, 1)
    pack_into("<2H", runtime, 0x40, 0, 1179)
    runtime[name_runtime.RECORDS_OFFSET:name_runtime.RECORDS_OFFSET + 2 * name_runtime.CACHE_STRIDE] = b"".join(records)

    def cpu_for(exe):
        cpu = Uc(UC_ARCH_MIPS, UC_MODE_MIPS32 | UC_MODE_LITTLE_ENDIAN)
        cpu.mem_map(0, 0x200000)
        load, size = unpack_from("<II", exe, 0x18)
        cpu.mem_write(load - BASE, exe[0x800:0x800 + size])
        cpu.mem_write(metadata["address"] - BASE, bytes(runtime))
        cpu.mem_write(METRICS - BASE, metrics)
        cpu.mem_write(0x80070628 - BASE, pack("<I", METRICS))
        def forbidden(*args):
            raise AssertionError("renderer attempted a CD read")
        cpu.hook_add(UC_HOOK_CODE, forbidden, begin=0x80033EB0, end=0x80033EB0)
        return cpu

    # Published builds already contain our three dispatch jumps. Recover only
    # those instructions for the native comparator, retaining prior corrections.
    native = bytearray(executable)
    native_load = unpack_from("<I", native, 0x18)[0]
    for site, original, label in render.HOOKS:
        at = site - native_load + 0x800
        native[at:at + len(original)] = original
    old, new = cpu_for(bytes(native)), cpu_for(revised)

    def run(cpu, entry, raw, limit=64, xy=(40, 60), color=7, mono=False,
            batch=False, buffer=render.BUFFER_START, wrap=360, blink=0, rainbow=0, phase=0,
            ready=True, mode=1, preview=False, semi=False):
        cpu.mem_write(render.GAME_STATE - BASE, pack("<h", mode))
        cpu.mem_write(metadata["preview_range"] - BASE, pack("<I", name_runtime.SAVE_HEADER_NAMES if preview else 0))
        cpu.mem_write(GP - BASE, bytes(0x400))
        cpu.mem_write(GP + 0xB8 - BASE, bytes((limit, int(batch))))
        cpu.mem_write(GP + 0x70 - BASE, pack("<5h", color, blink, rainbow, phase, limit))
        cpu.mem_write(GP + 0x7C - BASE, pack("<I", int(semi)))
        cpu.mem_write(GP + 0x80 - BASE, pack("<I", int(mono)))
        cpu.mem_write(GP + 0x2C0 - BASE, pack("<I", OT))
        cpu.mem_write(0x80062E54 - BASE, pack("<I", OT))
        cpu.mem_write(0x80062DA4 - BASE, pack("<I", buffer))
        cpu.mem_write(render.BUFFER_START - BASE, bytes([0xCC]) * (24576 + 32))
        cpu.mem_write(render.SAVE_BUFFER_START - BASE, bytes([0xCC]) * (40960 + 32))
        cpu.mem_write(OT - BASE, pack("<I", 0xFFFFFF))
        cpu.mem_write(SOURCE - BASE, raw + b"\xFF" * 1024)
        cpu.mem_write(metadata["header"] + 4 - BASE, pack("<I", int(ready)))
        for reg, value in canaries.items():
            cpu.reg_write(reg, value)
        args = (SOURCE, 0, 0, 0) if entry == render.MEASURE else (
            (xy[0], xy[1], SOURCE, color) if entry == render.DRAW_STRING
            else (xy[0], xy[1], wrap, SOURCE))
        for reg, value in zip((UC_MIPS_REG_A0, UC_MIPS_REG_A1, UC_MIPS_REG_A2, UC_MIPS_REG_A3), args):
            cpu.reg_write(reg, value & 0xFFFFFFFF)
        for reg, value in ((UC_MIPS_REG_SP, STACK), (UC_MIPS_REG_GP, GP), (UC_MIPS_REG_RA, STOP)):
            cpu.reg_write(reg, value)
        cpu.emu_start(entry, STOP, count=200_000)
        assert cpu.reg_read(UC_MIPS_REG_PC) == STOP, (hex(entry), raw.hex())
        assert cpu.reg_read(UC_MIPS_REG_SP) == STACK
        assert all(cpu.reg_read(reg) == value for reg, value in canaries.items())
        end = unpack_from("<I", bytes(cpu.mem_read(0x80062DA4 - BASE, 4)))[0]
        assert buffer <= end <= (render.SAVE_BUFFER_END + 4096 if buffer >= render.SAVE_BUFFER_START else render.BUFFER_END + 4096)
        packet_bytes = bytes(cpu.mem_read(buffer - BASE, end - buffer))
        state = bytes(cpu.mem_read(GP + 0x70 - BASE, 0x14)) + bytes(cpu.mem_read(GP + 0x290 - BASE, 0x64))
        return cpu.reg_read(UC_MIPS_REG_V0), packet_bytes, state

    comparisons = {"measure_single": 0, "menu_single": 0, "dialog_single": 0, "native_two_byte": 0}
    for value in range(256):
        raw = bytes((value, 255))
        for entry, label in ((render.MEASURE, "measure_single"), (render.DRAW_STRING, "menu_single"),
                             (render.DIALOG, "dialog_single")):
            assert run(old, entry, raw) == run(new, entry, raw), (label, value)
            comparisons[label] += 1
    for prefix in range(0xFA, 0xFF):
        for value in range(0xE7 if prefix != 0xFE else 0xD2):
            raw = bytes((prefix, value, 255))
            for entry in (render.MEASURE, render.DRAW_STRING, render.DIALOG):
                assert run(old, entry, raw) == run(new, entry, raw), (hex(entry), raw.hex())
            comparisons["native_two_byte"] += 1

    first, second = (name_runtime.encode_rare(n) for n in (0, 1179))
    normal = b"\xB4"
    for limit in (0, 1, 2, 3, 63, 64):
        for raw in (first + second, normal + first + normal + second, first * 65):
            measured = run(new, render.MEASURE, raw + b"\xFF", limit)[0]
            if raw == first + second:
                assert measured == sum([records[0][36], records[1][36]][:limit])
            drawn = run(new, render.DRAW_STRING, raw + b"\xFF", limit)
            tokens = ([True, True] if raw == first + second else
                      [False, True, False, True] if raw == normal + first + normal + second else [True] * 65)
            expected_bytes = min(sum(render.PACKET_BYTES if rare else 32 for rare in tokens[:limit]),
                                 60 * render.PACKET_BYTES)
            assert len(drawn[1]) == expected_bytes, (limit, raw[:12].hex(), len(drawn[1]), expected_bytes)
    for raw in (b"\xF8\xFF", b"\xF8\x10\xFF", b"\xF8\x0F\x00\xFF", b"\xF8\x10\xE7\xFF",
                b"\xF8\x15\xE6\xFF", name_runtime.encode_rare(1) + b"\xFF"):
        for entry in (render.MEASURE, render.DRAW_STRING, render.DIALOG):
            assert run(old, entry, raw) == run(new, entry, raw), ("non-rare", hex(entry), raw.hex())
    for entry in (render.MEASURE, render.DRAW_STRING, render.DIALOG):
        assert run(old, entry, first + b"\xFF") == run(new, entry, first + b"\xFF", ready=False)

    def gpu_packets(cpu):
        pointer = unpack_from("<I", bytes(cpu.mem_read(OT - BASE, 4)))[0] & 0xFFFFFF
        words, seen = [], set()
        while pointer != 0xFFFFFF:
            assert pointer not in seen
            seen.add(pointer)
            tag = unpack_from("<I", bytes(cpu.mem_read(pointer, 4)))[0]
            count = tag >> 24
            words.extend(unpack(f"<{count}I", bytes(cpu.mem_read(pointer + 4, count * 4))))
            pointer = tag & 0xFFFFFF
        return words

    def gp0_check(words, all_sprites=False):
        vram = {(x + col, y + row): unpack_from("<H", tile, (row * 3 + col) * 2)[0]
                for row in range(12) for col in range(3)}
        page, at, sprites = 0, 0, []
        while at < len(words):
            word = words[at]; op = word >> 24
            if op == 0xA0:
                pos, size = words[at + 1:at + 3]
                left, top = pos & 1023, pos >> 16 & 511
                w, h = size & 65535, size >> 16
                count = (w * h + 1) // 2
                data = pack(f"<{count}I", *words[at + 3:at + 3 + count])
                for n in range(w * h):
                    vram[(left + n % w, top + n // w)] = unpack_from("<H", data, n * 2)[0]
                at += 3 + count
            elif op in (0x65, 0x67):
                pos, uv, size = words[at + 1:at + 4]
                if (page & 31, uv & 65535) == (29, 0x8400):
                    bitmap = b"".join(pack("<H", vram[(x + col, y + row)])
                                      for row in range(12) for col in range(3))
                    sprites.append((pos, uv >> 16, word, bitmap, page))
                elif all_sprites:
                    sprites.append((pos, uv >> 16, word, None, page))
                at += 4
            elif op == 0xE1:
                page = word & 0x7FF; at += 1
            elif op in (0xE2, 1):
                at += 1
            else:
                raise AssertionError(f"unexpected GP0 command {word:#x}")
        restored = b"".join(pack("<H", vram[(x + col, y + row)])
                            for row in range(12) for col in range(3))
        assert restored == tile, "scratch tile was not restored completely"
        assert page in ((0x23D, 0x23E) if all_sprites else (0x23E,)), hex(page)
        return sprites

    for batch in (False, True):
        run(new, render.DRAW_STRING, normal + first + second + normal + b"\xFF", batch=batch)
        sprites = gp0_check(gpu_packets(new))
        assert len(sprites) == 2
        assert {sprite[3] for sprite in sprites} == {compose_tile(bytes(value & 0x33 for value in tile), row[:36]) for row in records}
        assert all(sprite[1] == (503 << 6 | 17) for sprite in sprites)
    for mono in (False, True):
        for color, blink, rainbow, phase in ((7, 0, 0, 0), (0, 1, 0, 0), (7, 1, 0, 0), (7, 1, 1, 12)):
            result = run(new, render.DIALOG, first + second + b"\xFF", limit=2, xy=(352, 60),
                         wrap=360, mono=mono, color=color, blink=blink, rainbow=rainbow, phase=phase)
            assert result[0] == 76  # one wrap, 16px lower
            sprites = gp0_check(gpu_packets(new)) if result[1] else []
            expected = 0 if color == 0 and blink and not rainbow else 2
            assert len(sprites) == expected
            assert unpack_from("<I", bytes(new.mem_read(GP + 0x2F0 - BASE, 4)))[0] == 6
            assert unpack_from("<H", bytes(new.mem_read(GP + 0x78 - BASE, 2)))[0] == 0

    # Compare actual native12 GP0/CLUT output with the rare bank's corrected
    # 0/1/3 ink. White and yellow must use the same bright palette entry as
    # native glyphs, including mixed lower-plane pixels in the FE00 scratch.
    palette = window_sections(window)[1]
    _, palette_x, palette_y, palette_width, palette_height = unpack_from("<I4H", palette, 8)

    def palette_color(clut, pixel):
        left, row = (clut & 63) * 16, clut >> 6
        assert palette_x <= left + pixel < palette_x + palette_width
        assert palette_y <= row < palette_y + palette_height
        at = 20 + ((row - palette_y) * palette_width + left + pixel - palette_x) * 2
        return unpack_from("<H", palette, at)[0]

    def compare_palette(native_sprite, rare_sprite):
        assert native_sprite[1] >> 6 == rare_sprite[1] >> 6
        assert native_sprite[4] & 0x60 == rare_sprite[4] & 0x60, (native_sprite[4], rare_sprite[4])
        # Raw-texture sprites ignore the RGB modulation bytes.
        assert native_sprite[2] >> 24 == rare_sprite[2] >> 24, (native_sprite[:3], rare_sprite[:3])
        assert rare_sprite[1] & 63 == 17  # upper plane, CLUT x272
        shift = 2 if native_sprite[1] & 63 == 17 else 0
        for ink in (0, 1, 3):
            native_color = palette_color(native_sprite[1], ink << shift)
            for lower in range(4):
                assert palette_color(rare_sprite[1], ink << 2 | lower) == native_color
        # The uploaded upper plane cannot select the old dim ink2 entries.
        bitmap = rare_sprite[3]
        assert all(value >> shift & 3 != 2 for value in bitmap for shift in (2, 6))
        assert bytes(value & 0x33 for value in bitmap) == bytes(value & 0x33 for value in tile)

    palette_checks = dialog_effect_checks = 0
    for color in range(8):
        for batch in (False, True):
            run(new, render.DRAW_STRING, first + b"\xFF", color=color, batch=batch)
            rare_sprite, = gp0_check(gpu_packets(new))
            for raw in (b"\x9E\xFF", b"\xFD\x00\xFF", b"\xFE\x00\xFF"):
                run(old, render.DRAW_STRING, raw, color=color, batch=batch)
                native_sprite, = gp0_check(gpu_packets(old), all_sprites=True)
                compare_palette(native_sprite, rare_sprite)
                palette_checks += 1
        if color in (6, 7):
            assert palette_color(rare_sprite[1], 12) == (0x839C if color == 6 else 0xF39C)
            assert palette_color(rare_sprite[1], 12) != palette_color(rare_sprite[1], 8)
        for blink, rainbow, phase in ((0, 0, 0), (1, 0, 0), (1, 0, 4),
                                      (0, 1, 0), (1, 1, 12)):
            for semi in (False, True):
                options = dict(color=color, blink=blink, rainbow=rainbow, phase=phase, semi=semi)
                run(new, render.DIALOG, first + b"\xFF", **options)
                rare_sprites = gp0_check(gpu_packets(new)) if gpu_packets(new) else []
                run(old, render.DIALOG, b"\x9E\xFF", **options)
                native_sprites = gp0_check(gpu_packets(old), all_sprites=True) if gpu_packets(old) else []
                assert len(rare_sprites) == len(native_sprites)
                if rare_sprites:
                    compare_palette(native_sprites[0], rare_sprites[0])
                    assert rare_sprites[0][2] == (0x67000000 if semi else 0x65000000)
                dialog_effect_checks += 1

    run(new, render.DRAW_STRING, b"\xFD\x00" + first + b"\xFE\x00\xFF")
    mixed_sprites = gp0_check(gpu_packets(new), all_sprites=True)
    assert len(mixed_sprites) == 3
    assert sum(sprite[3] == tile for sprite in mixed_sprites) == 2
    assert sum(sprite[3] == compose_tile(bytes(value & 0x33 for value in tile), records[0][:36])
               for sprite in mixed_sprites) == 1

    # Reserve the original final batch-mode packet in the same 12KB frame.
    result = run(new, render.DRAW_STRING, first + b"\xFF",
                 buffer=render.BUFFER_MIDDLE - render.PACKET_BYTES - 12, batch=True)
    assert len(result[1]) == render.PACKET_BYTES + 12
    result = run(new, render.DRAW_STRING, first + b"\xFF",
                 buffer=render.BUFFER_MIDDLE - render.PACKET_BYTES, batch=True)
    assert len(result[1]) == 12
    result = run(new, render.DIALOG, first + b"\xE7" + second + b"\xFF", limit=2)
    assert result[0] == 76
    assert unpack_from("<I", bytes(new.mem_read(GP + 0x2F0 - BASE, 4)))[0] == 7
    assert unpack_from("<I", bytes(new.mem_read(GP + 0x294 - BASE, 4)))[0] == 1
    for low in range(0xD2, 0xEA):
        raw = bytes((0xFE, low, 0xB4, 255))
        for entry in (render.MEASURE, render.DRAW_STRING, render.DIALOG):
            assert run(old, entry, raw) == run(new, entry, raw), ("control", hex(entry), low)
    for number in (2, 3):
        with image_path(project / "OriginalROM", number).open("rb") as stream:
            disc = PatchedDisc(stream, (project / "빌드 결과" / f"FF7-Korean-Revision-Disc{number}.ppf").read_bytes())
            original = restore_dispatch(disc.file(None, f"SLPS_010.{56 + number}")[1])
        patched, program, check = render.patch_executable(original, metadata)
        assert program == code and check == report
        assert render.patch_executable(patched, metadata) == (patched, program, check)
    accepted = rejected = 0
    for buffer in (render.BUFFER_START, render.BUFFER_MIDDLE - render.PACKET_BYTES,
                   render.BUFFER_MIDDLE, render.BUFFER_END - render.PACKET_BYTES):
        result = run(new, render.DRAW_STRING, first + b"\xFF", buffer=buffer)
        assert len(result[1]) == render.PACKET_BYTES
        accepted += 1
    for buffer in (render.BUFFER_START - 4, render.BUFFER_MIDDLE - render.PACKET_BYTES + 4,
                   render.BUFFER_END - render.PACKET_BYTES + 4, render.BUFFER_END,
                   render.BUFFER_START + 1):
        # Avoid the unrelated original string routine's final batch packet.
        result = run(new, render.DRAW_STRING, first + b"\xFF", buffer=buffer)
        assert not result[1]
        rejected += 1
    # The race uses 4KB subpools at +0x0000/+0x1000, not the menu's 12KB
    # pools at +0x0000/+0x3000. Exercise both exact ends and rejected overlap.
    race_checks = 0
    for start in (render.BUFFER_START, render.CHOCOBO_BUFFER_MIDDLE):
        end = start + 4096
        for batch in (False, True):
            reserved = 12 if batch else 0
            fit = end - render.PACKET_BYTES - reserved
            result = run(new, render.DRAW_STRING, first + b"\xff", buffer=fit, batch=batch, mode=7)
            assert len(result[1]) == render.PACKET_BYTES + reserved
            result = run(new, render.DRAW_STRING, first + b"\xff", buffer=fit + 4, batch=batch, mode=7)
            assert len(result[1]) == reserved
            assert bytes(new.mem_read(end - BASE, 16)) == b"\xcc" * 16
            result = run(new, render.DRAW_STRING, first + second, buffer=start, batch=batch, mode=7)
            assert len(result[1]) == 2 * render.PACKET_BYTES + reserved
            assert len(gp0_check(gpu_packets(new))) == 2
            result = run(new, render.DRAW_STRING, first * 65, buffer=start, batch=batch, mode=7)
            assert len(result[1]) <= 4096
            assert bytes(new.mem_read(end - BASE, 16)) == b"\xcc" * 16
            race_checks += 4
    # At this address ordinary menus still have room; racing must reject it.
    address = render.CHOCOBO_BUFFER_END - render.PACKET_BYTES + 4
    assert len(run(new, render.DRAW_STRING, first, buffer=address, mode=1)[1]) == render.PACKET_BYTES
    assert not run(new, render.DRAW_STRING, first, buffer=address, mode=7)[1]
    race_checks += 2
    save_checks = 0
    for start in (render.SAVE_BUFFER_START, render.SAVE_BUFFER_MIDDLE):
        end = start + 0x5000
        assert not run(new, render.DRAW_STRING, first, buffer=start, preview=False)[1]
        for batch in (False, True):
            reserved = 12 if batch else 0
            fit = end - render.PACKET_BYTES - reserved
            result = run(new, render.DRAW_STRING, first, buffer=fit, batch=batch, preview=True)
            assert len(result[1]) == render.PACKET_BYTES + reserved
            result = run(new, render.DRAW_STRING, first, buffer=fit + 4, batch=batch, preview=True)
            assert len(result[1]) == reserved
            assert bytes(new.mem_read(end - BASE, 16)) == b"\xcc" * 16
            result = run(new, render.DRAW_STRING, first + second, buffer=start, batch=batch, preview=True)
            assert len(gp0_check(gpu_packets(new))) == 2
            save_checks += 3
        save_checks += 1
    # Six payload bytes need no internal terminator. Party names retain their
    # existing seventh FF in the 12-byte field; battle expands and re-decodes it.
    symbol_ordinals = tuple(range(name_runtime.RARE_COUNT, name_runtime.GLYPH_COUNT))
    new.mem_write(metadata["header"] - BASE, pack("<I", len(symbol_ordinals)))
    new.mem_write(metadata["ordinals"] - BASE, pack(f"<{len(symbol_ordinals)}H", *symbol_ordinals))
    new.mem_write(metadata["records"] - BASE, charset.records[name_runtime.RARE_COUNT * 37:])
    for ordinal in symbol_ordinals:
        key = name_runtime.encode_rare(ordinal) + b"\xff"
        expected = charset.records[ordinal * 37:(ordinal + 1) * 37]
        assert run(new, render.MEASURE, key)[0] == expected[36]
        for entry, mode in ((render.DRAW_STRING, 1), (render.DIALOG, 1), (render.DRAW_STRING, 7)):
            run(new, entry, key, mode=mode)
            sprite, = gp0_check(gpu_packets(new))
            assert sprite[3], (ordinal, entry, mode)
    full_name = b"".join(name_runtime.encode_rare(value) for value in symbol_ordinals[:2])
    for index in range(9):
        new.mem_write(0x8009BD88 + index * 0x84 - BASE, bytes((index,)))
    new.mem_write(0x8009BD98 - BASE, (full_name + b"\xff").ljust(12, b"\0"))
    battle_source, battle_output = SOURCE + 0x2000, SOURCE + 0x3000
    new.mem_write(battle_source - BASE, b"\xea\0\0\xff" + bytes(256))
    for entry, first_arg, second_arg in ((0x80014E50, battle_output, battle_source),
                                         (0x800150C0, battle_output, battle_source)):
        new.reg_write(UC_MIPS_REG_A0, first_arg)
        new.reg_write(UC_MIPS_REG_A1, second_arg)
        new.reg_write(UC_MIPS_REG_RA, STOP)
        new.reg_write(UC_MIPS_REG_SP, STACK)
        new.emu_start(entry, STOP, count=10000)
        assert new.reg_read(UC_MIPS_REG_PC) == STOP
        assert new.reg_read(UC_MIPS_REG_SP) == STACK
    pointer = new.reg_read(UC_MIPS_REG_V0)
    expanded = bytes(new.mem_read(pointer - BASE, 7))
    assert expanded == full_name + b"\xff"
    for entry in (render.DRAW_STRING, render.DIALOG):
        run(new, entry, expanded, limit=2)
        assert len(gp0_check(gpu_packets(new))) == 2

    # Run the actual race's fixed 4+2-byte name copy followed by its explicit FF.
    # These instructions are position-independent and can run outside the
    # overlay, keeping this test's synthetic metrics/source buffers untouched.
    copy_code = chocobo[0x4C20:0x4C48]
    assert copy_code == bytes.fromhex(
        "0a80023cd8ca428c0a80043cdcca8494"
        "0b80013cb67f23a00b80013cb07f22ac0b80013cb47f24a4")
    copy_at = 0x801C0000
    new.mem_write(copy_at - BASE, copy_code)
    name_source, name_target = 0x8009CAD8 - BASE, 0x800B7FB0 - BASE
    native_name = b"".join(charset.codes[char] for char in "갇감갑")
    assert len(native_name) == 6 and all(len(charset.codes[char]) == 2 for char in "갇감갑")
    guards = b"\xa5" * 8
    race_names = []
    for payload in (full_name, native_name):
        source_bytes = guards + payload + guards
        new.mem_write(name_source - 8, source_bytes)
        new.mem_write(name_target - 8, guards + bytes(7) + guards)
        new.reg_write(UC_MIPS_REG_V1, 0xFF)
        new.emu_start(copy_at, copy_at + len(copy_code), count=32)
        race_name = payload + b"\xff"
        assert bytes(new.mem_read(name_source - 8, len(source_bytes))) == source_bytes
        assert bytes(new.mem_read(name_target - 8, 23)) == guards + race_name + guards
        race_names.append(race_name)
    run(new, render.DRAW_STRING, race_names[0], mode=7, limit=2)
    assert len(gp0_check(gpu_packets(new))) == 2
    chocobo_native_packet_bytes = {}
    for label, mode, entry in (("field", 1, render.DIALOG), ("race", 7, render.DRAW_STRING)):
        _, packets, _ = run(new, entry, race_names[1], mode=mode)
        sprites = gp0_check(gpu_packets(new), all_sprites=True)
        assert len(sprites) == 3 and all(sprite[3] is None for sprite in sprites)
        assert len(packets) == 96
        chocobo_native_packet_bytes[label] = len(packets)
    # The equipment effect catalog uses 12px only inside its verified static
    # table. KERNEL names and the narrow statistics table retain the 8px call.
    from unicorn.mips_const import (
        UC_MIPS_REG_AT, UC_MIPS_REG_T0, UC_MIPS_REG_T1,
        UC_MIPS_REG_T2, UC_MIPS_REG_T3, UC_MIPS_REG_T4, UC_MIPS_REG_T5,
        UC_MIPS_REG_T6, UC_MIPS_REG_T7, UC_MIPS_REG_T8, UC_MIPS_REG_T9,
        UC_MIPS_REG_HI, UC_MIPS_REG_LO,
    )
    preserved = (UC_MIPS_REG_AT, UC_MIPS_REG_A0, UC_MIPS_REG_A1, UC_MIPS_REG_A2, UC_MIPS_REG_A3,
                 UC_MIPS_REG_RA, UC_MIPS_REG_GP, UC_MIPS_REG_SP, *saved,
                 UC_MIPS_REG_T0, UC_MIPS_REG_T1, UC_MIPS_REG_T2, UC_MIPS_REG_T3,
                 UC_MIPS_REG_T4, UC_MIPS_REG_T5, UC_MIPS_REG_T6, UC_MIPS_REG_T7,
                 UC_MIPS_REG_T8, UC_MIPS_REG_T9, UC_MIPS_REG_HI, UC_MIPS_REG_LO)
    mixed_checks = 0
    pointers = (0, 0x80063524, 0x801D84D4, 0x801D8544, 0x801D8553,
                0x801D8554, 0x801D8555, 0x801D8564,
                0x801D8573, 0x801D8574, 0x801D8575, 0x801D8584, 0x801D8633,
                0x801D61D3, 0x801D61D4, 0x801D61E4, 0x801D61F4, 0x801D6293, 0x801D6294,
                0x801D8634, 0x801D8635, 0xFFFFFFFF)
    for pointer in pointers:
        for i, register in enumerate(preserved):
            new.reg_write(register, 0x12340000 + i)
        new.reg_write(UC_MIPS_REG_A2, pointer)
        new.reg_write(UC_MIPS_REG_RA, STOP)
        new.reg_write(UC_MIPS_REG_GP, GP)
        new.reg_write(UC_MIPS_REG_SP, STACK)
        before = {register: new.reg_read(register) for register in preserved}
        targets = []

        def mixed_target(current, pc, size, user):
            if pc in (report["entries"]["large_1f"], 0x80027300):
                targets.append(pc)
                current.emu_stop()

        hook = new.hook_add(UC_HOOK_CODE, mixed_target)
        new.emu_start(report["entries"]["equipment_mixed"], STOP, count=64)
        new.hook_del(hook)
        effect = (0x801D8574 <= pointer < 0x801D8624 or 0x801D61D4 <= pointer < 0x801D6284)
        expected = report["entries"]["large_1f"] if effect and pointer not in (0x801D8584, 0x801D61E4) else 0x80027300
        assert targets == [expected], (pointer, targets)
        assert all(new.reg_read(register) == value for register, value in before.items())
        mixed_checks += 1
    report.update({"normal_path_comparisons": comparisons, "rare_samples": list(sample),
                   "rare_bitmap_and_full_tile_restore": "passed",
                   "native_12px_palette_color_checks": palette_checks,
                   "native_dialog_color_blink_rainbow_semi_checks": dialog_effect_checks,
                   "rare_bank_native_ink_and_width": "passed", "primitive_bound_accept": accepted,
                   "primitive_bound_reject": rejected, "cell_limits_and_wrap": "passed",
                   "native_sdk_packet_helpers": True, "chocobo_4KB_boundary_checks": race_checks, "save_20KB_boundary_checks": save_checks,
                   "full_six_byte_battle_and_chocobo_render_roundtrip": "passed", "original_name_symbol_draws": len(symbol_ordinals) * 3, "three_disc_anchors_and_idempotence": "passed",
                   "chocobo_three_two_byte_glyphs_packet_bytes": chocobo_native_packet_bytes,
                   "chocobo_name_copy_adjacent_bytes_preserved": True,
                   "equipment_mixed_boundary_and_ABI_checks": mixed_checks,
                   "gameplay_tested": False})
    return report


if __name__ == "__main__":
    import json
    print(json.dumps(verify(Path(__file__).resolve().parents[3]), ensure_ascii=False, indent=2))
