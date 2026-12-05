"""CPU regression: battle glyph preload must not consume save-preview cache slots."""
from pathlib import Path
from struct import pack, unpack_from
from common.disc import Disc, image_path
from font import name_runtime as name
from font.psx_pages import dialogue_source, read_glyph_source
from text import field_edits, scene, kernel


def verify(project):
    from unicorn import Uc, UC_ARCH_MIPS, UC_MODE_MIPS32, UC_MODE_LITTLE_ENDIAN
    from unicorn.mips_const import UC_MIPS_REG_RA, UC_MIPS_REG_SP, UC_MIPS_REG_V0, UC_MIPS_REG_PC, UC_MIPS_REG_A0
    font = read_glyph_source(dialogue_source(project / "Pipeline"))
    with image_path(project / "OriginalROM", 1).open("rb") as k, image_path(project / "OriginalROM-JP", 1).open("rb") as j:
        ko, jp = Disc(k), Disc(j)
        native, _ = field_edits.native_codes(ko.file("INIT", "WINDOW.BIN")[1], jp.file("INIT", "WINDOW.BIN")[1], font)
        charset = name.build_charset(native, dialogue_source(project / "Pipeline"), jp.file("INIT", "WINDOW.BIN")[1])
        plans = scene.load_manifest(project / "Pipeline/편집할 파일/BATTLE/SCENE.BIN.json")
        asset, _ = scene.edit_asset(project, 1, ko, font, plans[1])
        kernel_plan = kernel.load_manifest(project / "Pipeline/편집할 파일/INIT/KERNEL.BIN.json")
        kernel_asset = kernel.edit_asset(project, 1, ko, font, kernel_plan[1], defaults=True)
    ordinals = tuple(sorted(set(scene.extended_ordinals(asset[2])) | set(kernel.extended_ordinals(kernel_asset[2]))))
    base, address, stop, sp = 0x80000000, 0x80063704, 0x80082000, 0x801FF000
    scratch = bytes(range(72))
    code, metadata = name.runtime_bytes(address, 0, stock_tile=scratch, scalar_ordinals=ordinals)
    cpu = Uc(UC_ARCH_MIPS, UC_MODE_MIPS32 | UC_MODE_LITTLE_ENDIAN)
    cpu.mem_map(0, 0x200000)
    cpu.mem_write(address - base, code)
    blob = 0x80100000
    cpu.mem_write(blob - base, charset.records)
    free = iter(i for i in range(100, 400) if i not in ordinals)
    saved = []
    for first, count, stride in name.NAME_RANGES:
        for index in range(count):
            length = 3 if stride == 0x84 else 2
            selected = tuple(next(free) for _ in range(length))
            saved.extend(selected)
            raw = b"".join(name.encode_rare(i) for i in selected)
            cpu.mem_write(first + index * stride - base, raw + (b"\xff" if stride == 0x84 else b""))

    def collect():
        cpu.reg_write(UC_MIPS_REG_A0, blob)
        cpu.reg_write(UC_MIPS_REG_SP, sp)
        cpu.reg_write(UC_MIPS_REG_RA, stop)
        cpu.emu_start(metadata["rebuild_blob"], stop, count=2_000_000)
        assert cpu.reg_read(UC_MIPS_REG_PC) == stop and cpu.reg_read(UC_MIPS_REG_SP) == sp
        count = unpack_from("<I", bytes(cpu.mem_read(address - base, 4)))[0]
        actual = unpack_from(f"<{count}H", bytes(cpu.mem_read(metadata["ordinals"] - base, count * 2)))
        for slot, ordinal in enumerate(actual):
            raw = bytes(cpu.mem_read(metadata["records"] - base + slot * 37, 37))
            assert raw == charset.records[ordinal * 37:(ordinal + 1) * 37]
        assert bytes(cpu.mem_read(metadata["tile72"] - base, len(scratch))) == scratch
        if actual:
            cpu.reg_write(UC_MIPS_REG_A0, actual[-1])
            cpu.reg_write(UC_MIPS_REG_RA, stop)
            cpu.emu_start(metadata["lookup"], stop, count=100_000)
            assert cpu.reg_read(UC_MIPS_REG_PC) == stop
            assert cpu.reg_read(UC_MIPS_REG_V0) == metadata["records"] + (count - 1) * name.CACHE_STRIDE
        return set(actual)

    expected = set(saved) | set(ordinals) | set(name.STATIC_MENU_ORDINALS)
    actual = collect()
    assert actual == expected and len(actual) <= name.CACHE_SLOTS
    normal_count = len(actual)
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
    assert actual == expected and len(actual) == 62
    assert not actual & (set(ordinals) - set(name.STATIC_MENU_ORDINALS))
    wave = name.decode_rare(charset.codes["~"])
    assert charset.records[wave * 37 + 36] == 6
    return {"battle_extended_ordinals": list(ordinals), "normal_cache_peak": normal_count,
            "save_preview_peak": len(actual), "cache_capacity": name.CACHE_SLOTS, "halfwidth_wave_advance": 6,
            "old_saved_ordinals_preserved": True, "save_preview_excludes_battle_preload": True}
