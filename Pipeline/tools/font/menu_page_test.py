"""Native SDK ordering-table regressions for mixed 8px/12px menus."""
from struct import pack, pack_into, unpack_from

from font import name_render, name_runtime, name_save, small_latin
from font.stage import window_sections


def verify(executable, window, assets):
    from unicorn import Uc, UC_ARCH_MIPS, UC_MODE_MIPS32, UC_MODE_LITTLE_ENDIAN
    from unicorn import mips_const as r
    from font import name_keyboard_ext as ext
    from text.kernel_ui import encode as kernel_encode

    base, gp, sp, stop = 0x80000000, 0x80070000, 0x801FE000, 0x801F0000
    source, rectangle, ot = 0x800A2000, 0x800A3000, 0x80095000
    runtime = name_runtime.runtime_metadata(0x80063704)
    executable = small_latin.patch_menu_renderer(executable)
    executable, draw, report = name_render.patch_executable(executable, runtime)
    entries = report["entries"]
    resident = name_runtime.runtime_bytes(runtime["address"], 0, draw_code=draw)[0]
    cpu = Uc(UC_ARCH_MIPS, UC_MODE_MIPS32 | UC_MODE_LITTLE_ENDIAN)
    cpu.mem_map(0, 0x200000)
    load, size = unpack_from("<II", executable, 0x18)
    cpu.mem_write(load - base, executable[0x800:0x800 + size])
    cpu.mem_write(runtime["address"] - base, resident)
    cpu.mem_write(0xA0000, window_sections(window)[-1])
    cpu.mem_write(0x70628, pack("<I", 0x800A0000))
    cpu.mem_write(rectangle - base, pack("<4H", 0, 0, 256, 256))
    saved = tuple(getattr(r, "UC_MIPS_REG_" + name) for name in
                  ("S0", "S1", "S2", "S3", "S4", "S5", "S6", "S7", "FP"))

    def reset(pool=name_render.BUFFER_START, mode=1, batch=False):
        cpu.mem_write(gp - base, bytes(0x400))
        cpu.mem_write(gp + 0xB8 - base, bytes((64, int(batch))))
        cpu.mem_write(gp + 0x2C0 - base, pack("<I", ot))
        cpu.mem_write(ot - base, pack("<I", 0xFFFFFF))
        cpu.mem_write(0x62DA4, pack("<I", pool))
        cpu.mem_write(name_render.GAME_STATE - base, pack("<h", mode))
        cpu.mem_write(sp - base, bytes(0x200))
        cpu.mem_write(sp + 16 - base, pack("<I", 7))
        for n, reg in enumerate(saved):
            cpu.reg_write(reg, 0x12340000 + n)
        cpu.reg_write(r.UC_MIPS_REG_SP, sp)
        cpu.reg_write(r.UC_MIPS_REG_GP, gp)

    def call(entry, *args):
        before = {reg: cpu.reg_read(reg) for reg in saved}
        for reg, value in zip((r.UC_MIPS_REG_A0, r.UC_MIPS_REG_A1,
                               r.UC_MIPS_REG_A2, r.UC_MIPS_REG_A3), args):
            cpu.reg_write(reg, value & 0xFFFFFFFF)
        cpu.reg_write(r.UC_MIPS_REG_RA, stop)
        cpu.emu_start(entry, stop, count=100_000)
        assert cpu.reg_read(r.UC_MIPS_REG_PC) == stop
        assert cpu.reg_read(r.UC_MIPS_REG_SP) == sp
        assert cpu.reg_read(r.UC_MIPS_REG_GP) == gp
        assert all(cpu.reg_read(reg) == value for reg, value in before.items())

    def close(page):
        call(0x800269E0, 0, 1, page, rectangle)

    def sprites():
        pointer = unpack_from("<I", bytes(cpu.mem_read(ot - base, 4)))[0] & 0xFFFFFF
        page, found, seen = None, [], set()
        while pointer != 0xFFFFFF:
            assert pointer not in seen and pointer < 0x200000
            seen.add(pointer)
            tag = unpack_from("<I", bytes(cpu.mem_read(pointer, 4)))[0]
            count = tag >> 24
            words = unpack_from(f"<{count}I", bytes(cpu.mem_read(pointer + 4, count * 4)))
            if words:
                command = words[0] >> 24
                if command == 0xE1:
                    page = words[0] & 0x3FF
                elif command in (0x65, 0x75):
                    x, y = unpack_from("<hh", pack("<I", words[1]))
                    dimensions = (8, 8) if command == 0x75 else (words[3] & 0xFFFF, words[3] >> 16)
                    found.append((x, y, dimensions, page))
            pointer = tag & 0xFFFFFF
        return found

    # Preserve the exact original draw mode, including ABR bits, after each
    # converted label. Actual SDK packets run in reverse ordering-table order.
    generic = 0
    for page in (0x1F, 0x3F, 0x7F):
        for batch in (False, True):
            for pool in (name_render.BUFFER_START, name_render.BUFFER_MIDDLE,
                         name_render.SAVE_BUFFER_START, name_render.SAVE_BUFFER_MIDDLE):
                reset(pool, batch=batch)
                cpu.mem_write(source - base, small_latin.encode_latin("GIL") + b"\xFF")
                call(0x80027300, 20, 30, source, 7)
                call(0x80028DAC, 60, 30, 12345, 10)
                cpu.mem_write(source - base, b"\xB4\xFF")
                call(entries[f"large_{page:x}"], 200, 100, source, 7)
                close(page)
                result = sprites()
                assert any(y == 100 and wh == (12, 12) for x, y, wh, mode in result)
                assert all(mode == (0x200 | page) for x, y, wh, mode in result if y == 30), result
                generic += 1

    boundary = 0
    for middle, end, mode in ((name_render.BUFFER_START, name_render.BUFFER_MIDDLE, 1),
                              (name_render.BUFFER_MIDDLE, name_render.BUFFER_END, 1),
                              (name_render.BUFFER_START, name_render.CHOCOBO_BUFFER_MIDDLE, 7),
                              (name_render.CHOCOBO_BUFFER_MIDDLE, name_render.CHOCOBO_BUFFER_END, 7),
                              (name_render.SAVE_BUFFER_START, name_render.SAVE_BUFFER_MIDDLE, 1),
                              (name_render.SAVE_BUFFER_MIDDLE, name_render.SAVE_BUFFER_END, 1)):
        for space, accepted in ((56, True), (52, False)):
            pool = end - space
            reset(pool, mode=mode)
            cpu.mem_write(source - base, b"\xB4\xFF")
            cpu.mem_write(end - base, b"\xA5" * 16)
            call(entries["large_7f"], 40, 60, source, 7)
            after = unpack_from("<I", bytes(cpu.mem_read(0x62DA4, 4)))[0]
            assert (after > pool) == accepted and after <= end
            assert bytes(cpu.mem_read(end - base, 16)) == b"\xA5" * 16
            boundary += 1
    reset()
    cpu.mem_write(source - base, b"\xB4" * 193 + b"\xFF")
    call(entries["large_7f"], 40, 60, source, 7)
    assert not sprites(), "unterminated/beyond-limit UI text must not emit GPU packets"

    # The original root amount field remains ten cells. ROOT retains its
    # original one-cell Korean currency label; every uint32 balance fits.
    root = assets["ROOT"]
    root, _, _ = name_render.patch_executable(small_latin.patch_menu_renderer(root), runtime)
    cpu.mem_write(load - base, root[0x800:0x800 + size])
    currency = 0
    for amount in (0, 9, 9999999, 99999999, 999999999, 0xFFFFFFFF):
        reset()
        cpu.mem_write(0x9C8B0, pack("<I", amount))
        cpu.reg_write(r.UC_MIPS_REG_S4, 280)
        cpu.reg_write(r.UC_MIPS_REG_S0, 7)
        cpu.reg_write(r.UC_MIPS_REG_S1, 0x80049128)
        cpu.reg_write(r.UC_MIPS_REG_S3, sp + 0x30)
        cpu.emu_start(0x8002449C, 0x800244F4, count=100_000)
        result = sprites()
        assert all(page == 0x27F for x, y, wh, page in result), result
        labels = [(x, x + 8) for x, y, wh, page in result if wh == (8, 8)]
        numbers = [(x, x + 7) for x, y, wh, page in result if wh == (7, 8)]
        assert labels == [(285, 293)]
        # The small Korean ink occupies columns 1..6; numeric cells can touch
        # its transparent edges without overlapping their visible pixels.
        assert numbers and max(right for left, right in numbers) <= 280 + 86
        assert min(left for left, right in numbers) >= 291
        currency += 1

    # Actual native root fragment queues both EXP/Limit frames, then the
    # converted static labels, then its original closing 3F mode.
    reset()
    for reg, value in ((r.UC_MIPS_REG_S5, 0), (r.UC_MIPS_REG_S4, 0),
                       (r.UC_MIPS_REG_S2, 40), (r.UC_MIPS_REG_S3, 0)):
        cpu.reg_write(reg, value)
    cpu.mem_write(0x9BD97, b"\x80")
    cpu.mem_write(sp + 0x488 - base, pack("<I", 202))
    cpu.emu_start(0x80024728, 0x800248BC, count=100_000)
    frames = [(x, y, wh, page) for x, y, wh, page in sprites() if wh == (64, 8)]
    assert len(frames) == 2 and all(page == 0x23F for x, y, wh, page in frames), frames

    # Original title fragment: translated Continue executes before NEW GAME
    # in GPU order. Its restore packet must protect the original English text.
    save, _ = name_save.patch_menu(assets["SAVEMENU.MNU"], runtime)
    cpu.mem_write(0x1D0000, save)
    reset(name_render.SAVE_BUFFER_START)
    cpu.mem_write(0xB0000, pack("<h", 20))
    cpu.mem_write(0x1E3636, pack("<h", 20))
    cpu.mem_write(0x1E8F9C, b"\x01")
    cpu.reg_write(r.UC_MIPS_REG_S0, 0x800B0000)
    cpu.emu_start(0x801D43E4, 0x801D447C, count=100_000)
    result = sprites()
    assert any(y == 26 and wh == (8, 8) for x, y, wh, page in result)
    assert all(page == 0x27F for x, y, wh, page in result if y == 26), result

    # Actual Save name/level/number fragment, with root's protective name call.
    reset(name_render.SAVE_BUFFER_START)
    cpu.mem_write(0xB0000, b"\0" * 4 + b"\x63" + b"\0" * 3 + b"\xB4\xFF")
    cpu.reg_write(r.UC_MIPS_REG_S7, 100)
    cpu.reg_write(r.UC_MIPS_REG_S6, 0x800B0000)
    cpu.emu_start(0x801D39D8, 0x801D3A30, count=100_000)
    close(0x7F)
    result = sprites()
    assert any(x == 184 and wh == (12, 12) for x, y, wh, page in result)
    assert all(page == 0x27F for x, y, wh, page in result if wh in ((7, 8), (8, 8))), result

    # Indicator's original 8px string is queued before the large key grid.
    cpu.mem_write(ext.INDICATOR - base, ext.indicator_program())
    reset()
    cpu.mem_write(ext.PAGE_NUMBER - base, pack("<I", 0))
    call(ext.INDICATOR)
    cpu.mem_write(source - base, b"\xB4\xFF")
    call(0x80026EF0, 40, 120, source, 7)
    close(0x7F)
    result = sprites()
    indicator = [(x, y, wh, page) for x, y, wh, page in result if y == 84]
    assert len(indicator) == 5 and all(page == 0x27F for x, y, wh, page in indicator), result

    # No inverse decode alias may choose an old blank slot now holding 싸.
    assert kernel_encode(43, "레벨", {}, {}) == b"\xDC\xA4"
    assert kernel_encode(44, "다음 레벨까지:", {}, {}) == bytes.fromhex("79923FDCA45D9BD5")
    level_uv = []
    for text in (kernel_encode(43, "레벨", {}, {}), kernel_encode(44, "다음 레벨까지:", {}, {})):
        reset()
        cpu.mem_write(source - base, text + b"\xFF")
        call(0x80027300, 20, 20, source, 7)
        close(0x3F)
        assert len(sprites()) == len(text)
        level_uv.append(text.hex())

    return {"native_sdk_reverse_ot_cases": generic, "wrapper_pool_boundary_cases": boundary,
            "root_exp_and_limit_gauge_fragment": "passed", "root_uint32_currency_cases": currency,
            "title_new_game_and_continue": "passed", "save_name_level_and_digits": "passed",
            "name_keyboard_indicator_after_large_grid": "passed", "canonical_level_codes": level_uv,
            "restored_pages": ["1F", "3F", "7F"], "gameplay_tested": False}
