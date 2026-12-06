"""CPU, original MNU hook and native F9 checks; no ROM/PPF or device writes."""
from pathlib import Path
from struct import pack, unpack_from

from common.disc import Disc, image_path
from font import small_runtime as runtime
from text import kernel


def verify(project):
    from unicorn import Uc, UC_ARCH_MIPS, UC_MODE_MIPS32, UC_MODE_LITTLE_ENDIAN, UC_HOOK_CODE
    from unicorn import mips_const as r
    base, sp, stop = 0x80000000, 0x801FF000, 0x80008000
    address, ready, lba = 0x80068000, 0x8006371C, 317900
    code, entries = runtime.runtime_code(address, ready, lba)
    cpu = Uc(UC_ARCH_MIPS, UC_MODE_MIPS32 | UC_MODE_LITTLE_ENDIAN)
    cpu.mem_map(0, 0x200000)
    source_kernel, source_exe = None, None
    from font import small_resource
    assert runtime.HEADER_WORDS == small_resource.HEADER_WORDS and runtime.BANK_BYTES == small_resource.LOAD_BYTES
    disc_reports = []
    for n in (1, 2, 3):
        with image_path(project / "OriginalROM", n).open("rb") as stream:
            disc = Disc(stream)
            original = disc.file(None, f"SLPS_010.{56 + n}")[1]
            revised, patch_report = runtime.patch_executable(original, entries)
            assert runtime.patch_executable(revised, entries)[0] == revised
            source = disc.file("INIT", "KERNEL.BIN")[1]
            compact, report = runtime.compact_kernel_text(source)
            assert runtime.compact_kernel_text(compact)[0] == compact
            assert len(compact) == len(source)
            menu_lengths = {name: length for name, (_, length) in disc.directory(*disc.root["MENU"]).items()}
            assert max(menu_lengths.values()) == 113832
            assert 0x801D0000 + max(menu_lengths.values()) == 0x801EBCA8 < runtime.BANK_BASE
            from font.name_keyboard_ext import LOAD_SIZE
            assert 0x801D0000 + LOAD_SIZE == runtime.BANK_BASE
            disc_reports.append({"disc": n, "raw_bytes_saved": report["raw_text_saved"],
                                 "encoded_size": len(compact), "source_strings_preserved": True,
                                 "native_save_load_end": 0x801EBCA8, "expanded_name_load_end": runtime.BANK_BASE})
            if n == 1:
                source_kernel, source_exe = source, revised
    load, size = unpack_from("<II", source_exe, 0x18)
    cpu.mem_write(load - base, source_exe[0x800:0x800 + size])
    cpu.mem_write(address - base, code)
    cpu.mem_write(0x62C3C, pack("<I",0x801D0000))
    state = {"busy": [1, 1, 0], "reads": 0, "sync": 0, "bad": False, "menu_reads": 0}
    canary_regs = tuple(getattr(r, "UC_MIPS_REG_" + name) for name in
                        ("S0", "S1", "S2", "S3", "S4", "S5", "S6", "S7", "GP", "FP"))

    def native(current, pc, size, user):
        value = 0
        if pc == runtime.READ_CHAIN:
            value = state["busy"].pop(0) if state["busy"] else 0
        elif pc == runtime.DRAW_SYNC:
            assert current.reg_read(r.UC_MIPS_REG_A0) == 0
            state["sync"] += 1
        elif pc == runtime.READ_FILE:
            assert current.reg_read(r.UC_MIPS_REG_A0) == lba
            assert current.reg_read(r.UC_MIPS_REG_A1) == runtime.BANK_BYTES
            assert current.reg_read(r.UC_MIPS_REG_A2) == runtime.BANK_BASE
            assert current.reg_read(r.UC_MIPS_REG_A3) == 0
            data = bytearray(runtime.BANK_BYTES)
            data[:32] = pack("<8I", *runtime.HEADER_WORDS)
            if state["bad"]:
                data[4] ^= 1
            current.mem_write(runtime.BANK_BASE - base, bytes(data))
            state["busy"] = [1, 0]
            state["reads"] += 1
        elif pc == 0x80033DA8:
            assert current.reg_read(r.UC_MIPS_REG_A2) == 0x801D0000
            assert current.reg_read(r.UC_MIPS_REG_A3) == 0
            state["menu_reads"] += 1
            state["busy"] = [1, 1, 0]
        else:
            return
        current.reg_write(r.UC_MIPS_REG_V0, value)
        current.reg_write(r.UC_MIPS_REG_PC, current.reg_read(r.UC_MIPS_REG_RA))

    hook = cpu.hook_add(UC_HOOK_CODE, native)
    cpu.mem_write(runtime.BANK_BASE - base - 16, b"\xA5" * 16)
    cpu.mem_write(runtime.BANK_END - base, b"\x5A" * 16)
    def call(entry, argument=0):
        for n, reg in enumerate(canary_regs):
            cpu.reg_write(reg, 0x80062B94 if reg == r.UC_MIPS_REG_GP else 0x12340000 + n)
        cpu.reg_write(r.UC_MIPS_REG_A0, argument)
        cpu.reg_write(r.UC_MIPS_REG_SP, sp)
        cpu.reg_write(r.UC_MIPS_REG_RA, stop)
        cpu.emu_start(entry, stop, count=100_000)
        assert cpu.reg_read(r.UC_MIPS_REG_PC) == stop
        assert cpu.reg_read(r.UC_MIPS_REG_SP) == sp
        assert all(cpu.reg_read(reg) == (0x80062B94 if reg == r.UC_MIPS_REG_GP else 0x12340000 + n) for n, reg in enumerate(canary_regs))
        assert bytes(cpu.mem_read(runtime.BANK_BASE - base - 16, 16)) == b"\xA5" * 16
        assert bytes(cpu.mem_read(runtime.BANK_END - base, 16)) == b"\x5A" * 16
        return cpu.reg_read(r.UC_MIPS_REG_V0)
    assert call(entries["small_load_menu"]) == 1 and state["reads"] == 1
    assert call(entries["small_load_menu"]) == 1 and state["reads"] == 1
    assert call(entries["small_invalidate"]) == 0
    assert unpack_from("<I", bytes(cpu.mem_read(ready - base, 4)))[0] == 0
    assert call(entries["small_load_menu"]) == 1 and state["reads"] == 2
    cpu.mem_write(runtime.BANK_BASE - base, b"bad!")
    assert call(entries["small_load_menu"]) == 1 and state["reads"] == 3
    state["bad"] = True
    call(entries["small_invalidate"])
    assert call(entries["small_load_menu"]) == 0 and state["reads"] == 4
    assert unpack_from("<I", bytes(cpu.mem_read(ready - base, 4)))[0] == 0
    state["bad"] = False
    assert call(runtime.LOADER_START, 10) == 1
    assert state["menu_reads"] == 1 and state["reads"] == 5
    for site, _, _ in runtime.MENU_RETURNS:
        cpu.mem_write(ready - base, pack("<I",1))
        cpu.reg_write(r.UC_MIPS_REG_V0, 0x12345678)
        assert call(site) == 0x12345678
        assert unpack_from("<I",bytes(cpu.mem_read(ready-base,4)))[0] == 0
    cpu.hook_del(hook)

    # The actual native decoder, not merely our Python expansion, must emit
    # the same bytes for every complete description string before/after F9.
    original = kernel.archive(source_kernel)
    compacted = kernel.archive(runtime.compact_kernel_text(source_kernel)[0])
    native_cases = 0
    for name, (index, count) in kernel.TABLES.items():
        if not 9 <= index <= 16:
            continue
        before = kernel.strings(original[index].data, count)
        after = kernel.strings(compacted[index].data, count)
        if any(not row.terminated for row in before):
            assert original[index].data == compacted[index].data
            continue
        for block, rows in ((original[index].data, before), (compacted[index].data, after)):
            cpu.mem_write(0xA0000, block)
            for row in rows:
                cpu.reg_write(r.UC_MIPS_REG_A0, 0x800A0000 + row.start)
                cpu.reg_write(r.UC_MIPS_REG_A1, 0x800A0000 + row.start)
                cpu.reg_write(r.UC_MIPS_REG_SP, sp)
                cpu.reg_write(r.UC_MIPS_REG_RA, stop)
                cpu.emu_start(0x800150C0, stop, count=100_000)
                ptr = cpu.reg_read(r.UC_MIPS_REG_V0)
                assert bytes(cpu.mem_read(ptr - base, len(row.raw) + 1)) == row.raw + b"\xFF", (name, row.start)
                assert cpu.reg_read(r.UC_MIPS_REG_SP) == sp
                native_cases += 1
    return {"native_arena": verify_arena(project), "loader_bytes": len(code), "loader_entries": entries, "discs": disc_reports,
            "menu_reuse_invalidate_stale_header_failed_read_and_native_loader": "passed",
            "menu_return_invalidation_cases": len(runtime.MENU_RETURNS),
            "mock_file_reads": state["reads"], "draw_sync_before_reads": state["sync"],
            "ABI_stack_and_bank_boundaries": "passed", "native_F9_decoder_cases": native_cases,
            "bios_heap_end": 0x801EBFFC, "native_stack_unchanged": [0x801F8000, 0x80200000],
            "bank_ram": [runtime.BANK_BASE, runtime.BANK_END], "read_file_size_unsigned": runtime.BANK_BYTES,
            "writes": "source test only; no ROM/PPF/device writes"}


