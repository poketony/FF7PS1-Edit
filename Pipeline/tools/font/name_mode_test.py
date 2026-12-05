"""Native mode-entry and field/world token-boundary checks without gameplay."""

import gzip
from struct import pack, unpack_from

from common.disc import Disc, image_path
from font import field_names, name_mode, name_runtime, world_names


def verify(project, small=False):
    from unicorn import Uc, UC_ARCH_MIPS, UC_MODE_MIPS32, UC_MODE_LITTLE_ENDIAN, UC_HOOK_CODE, UC_HOOK_MEM_READ
    from unicorn.mips_const import (
        UC_MIPS_REG_A0, UC_MIPS_REG_A1, UC_MIPS_REG_A2, UC_MIPS_REG_A3,
        UC_MIPS_REG_V0, UC_MIPS_REG_V1, UC_MIPS_REG_RA, UC_MIPS_REG_PC,
        UC_MIPS_REG_SP, UC_MIPS_REG_GP, UC_MIPS_REG_S0, UC_MIPS_REG_S1,
        UC_MIPS_REG_S2, UC_MIPS_REG_S3, UC_MIPS_REG_S4, UC_MIPS_REG_S5,
        UC_MIPS_REG_S6, UC_MIPS_REG_S7, UC_MIPS_REG_FP, UC_MIPS_REG_HI, UC_MIPS_REG_LO,
        UC_MIPS_REG_T0, UC_MIPS_REG_T1, UC_MIPS_REG_T2, UC_MIPS_REG_T3,
        UC_MIPS_REG_T4, UC_MIPS_REG_T5, UC_MIPS_REG_T6, UC_MIPS_REG_T7,
        UC_MIPS_REG_T8, UC_MIPS_REG_T9,
    )
    base, sp, stop = 0x80000000, 0x801FF000, 0x80082000
    context = {"bank_lba": 317807, "stock_j": bytes(32), "fallback": b"", "sidecar": b""} if small else None
    runtime, meta = name_runtime.runtime_bytes(0x80063704, 317797, small=context)
    targets = {"field_entry": 0x800C90C4, "world_entry": 0x800A460C,
               "menu_entry": 0x80023650, "name_entry": 0x801D12EC,
               "battle_entry": 0x800A00CC}
    callers = (UC_MIPS_REG_V0, UC_MIPS_REG_V1, UC_MIPS_REG_A0, UC_MIPS_REG_A1,
               UC_MIPS_REG_A2, UC_MIPS_REG_A3, UC_MIPS_REG_T0, UC_MIPS_REG_T1,
               UC_MIPS_REG_T2, UC_MIPS_REG_T3, UC_MIPS_REG_T4, UC_MIPS_REG_T5,
               UC_MIPS_REG_T6, UC_MIPS_REG_T7, UC_MIPS_REG_T8, UC_MIPS_REG_T9)
    saved = (UC_MIPS_REG_S0, UC_MIPS_REG_S1, UC_MIPS_REG_S2, UC_MIPS_REG_S3,
             UC_MIPS_REG_S4, UC_MIPS_REG_S5, UC_MIPS_REG_S6, UC_MIPS_REG_S7,
             UC_MIPS_REG_FP, UC_MIPS_REG_GP)

    def cpu_for(exe):
        cpu = Uc(UC_ARCH_MIPS, UC_MODE_MIPS32 | UC_MODE_LITTLE_ENDIAN)
        cpu.mem_map(0, 0x200000)
        load, size = unpack_from("<II", exe, 0x18)
        cpu.mem_write(load - base, exe[0x800:0x800 + size])
        cpu.mem_write(meta["address"] - base, runtime)
        return cpu

    transitions = 0
    for number in (1, 2, 3):
        with image_path(project / "OriginalROM", number).open("rb") as stream:
            disc = Disc(stream)
            exe = disc.file(None, f"SLPS_010.{56 + number}")[1]
        patched, report = name_mode.patch_executable(exe, meta)
        assert len(report["hooks"]) == 6
        assert name_mode.patch_executable(patched, meta)[0] == patched
        relocated, table = name_mode.patch_name_table(patched, 317741, 0x1C000)
        assert name_mode.patch_name_table(relocated, 317741, 0x1C000)[0] == relocated
        for site, original, delay, mode in name_mode.HOOKS:
            for states in ((0,), (2, 1, 0)):
                cpu = cpu_for(relocated)
                initial = {reg: 0x12345000 + i for i, reg in enumerate((*callers, *saved))}
                initial[UC_MIPS_REG_S0] = targets["battle_entry"] if mode == "battle_entry" else 0x12345678
                for reg, value in initial.items():
                    cpu.reg_write(reg, value)
                cpu.reg_write(UC_MIPS_REG_SP, sp)
                cpu.reg_write(UC_MIPS_REG_RA, stop)
                cpu.reg_write(UC_MIPS_REG_HI, 0x456789AB)
                cpu.reg_write(UC_MIPS_REG_LO, 0x76543210)
                cpu.mem_write(sp - base - 144, b"\xa5" * 16)
                cpu.mem_write(sp - base, b"\x5a" * 16)
                pending, polls, preloads, observed, small_actions = list(states), [], [], [], []

                def external(current, pc, size, user):
                    if pc == name_mode.READ_CHAIN:
                        assert pending
                        value = pending.pop(0)
                        polls.append(value)
                        current.reg_write(UC_MIPS_REG_V0, value)
                        current.reg_write(UC_MIPS_REG_PC, current.reg_read(UC_MIPS_REG_RA))
                    elif pc == meta["preload_cd"]:
                        assert polls[-1] == 0 and not pending
                        preloads.append(pc)
                        for reg in callers:
                            current.reg_write(reg, 0x87654321)
                        current.reg_write(UC_MIPS_REG_HI, 0x11111111)
                        current.reg_write(UC_MIPS_REG_LO, 0x22222222)
                        current.reg_write(UC_MIPS_REG_PC, current.reg_read(UC_MIPS_REG_RA))
                    elif small and pc in (meta["small_load_menu"], meta["small_invalidate"]):
                        expected = meta["small_load_menu"] if mode in ("menu_entry", "name_entry") else meta["small_invalidate"]
                        assert pc == expected
                        small_actions.append(pc)
                        for reg in callers:
                            current.reg_write(reg, 0xCAFEBABE)
                        current.reg_write(UC_MIPS_REG_HI, 0x33333333)
                        current.reg_write(UC_MIPS_REG_LO, 0x44444444)
                        current.reg_write(UC_MIPS_REG_PC, current.reg_read(UC_MIPS_REG_RA))
                    elif pc == targets[mode]:
                        observed.append(pc)
                        current.emu_stop()

                cpu.hook_add(UC_HOOK_CODE, external)
                cpu.emu_start(site, stop, count=10000)
                assert observed == [targets[mode]] and preloads == [meta["preload_cd"]]
                assert len(small_actions) == int(small)
                assert polls == list(states)
                assert cpu.reg_read(UC_MIPS_REG_RA) == site + 8
                assert cpu.reg_read(UC_MIPS_REG_SP) == sp
                expected = initial.copy()
                if mode == "name_entry":
                    expected[UC_MIPS_REG_A0] = initial[UC_MIPS_REG_S0]
                if site == 0x800113F8:
                    expected[UC_MIPS_REG_A3] = 0
                elif site == 0x80011428:
                    expected[UC_MIPS_REG_A3] = 0x801B0000
                assert all(cpu.reg_read(reg) == value for reg, value in expected.items()), (number, mode)
                assert cpu.reg_read(UC_MIPS_REG_HI) == 0x456789AB
                assert cpu.reg_read(UC_MIPS_REG_LO) == 0x76543210
                assert bytes(cpu.mem_read(sp - base - 144, 16)) == b"\xa5" * 16
                assert bytes(cpu.mem_read(sp - base, 16)) == b"\x5a" * 16
                transitions += 1

    with image_path(project / "OriginalROM", 1).open("rb") as stream:
        disc = Disc(stream)
        exe = disc.file(None, "SLPS_010.57")[1]
        field = bytearray(gzip.decompress(disc.file("FIELD", "FIELD.BIN")[1][8:]))
        world = disc.file("WORLD", "WORLD.BIN")[1]
    byte_limit = field_names.NAME_BYTE_LIMIT
    field_code_at = 0x80108000
    field_code = field_names.patch_name_copy(field, 0x800A0000, field_code_at)
    changed_world, world_report = world_names.patch_world(world, meta)
    assert world_names.patch_world(changed_world, meta)[0] == changed_world
    copies = 0
    values = [(bytes((i,)), 1) for i in range(0xE7)]
    values += [(bytes((bank, 0x10)), 2) for bank in range(0xFA, 0xFF)]
    values += [(name_runtime.encode_rare(i), 3) for i in range(name_runtime.GLYPH_COUNT)]
    for mode, raw, text_register, budget_register, cost_register, entry_sites, done in (
        ("field", bytes(field), UC_MIPS_REG_S3, UC_MIPS_REG_S6, UC_MIPS_REG_S4,
         (field_names.NAMED_CHARACTER, field_names.PARTY_CHARACTER), 0x800CF328),
        ("world", gzip.decompress(changed_world[8:]), UC_MIPS_REG_S4, UC_MIPS_REG_S7, UC_MIPS_REG_S5,
         (world_names.NAMED_CHARACTER, world_names.PARTY_CHARACTER), 0x800BA864),
    ):
        cpu = cpu_for(exe)
        cpu.mem_write(0xA0000, raw)
        cpu.mem_write(field_code_at - base, field_code)
        source_limit = [0x80085020]

        def source_reads(current, access, address, size, value, user):
            if 0x80085000 <= address < 0x80085020:
                assert address + size <= source_limit[0], (mode, address, source_limit[0])

        cpu.hook_add(UC_HOOK_MEM_READ, source_reads)
        for site in entry_sites:
            for value, width in values:
                for offset in sorted({0, field_names.LEGACY_NAME_BYTE_LIMIT - width, byte_limit - width,
                                      *range(byte_limit - width + 1, byte_limit)}):
                    copied = width if offset + width <= byte_limit else 1
                    source_limit[0] = 0x80085000 + byte_limit - offset
                    window, text, source, offset_ptr, budget = 2, 0x80084000, 0x80085000, 0x80086000, 0x80087000
                    cpu.mem_write(source - base, value + b"\xff" + b"\xa5" * 8)
                    cpu.mem_write(text - base, b"\xcd" * 32)
                    win = field_names.DIALOGUE_WINDOWS + window * 48
                    cpu.mem_write(win - base, b"\xa5" * 48)
                    cpu.mem_write(win + 0x12 - base, pack("<2H", 7, 5))
                    cpu.mem_write(offset_ptr - base, pack("<H", offset))
                    cpu.mem_write(budget + window * 2 - base, pack("<H", 100))
                    cpu.reg_write(UC_MIPS_REG_A0, window * 3)
                    if site == entry_sites[0]:
                        for reg, arg in ((UC_MIPS_REG_A1, source), (UC_MIPS_REG_A2, offset_ptr), (UC_MIPS_REG_A3, window * 2)):
                            cpu.reg_write(reg, arg)
                    else:
                        for reg, arg in ((UC_MIPS_REG_V1, source), (UC_MIPS_REG_A1, offset_ptr), (UC_MIPS_REG_A2, window * 2)):
                            cpu.reg_write(reg, arg)
                    cpu.reg_write(text_register, text)
                    cpu.reg_write(budget_register, budget)
                    cpu.reg_write(cost_register, 7)
                    cpu.reg_write(UC_MIPS_REG_SP, sp)
                    cpu.reg_write(UC_MIPS_REG_RA, stop)
                    saved_before = {reg: cpu.reg_read(reg) for reg in saved}
                    cpu.emu_start(site, done, count=10000)
                    assert cpu.reg_read(UC_MIPS_REG_PC) == done, (mode, site, value)
                    assert bytes(cpu.mem_read(text - base, 5)) == b"\xcd" * 5
                    assert bytes(cpu.mem_read(text + 5 - base, copied)) == value[:copied]
                    assert bytes(cpu.mem_read(text + 5 + copied - base, 8)) == b"\xcd" * 8
                    assert unpack_from("<2H", bytes(cpu.mem_read(win + 0x12 - base, 4))) == (8, 5 + copied)
                    assert unpack_from("<H", bytes(cpu.mem_read(offset_ptr - base, 2)))[0] == offset + copied
                    assert unpack_from("<H", bytes(cpu.mem_read(budget + window * 2 - base, 2)))[0] == 93
                    assert cpu.reg_read(UC_MIPS_REG_SP) == sp
                    assert all(cpu.reg_read(reg) == value for reg, value in saved_before.items())
                    copies += 1
        # Enter through the original branches, copy five double-byte syllables,
        # then execute the original completion path at the terminator.
        raw_name = bytes.fromhex("FA10 FB10 FC10 FD10 FE10")
        source, output, offset_ptr, budget, script_ptr = (
            0x80085000, 0x80084000, 0x80086000, 0x80087000, 0x80088000)
        window = 2
        win = field_names.DIALOGUE_WINDOWS + window * 48
        gates = field_names.NAME_GATES if mode == "field" else world_names.NAME_GATES
        window_register = UC_MIPS_REG_S1 if mode == "field" else UC_MIPS_REG_S3
        script_register = UC_MIPS_REG_S0 if mode == "field" else UC_MIPS_REG_S2
        ff_register = UC_MIPS_REG_S2 if mode == "field" else UC_MIPS_REG_S0
        for named, gate in enumerate(gates):
            cpu.mem_write(source - base, raw_name + b"\xff" + b"\xa5" * 9)
            cpu.mem_write(output - base, b"\xcd" * 32)
            cpu.mem_write(win + 0x12 - base, pack("<2H", 0, 0))
            cpu.mem_write(offset_ptr - base, pack("<H", 0))
            cpu.mem_write(budget + 2 * window - base, pack("<H", 100))
            cpu.mem_write(script_ptr - base, pack("<I", 0x80089000))
            cpu.reg_write(window_register, window)
            cpu.reg_write(script_register, script_ptr)
            cpu.reg_write(text_register, output)
            cpu.reg_write(budget_register, budget)
            cpu.reg_write(cost_register, 7)
            source_limit[0] = source + byte_limit
            for offset in range(0, byte_limit + 1, 2):
                lead = raw_name[offset] if offset < byte_limit else 0xFF
                if named == 0:
                    arguments = ((UC_MIPS_REG_V0, 0xFF), (UC_MIPS_REG_V1, lead),
                                 (UC_MIPS_REG_A1, source + offset), (UC_MIPS_REG_A2, offset_ptr),
                                 (UC_MIPS_REG_A3, 2 * window))
                else:
                    arguments = ((UC_MIPS_REG_V0, lead), (UC_MIPS_REG_V1, source + offset),
                                 (UC_MIPS_REG_A1, offset_ptr), (UC_MIPS_REG_A2, 2 * window),
                                 (ff_register, 0xFF))
                for reg, argument in arguments:
                    cpu.reg_write(reg, argument)
                cpu.reg_write(UC_MIPS_REG_A0, offset)
                cpu.reg_write(UC_MIPS_REG_SP, sp)
                cpu.reg_write(UC_MIPS_REG_RA, stop)
                cpu.emu_start(gate - 4, done, count=10000)
                assert cpu.reg_read(UC_MIPS_REG_PC) == done, (mode, gate, offset)
                copied = offset + 2 if offset < byte_limit else byte_limit
                assert bytes(cpu.mem_read(output - base, 16)) == raw_name[:copied] + b"\xcd" * (16 - copied)
                actual_offset, = unpack_from("<H", bytes(cpu.mem_read(offset_ptr - base, 2)))
                assert actual_offset == (0 if offset == byte_limit else copied), (mode, gate, offset)
                assert bytes(cpu.mem_read(win + 0x12 - base, 4)) == pack("<2H", copied // 2, copied)
                remaining, = unpack_from("<H", bytes(cpu.mem_read(budget + 2 * window - base, 2)))
                assert remaining == 100 - 7 * (copied // 2)
            assert bytes(cpu.mem_read(script_ptr - base, 4)) == pack("<I", 0x80089001)
    return {"small_bank_mode_guard": small, "mode_callsite_checks": transitions, "native_token_copy_checks": copies,
            "full_native_name_substitution_paths": 4,
            "preload_only_after_idle": True, "mode_arguments_temporaries_hi_lo_preserved": True,
            "one_budget_charge_per_glyph": True, "world_overlay_bounds_preserved": True,
            "world_compressed_bytes": world_report["compressed_bytes"], "resident_bytes": len(runtime)}
