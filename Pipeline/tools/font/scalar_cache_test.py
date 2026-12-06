"""CPU regression: battle glyph preload must not consume save-preview cache slots."""
from pathlib import Path
from struct import pack, unpack_from
from common.disc import Disc, image_path
from font import name_runtime as name
from font.psx_pages import dialogue_source, read_glyph_source
from text import field_edits, scene, kernel


def verify(project):
    from unicorn import Uc, UC_ARCH_MIPS, UC_MODE_MIPS32, UC_MODE_LITTLE_ENDIAN, UC_HOOK_CODE
    from unicorn.mips_const import (UC_MIPS_REG_RA, UC_MIPS_REG_SP, UC_MIPS_REG_V0, UC_MIPS_REG_PC,
                                    UC_MIPS_REG_A0, UC_MIPS_REG_A1, UC_MIPS_REG_A2)
    font = read_glyph_source(dialogue_source(project / "Pipeline"))
    with image_path(project / "OriginalROM", 1).open("rb") as k, image_path(project / "OriginalROM-JP", 1).open("rb") as j:
        ko, jp = Disc(k), Disc(j)
        native, _ = field_edits.native_codes(ko.file("INIT", "WINDOW.BIN")[1], jp.file("INIT", "WINDOW.BIN")[1], font)
        charset = name.build_charset(native, dialogue_source(project / "Pipeline"), jp.file("INIT", "WINDOW.BIN")[1])
        executable = jp.file(None, "SLPS_010.57")[1]
        plans = scene.load_manifest(project / "Pipeline/편집할 파일/BATTLE/SCENE.BIN.json")
        asset, _ = scene.edit_asset(project, 1, ko, font, plans[1])
        kernel_plan = kernel.load_manifest(project / "Pipeline/편집할 파일/INIT/KERNEL.BIN.json")
        kernel_asset = kernel.edit_asset(project, 1, ko, font, kernel_plan[1], defaults=True)
    ordinals = tuple(sorted(set(scene.extended_ordinals(asset[2])) | set(kernel.extended_ordinals(kernel_asset[2]))))
    base, address, stop, sp = 0x80000000, 0x80063704, 0x80082000, 0x801FF000
    scratch = bytes(range(72))
    bank_lba = 350056
    code, metadata = name.runtime_bytes(address, bank_lba, stock_tile=scratch, scalar_ordinals=ordinals)
    cpu = Uc(UC_ARCH_MIPS, UC_MODE_MIPS32 | UC_MODE_LITTLE_ENDIAN)
    cpu.mem_map(0, 0x200000)
    load, size = unpack_from("<II", executable, 0x18)
    cpu.mem_write(load - base, executable[0x800:0x800 + size])
    cpu.mem_write(address - base, code)
    bank = name.packed_bank(charset)
    cd_reads = []

    def read_sector(current, pc, size, _):
        sector = current.reg_read(UC_MIPS_REG_A0) - bank_lba
        assert 0 <= sector < len(bank) // 2048 and current.reg_read(UC_MIPS_REG_A1) == 2048
        target = current.reg_read(UC_MIPS_REG_A2)
        current.mem_write(target - base, bank[sector * 2048:(sector + 1) * 2048])
        cd_reads.append(sector)
        current.reg_write(UC_MIPS_REG_PC, current.reg_read(UC_MIPS_REG_RA))

    cpu.hook_add(UC_HOOK_CODE, read_sector, begin=name.CD_LOAD_FILE, end=name.CD_LOAD_FILE)
    blob = 0x80100000
    cpu.mem_write(blob - base, charset.records)
    free = iter(i for i in range(100, 400) if i not in ordinals and i not in name.STATIC_MENU_ORDINALS)
    saved = []
    for first, count, stride in name.NAME_RANGES:
        for index in range(count):
            length = 3 if stride == 0x84 else 2
            selected = tuple(next(free) for _ in range(length))
            saved.extend(selected)
            raw = b"".join(name.encode_rare(i) for i in selected)
            cpu.mem_write(first + index * stride - base, raw + (b"\xff" if stride == 0x84 else b""))

    external = metadata["overflow_cache_ram"]
    external_end = external + metadata["overflow_cache_bytes"]
    cpu.mem_write(external - base - 16, b"\xA5" * 16)
    cpu.mem_write(external_end - base, b"\x5A" * 16)
    draw_guard = bytes(cpu.mem_read(metadata["draw"] - base, 16))

    def record_address(slot):
        if slot < metadata["resident_cache_slots"]:
            return metadata["records"] + slot * name.CACHE_STRIDE
        return external + (slot - metadata["resident_cache_slots"]) * name.CACHE_STRIDE

    def collect(entry="rebuild_blob"):
        cpu.reg_write(UC_MIPS_REG_A0, blob)
        cpu.reg_write(UC_MIPS_REG_SP, sp)
        cpu.reg_write(UC_MIPS_REG_RA, stop)
        cpu.emu_start(metadata[entry], stop, count=2_000_000)
        assert cpu.reg_read(UC_MIPS_REG_PC) == stop and cpu.reg_read(UC_MIPS_REG_SP) == sp
        count = unpack_from("<I", bytes(cpu.mem_read(address - base, 4)))[0]
        actual = unpack_from(f"<{count}H", bytes(cpu.mem_read(metadata["ordinals"] - base, count * 2)))
        for slot, ordinal in enumerate(actual):
            raw = bytes(cpu.mem_read(record_address(slot) - base, name.CACHE_STRIDE))
            assert raw == charset.records[ordinal * 37:(ordinal + 1) * 37]
        assert bytes(cpu.mem_read(metadata["tile72"] - base, len(scratch))) == scratch
        assert bytes(cpu.mem_read(external - base - 16, 16)) == b"\xA5" * 16
        assert bytes(cpu.mem_read(external_end - base, 16)) == b"\x5A" * 16
        assert bytes(cpu.mem_read(metadata["draw"] - base, 16)) == draw_guard
        boundary = metadata["resident_cache_slots"]
        for slot in sorted({0, boundary - 1, boundary, count - 1} & set(range(count))):
            cpu.reg_write(UC_MIPS_REG_A0, actual[slot])
            cpu.reg_write(UC_MIPS_REG_RA, stop)
            cpu.emu_start(metadata["lookup"], stop, count=100_000)
            assert cpu.reg_read(UC_MIPS_REG_PC) == stop
            assert cpu.reg_read(UC_MIPS_REG_V0) == record_address(slot)
        return set(actual)

    expected = set(saved) | set(ordinals) | set(name.STATIC_MENU_ORDINALS)
    actual = collect()
    assert actual == expected and len(actual) <= name.CACHE_SLOTS
    normal_count = len(actual)
    cpu.mem_write(address + 4 - base, bytes(4))
    assert collect("preload_cd") == expected and cd_reads
    previous_reads = len(cd_reads)
    assert collect("preload_cd") == expected and len(cd_reads) == previous_reads
    # Fifteen legacy leaders and their place labels need all sixty rare IDs.
    leaders, places = 0x80180000, 0x80190000
    preview_ids = [i for i in range(400, 700) if i not in ordinals][:60]
    for index in range(15):
        for target, offset in ((leaders, 0), (places, 30)):
            raw = name.encode_rare(preview_ids[offset + index * 2]) + name.encode_rare(preview_ids[offset + index * 2 + 1]) + b"\xff"
            cpu.mem_write(target + index * 0x54 - base, raw)
    for key, pointer in (("preview_range", leaders), ("preview_place_range", places)):
        cpu.mem_write(metadata[key] - base, pack("<I", pointer))
        cpu.mem_write(metadata[key] + 12 - base, pack("<I", 0x7FFF))
    actual = collect()
    expected = set(preview_ids) | set(name.STATIC_MENU_ORDINALS)
    assert actual == expected and len(actual) == 60 + len(name.STATIC_MENU_ORDINALS)
    assert not actual & (set(ordinals) - set(name.STATIC_MENU_ORDINALS))
    legacy_preview_count = len(actual)
    long_ids = [i for i in range(700, 1000) if i not in ordinals and i not in name.STATIC_MENU_ORDINALS][:75]
    for index in range(15):
        for target, length, at in ((leaders, 3, index * 3), (places, 2, 45 + index * 2)):
            raw = b"".join(name.encode_rare(i) for i in long_ids[at:at + length]) + b"\xff"
            cpu.mem_write(target + index * 0x54 - base, raw)
    long_preview = collect("preload_cd")
    assert long_preview == set(long_ids) | set(name.STATIC_MENU_ORDINALS)
    assert len(long_preview) == 75 + len(name.STATIC_MENU_ORDINALS) <= name.CACHE_SLOTS
    wave = name.decode_rare(charset.codes["~"])
    assert charset.records[wave * 37 + 36] == 6
    return {"battle_extended_ordinals": list(ordinals), "normal_cache_peak": normal_count,
            "legacy_save_preview_peak": legacy_preview_count, "maximum_save_preview_peak": len(long_preview),
            "cache_capacity": name.CACHE_SLOTS, "halfwidth_wave_advance": 6,
            "old_saved_ordinals_preserved": True, "overflow_canaries_preserved": True, "native_full_cache_cd_reads": previous_reads, "save_preview_excludes_battle_preload": True}