def verify_money(project):
    from unicorn import Uc, UC_ARCH_MIPS, UC_MODE_MIPS32, UC_MODE_LITTLE_ENDIAN
    from unicorn import mips_const as r
    from font.stage import window_sections
    from font.small_latin import encode_latin
    base, gp, sp, ot, pool = 0x80000000, 0x80062B94, 0x801FF000, 0x80095000, 0x80077DC8
    cpu = Uc(UC_ARCH_MIPS, UC_MODE_MIPS32 | UC_MODE_LITTLE_ENDIAN)
    cpu.mem_map(0, 0x200000)
    with image_path(project / "OriginalROM", 1).open("rb") as stream:
        disc = Disc(stream)
        source = disc.file(None, "SLPS_010.57")[1]
        window = disc.file("INIT", "WINDOW.BIN")[1]
    revised, report = runtime.patch_money_layout(source)
    assert runtime.patch_money_layout(revised)[0] == revised
    load, size = unpack_from("<II", revised, 0x18)
    changed = {address - load + 0x800 + n for address in report["patch_sites"] for n in range(4)}
    assert all(i in changed for i, (a, b) in enumerate(zip(source, revised)) if a != b)
    cpu.mem_write(load - base, revised[0x800:0x800 + size])
    cpu.mem_write(0x49134, encode_latin("GIL") + b"\xFF")  # test RAM only; root owns menu text encoding
    metrics = window_sections(window)[-1]
    cpu.mem_write(0xA0000, metrics)
    cpu.mem_write(0x70628, pack("<I", 0x800A0000))
    texture = window_sections(window)[0]
    start = 8 + unpack_from("<I", texture, 8)[0] + 12
    pixels = bytes(value >> shift & 15 for value in texture[start:] for shift in (0, 4))
    results = []
    for amount in (0, 7, 9, 10, 9999999, 99999999, 999999999, 0xFFFFFFFF):
        cpu.mem_write(gp - base, bytes(0x400))
        cpu.mem_write(gp + 0xB8 - base, b"\x40\x00")
        cpu.mem_write(gp + 0x2C0 - base, pack("<I", ot))
        cpu.mem_write(ot - base, pack("<I", 0xFFFFFF))
        cpu.mem_write(0x62DA4, pack("<I", pool))
        cpu.mem_write(0x9C8B0, pack("<I", amount))
        cpu.reg_write(r.UC_MIPS_REG_GP, gp)
        cpu.reg_write(r.UC_MIPS_REG_SP, sp)
        cpu.reg_write(r.UC_MIPS_REG_S0, 7)
        cpu.reg_write(r.UC_MIPS_REG_S1, 0x80049128)
        cpu.reg_write(r.UC_MIPS_REG_S3, sp + 0x30)
        cpu.reg_write(r.UC_MIPS_REG_S4, 278)
        cpu.emu_start(0x80024480, 0x800244F4, count=100_000)
        end = unpack_from("<I", bytes(cpu.mem_read(0x62DA4, 4)))[0]
        pointer, groups, digits = pool, {172: set(), 180: set(), 188: set()}, []
        while pointer < end:
            tag, command = unpack_from("<II", bytes(cpu.mem_read(pointer - base, 8)))
            opcode, words = command >> 24, tag >> 24
            if opcode in (0x65, 0x75):
                x, y = unpack_from("<hh", bytes(cpu.mem_read(pointer - base + 8, 4)))
                uv = unpack_from("<I", bytes(cpu.mem_read(pointer - base + 12, 4)))[0]
                u, v = uv & 255, uv >> 8 & 255
                width, height = (8, 8) if opcode == 0x75 else unpack_from("<HH", bytes(cpu.mem_read(pointer - base + 16, 4)))
                assert y in groups and (width, height) in ((7, 8), (8, 8))
                assert 278 <= x and x + width <= 364 and 164 <= y and y + height <= 200
                for dy in range(height):
                    for dx in range(width):
                        if pixels[(v + dy) * 256 + u + dx]:
                            groups[y].add((x + dx, y + dy))
                if y == 188:
                    assert (width, height) == (7, 8)
                    digits.append((x, y, width, height))
            pointer += (words + 1) * 4
        assert groups[172] and groups[180] and groups[188]
        assert not (groups[172] & groups[180] or groups[172] & groups[188] or groups[180] & groups[188])
        assert len(digits) == len(str(amount)), (amount, digits)
        if amount == 0xFFFFFFFF:
            assert len(digits) == 10 and min(x for x, y, w, h in digits) == 289
            assert max(x + w for x, y, w, h in digits) == 359
        results.append({"amount": amount, "digits": len(digits), "visible_pixel_overlap": 0,
                        "digit_left": min(x for x, y, w, h in digits),
                        "digit_right": max(x + w for x, y, w, h in digits)})
    return report | {"native_sdk_cases": results, "all_10_uint32_digits_inside_original_frame": True,
                     "original_frame_party_and_region_geometry_unchanged": True,
                     "roms_ppfs_human_text_written": False}


def verify_arena(project):
    """Execute original CRT/field invalidation/WORLD pool rebuild at new bounds."""
    import gzip
    from unicorn import Uc, UC_ARCH_MIPS, UC_MODE_MIPS32, UC_MODE_LITTLE_ENDIAN, UC_HOOK_CODE
    from unicorn import mips_const as r
    base, stop = 0x80000000, 0x80008000
    with image_path(project / "OriginalROM-JP", 1).open("rb") as stream:
        disc = Disc(stream)
        exe = disc.file(None, "SLPS_010.57")[1]
        world = gzip.decompress(disc.file("WORLD", "WORLD.BIN")[1][8:])
        field = gzip.decompress(disc.file("FIELD", "FIELD.BIN")[1][8:])
    load, size = unpack_from("<II", exe, 0x18)
    cpu = Uc(UC_ARCH_MIPS, UC_MODE_MIPS32 | UC_MODE_LITTLE_ENDIAN)
    cpu.mem_map(0, 0x200000)
    from font import name_runtime
    revised, reservation = runtime.patch_executable(exe, {"small_loader_complete": 0x80064000,
                                                           "small_invalidate_return": 0x80064020})
    cpu.mem_write(load - base, revised[0x800:0x800 + size])
    heap_args = []
    def heap(current, pc, size, user):
        if pc == 0x800427C8:
            heap_args.append((current.reg_read(r.UC_MIPS_REG_A0), current.reg_read(r.UC_MIPS_REG_A1)))
            current.reg_write(r.UC_MIPS_REG_PC, current.reg_read(r.UC_MIPS_REG_RA))
    hook = cpu.hook_add(UC_HOOK_CODE, heap)
    cpu.emu_start(runtime.CRT_START, runtime.CRT_END, count=1_000_000)
    cpu.hook_del(hook)
    overflow_end = name_runtime.OVERFLOW_CACHE_RAM + name_runtime.OVERFLOW_CACHE_BYTES
    assert heap_args == [(reservation["bios_init_heap_start"], reservation["bios_init_heap_size"])]
    assert reservation["name_cache_ram"] == [0x8009F4E8, overflow_end]
    assert overflow_end <= heap_args[0][0] < 0x800A0000
    heap_end = sum(heap_args[0])
    assert heap_end == 0x801EBFFC < runtime.BANK_BASE
    assert cpu.reg_read(r.UC_MIPS_REG_SP) == 0x80200000
    assert runtime.BANK_END == 0x801F6800 < 0x801F8000

    overflow = name_runtime.OVERFLOW_CACHE_RAM
    glyph_canary = b"\x79" * name_runtime.OVERFLOW_CACHE_BYTES
    cpu.mem_write(overflow - base, glyph_canary)
    cpu.mem_write(0xA0000, world)
    cpu.mem_write(0xCC534, pack("<I", 0x801BD800))
    cpu.mem_write(0xD05A8, pack("<I", 0x801DE000))
    cpu.mem_write(runtime.BANK_BASE - base, b"\xA5" * runtime.BANK_BYTES)
    def gpu_helpers(current, pc, size, user):
        if pc in (0x800448A0, 0x800AE488):
            current.reg_write(r.UC_MIPS_REG_PC, current.reg_read(r.UC_MIPS_REG_RA))
    hook = cpu.hook_add(UC_HOOK_CODE, gpu_helpers)
    cpu.reg_write(r.UC_MIPS_REG_SP, 0x801FF000)
    cpu.reg_write(r.UC_MIPS_REG_RA, stop)
    cpu.emu_start(0x800A12AC, stop, count=100_000)
    cpu.hook_del(hook)
    inside, total = 0, 0
    for start in (0x801BD800, 0x801DE000):
        for n in range(0xD00):
            at = start + n * 40
            assert bytes(cpu.mem_read(at - base + 3, 1)) == b"\x09"
            assert bytes(cpu.mem_read(at - base + 7, 1)) == b"\x34"
            total += 1
            inside += int(runtime.BANK_BASE <= at and at + 8 <= runtime.BANK_END)
    assert inside == 1075 and total == 6656
    assert bytes(cpu.mem_read(overflow - base, len(glyph_canary))) == glyph_canary

    # Native field StopFieldMapPreload discards both active and completed
    # preload registrations before every menu path (field_loop.c).
    cpu.mem_write(0xA0000, field)
    aborts = []
    def abort(current, pc, size, user):
        if pc == 0x80033FFC:
            aborts.append(pc)
            current.reg_write(r.UC_MIPS_REG_PC, current.reg_read(r.UC_MIPS_REG_RA))
    hook = cpu.hook_add(UC_HOOK_CODE, abort)
    for flag in (0, 1, 2):
        previous = len(aborts)
        cpu.mem_write(0x95C3C, pack("<h", flag))
        cpu.mem_write(0x718C4, pack("<h", 123))
        cpu.reg_write(r.UC_MIPS_REG_SP, 0x801FF000)
        cpu.reg_write(r.UC_MIPS_REG_RA, stop)
        cpu.emu_start(0x800A07EC, stop, count=1000)
        assert bytes(cpu.mem_read(0x95C3C, 2)) == b"\0\0"
        assert bytes(cpu.mem_read(0x718C4, 2)) == b"\0\0"
        assert len(aborts) - previous == int(flag == 1)
    cpu.hook_del(hook)
    assert bytes(cpu.mem_read(overflow - base, len(glyph_canary))) == glyph_canary
    return {"native_InitHeap_arguments": heap_args[0], "bios_heap_end": heap_end, "name_cache_ram": reservation["name_cache_ram"],
            "bank_ram": [runtime.BANK_BASE, runtime.BANK_END], "stack_bottom_gap": 0x801F8000 - runtime.BANK_END,
            "native_WORLD_reinitialized_GT3_headers": total, "headers_inside_new_bank": inside,
            "native_FIELD_preload_invalidation_cases": 3, "overflow_preserved_in_tested_field_world_paths": True,
            "lifetime": "menu only; public menu returns invalidate ready before the original mode resumes"}
