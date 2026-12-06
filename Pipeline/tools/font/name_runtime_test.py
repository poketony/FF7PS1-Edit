"""Deterministic name-cache CPU checks; no emulator UI, game saves or disc writes."""

from struct import pack, unpack_from

from common.disc import Disc, image_path
from font import name_runtime as name
from font.disc_bank import JP_LZS_ADDRESS
from font.psx_pages import dialogue_source, read_glyph_source
from text.field_edits import native_codes


def verify(project, charset=None):
    from unicorn import Uc, UC_ARCH_MIPS, UC_MODE_MIPS32, UC_MODE_LITTLE_ENDIAN, UC_HOOK_CODE
    from unicorn.mips_const import (
        UC_MIPS_REG_A0, UC_MIPS_REG_A1, UC_MIPS_REG_A2, UC_MIPS_REG_A3,
        UC_MIPS_REG_V0, UC_MIPS_REG_V1, UC_MIPS_REG_RA, UC_MIPS_REG_PC,
        UC_MIPS_REG_SP, UC_MIPS_REG_GP, UC_MIPS_REG_S0, UC_MIPS_REG_S1,
        UC_MIPS_REG_S2, UC_MIPS_REG_S3, UC_MIPS_REG_S4, UC_MIPS_REG_S5,
        UC_MIPS_REG_S6, UC_MIPS_REG_S7, UC_MIPS_REG_FP,
    )
    with image_path(project / "OriginalROM", 1).open("rb") as stream:
        disc = Disc(stream)
        window = disc.file("INIT", "WINDOW.BIN")[1]
        original_kernel = disc.file("INIT", "KERNEL.BIN")[1]
    with image_path(project / "OriginalROM-JP", 1).open("rb") as stream:
        disc = Disc(stream)
        japanese = disc.file("INIT", "WINDOW.BIN")[1]
        executable = disc.file(None, "SLPS_010.57")[1]
    if charset is None:
        codes, _ = native_codes(window, japanese, read_glyph_source(dialogue_source(project / "Pipeline")))
        charset = name.build_charset(codes, dialogue_source(project / "Pipeline"), japanese)
    assert len(charset.rare) == name.RARE_COUNT
    assert len(charset.records) == name.GLYPH_COUNT * 37
    for ordinal in range(name.GLYPH_COUNT):
        assert name.decode_rare(name.encode_rare(ordinal)) == ordinal
    assert all(name.decode_rare(raw) is None for raw in (b"", b"\xf8\x0f\0", b"\xf8\x10\xe7", b"\xf8\x15\x1e"))
    assert name.name_ordinals(name.encode_rare(0) + name.encode_rare(1179)) == [0, 1179]
    assert name.name_ordinals(b"\xfa\xf8" + name.encode_rare(3)) == [3]
    assert name.name_ordinals(b"1234" + name.encode_rare(4)) == []

    base, stop, sp, bank_lba = 0x80000000, 0x80082000, 0x801FF000, 350056
    address = 0x80063704
    runtime, meta = name.runtime_bytes(address, bank_lba)
    bank = name.packed_bank(charset)
    sectors = [bank[at:at + 2048] for at in range(0, len(bank), 2048)]
    cpu = Uc(UC_ARCH_MIPS, UC_MODE_MIPS32 | UC_MODE_LITTLE_ENDIAN)
    cpu.mem_map(0, 0x200000)
    load, size = unpack_from("<II", executable, 0x18)
    cpu.mem_write(load - base, executable[0x800:0x800 + size])
    cpu.mem_write(address - base, runtime)
    blob = 0x80100000
    cpu.mem_write(blob - base, charset.records)
    cd_calls, corrupt = [], [False]

    def external(current, pc, size, user):
        if pc == name.CD_LOAD_FILE:
            lba = current.reg_read(UC_MIPS_REG_A0)
            count = current.reg_read(UC_MIPS_REG_A1)
            target = current.reg_read(UC_MIPS_REG_A2)
            assert count == 2048 and current.reg_read(UC_MIPS_REG_A3) == 0
            assert bank_lba <= lba < bank_lba + len(sectors)
            cd_calls.append(lba)
            sector = bytes(2048) if corrupt[0] else sectors[lba - bank_lba]
            current.mem_write(target - base, sector)
            current.reg_write(UC_MIPS_REG_V0, 0x76543210)
            current.reg_write(UC_MIPS_REG_PC, current.reg_read(UC_MIPS_REG_RA))

    cpu.hook_add(UC_HOOK_CODE, external)
    saved = (UC_MIPS_REG_S0, UC_MIPS_REG_S1, UC_MIPS_REG_S2, UC_MIPS_REG_S3,
             UC_MIPS_REG_S4, UC_MIPS_REG_S5, UC_MIPS_REG_S6, UC_MIPS_REG_S7,
             UC_MIPS_REG_FP, UC_MIPS_REG_GP)
    all_names = [first + i * stride for first, count, stride in name.NAME_RANGES for i in range(count)]

    def install_names(values):
        for target, value in zip(all_names, list(values) + [b""] * len(all_names)):
            assert len(value) <= name.NAME_BYTES
            cpu.mem_write(target - base, (value + b"\xff").ljust(7, b"\xff"))

    def run(entry, argument=0, second=0):
        for i, register in enumerate(saved):
            cpu.reg_write(register, 0x12345000 + i)
        cpu.reg_write(UC_MIPS_REG_A0, argument)
        cpu.reg_write(UC_MIPS_REG_A1, second)
        cpu.reg_write(UC_MIPS_REG_RA, stop)
        cpu.reg_write(UC_MIPS_REG_SP, sp)
        cpu.emu_start(meta.get(entry, entry), stop, count=1_000_000)
        assert cpu.reg_read(UC_MIPS_REG_PC) == stop, entry
        assert cpu.reg_read(UC_MIPS_REG_SP) == sp, entry
        assert all(cpu.reg_read(register) == 0x12345000 + i for i, register in enumerate(saved)), entry
        return cpu.reg_read(UC_MIPS_REG_V0), cpu.reg_read(UC_MIPS_REG_V1)

    # Before preload and on an uncached miss, lookup must not read the CD.
    assert run("lookup", 0) == (0, 0)
    assert not cd_calls
    total = 0
    for first in range(0, name.GLYPH_COUNT, 32):
        ordinals = list(range(first, min(first + 32, name.GLYPH_COUNT)))
        fields = [b"".join(name.encode_rare(i) for i in ordinals[at:at + 2])
                  for at in range(0, len(ordinals), 2)]
        install_names(fields)
        assert run("rebuild_blob", blob)[0] == len(set(ordinals + list(name.STATIC_MENU_ORDINALS)))
        for slot, ordinal in enumerate(ordinals):
            pointer, width = run("lookup", ordinal)
            assert pointer == meta["records"] + slot * name.CACHE_STRIDE
            assert bytes(cpu.mem_read(pointer - base, 37)) == charset.records[ordinal * 37:(ordinal + 1) * 37]
            assert width == charset.records[ordinal * 37 + 36]
            total += 1
    assert not cd_calls

    install_names([name.encode_rare(2) * 2, b"\xfa\x10" + name.encode_rare(230), name.encode_rare(1179)])
    assert run("rebuild_blob", blob)[0] == 3 + len(name.STATIC_MENU_ORDINALS)
    assert run("lookup", 1) == (0, 0)
    assert name.name_ordinals(b"\xfa\x10" + name.encode_rare(230)) == [230]
    # Check all 32 slots, including the two rare syllables in race temporary name.
    wanted = [0, 127, 128, 230, 231, 255, 256, 511, 512, 1023, 1024, 1179, *range(name.RARE_COUNT, name.GLYPH_COUNT)]
    wanted += list(range(800, 800 + 32 - len(wanted)))
    install_names([name.encode_rare(wanted[i]) + name.encode_rare(wanted[i + 1]) for i in range(0, 32, 2)])
    floor = sp - meta["preload_stack_bytes"] - 64  # collect uses a nested 64-byte frame
    cpu.mem_write(floor - base - 16, b"\xa5" * 16)
    cpu.mem_write(sp - base, b"\x5a" * 16)
    assert run("preload_cd")[0] == 1
    assert bytes(cpu.mem_read(floor - base - 16, 16)) == b"\xa5" * 16
    assert bytes(cpu.mem_read(sp - base, 16)) == b"\x5a" * 16
    assert len(cd_calls) > 0
    for ordinal in wanted:
        pointer, width = run("lookup", ordinal)
        assert bytes(cpu.mem_read(pointer - base, 37)) == charset.records[ordinal * 37:(ordinal + 1) * 37]
        assert width == charset.records[ordinal * 37 + 36]
    previous_reads = len(cd_calls)
    assert run("lookup", 333) == (0, 0)
    assert len(cd_calls) == previous_reads
    assert run("preload_cd")[0] == 1
    assert len(cd_calls) == previous_reads
    refill_cases = []
    variants = (("order", [wanted[1], wanted[0], *wanted[2:]]),
                ("delete", wanted[:-1]), ("add", wanted),
                ("replace", [333, *wanted[1:]]), ("restore", wanted))
    for label, selected in variants:
        install_names([b"".join(name.encode_rare(i) for i in selected[at:at + 2])
                       for at in range(0, len(selected), 2)])
        before = len(cd_calls)
        assert run("preload_cd")[0] == 1
        assert len(cd_calls) > before, label
        refill_cases.append(label)
    cpu.mem_write(meta["header"] + 4 - base, pack("<I", 2))  # Only ready == 1 is reusable.
    before = len(cd_calls)
    assert run("preload_cd")[0] == 1 and len(cd_calls) > before
    corrupt[0] = True
    cpu.mem_write(meta["header"] + 4 - base, bytes(4))
    assert run("preload_cd")[0] == 0
    assert run("lookup", wanted[0]) == (0, 0)
    assert cpu.reg_read(UC_MIPS_REG_SP) == sp
    corrupt[0] = False
    before = len(cd_calls)
    assert run("preload_cd")[0] == 1 and len(cd_calls) > before
    assert run("lookup", wanted[0])[0] != 0

    # Every parser update remains atomic even at a six-byte field boundary.
    install_names([b"1234\xf8\x10", b"\xff" + name.encode_rare(9), name.encode_rare(7) + b"\xff"])
    assert run("collect")[0] == 1 + len(name.STATIC_MENU_ORDINALS)
    assert unpack_from("<H", bytes(cpu.mem_read(meta["ordinals"] - base, 2)))[0] == 7
    for raw in (b"\xf8\x10\xe7", b"\xf8\x0f\0", b"\xf8\x15\x1e"):
        install_names([raw])
        assert run("collect")[0] == len(name.STATIC_MENU_ORDINALS)
    # A chosen name is expanded first, then scanned again by the original F9
    # decoder. Printable base231 suffixes must survive both native passes.
    battle_source, battle_output = 0x80084000, 0x80085000
    cpu.mem_write(battle_source - base, b"\xea\0\0\xff" + bytes(256))
    for i in range(9):
        cpu.mem_write(0x8009BD88 + i * 0x84 - base, bytes((i,)))
    battle_cases = 0
    for ordinal in range(name.GLYPH_COUNT):
        encoded = name.encode_rare(ordinal)
        for value in (encoded, encoded + encoded, b"!" + encoded, encoded + b"!"):
            cpu.mem_write(0x8009BD98 - base, (value + b"\xff").ljust(12, b"\0"))
            assert run(0x80014E50, battle_output, battle_source)[0] == battle_output
            pointer, _ = run(0x800150C0, battle_output, battle_source)
            assert pointer == 0x800633F4
            assert bytes(cpu.mem_read(pointer - base, len(value) + 1)) == value + b"\xff"
            battle_cases += 1
    five_pairs = bytes.fromhex("FA10FB10FC10FD10FE10") + b"\xff"
    party = 0x8009BD98 - base
    cpu.mem_write(party, five_pairs + b"\xA5\x5A")
    assert run(0x80014E50, battle_output, battle_source)[0] == battle_output
    pointer, _ = run(0x800150C0, battle_output, battle_source)
    assert bytes(cpu.mem_read(pointer - base, len(five_pairs))) == five_pairs
    assert bytes(cpu.mem_read(party + 11, 2)) == b"\xA5\x5A"
    return {"battle_five_two_byte_glyphs": True,
            "extended_encoding_roundtrips": name.GLYPH_COUNT, "native_battle_roundtrips": battle_cases,
            "native_cache_records_checked": total,
            "maximum_live_name_slots": len(wanted), "fixed_menu_glyphs": len(name.STATIC_MENU_ORDINALS), "native_lzss_cd_reads": previous_reads,
            "runtime_bytes": len(runtime), "renderer_reads_cd": False,
            "stack_and_abi_preserved": True, "bad_sector_keeps_cache_unready": True, "cache_reuse_unchanged_CD_reads": 0,
            "cache_refill_variants": refill_cases, "unready_and_error_recovery_refill": True,
            "kernel_source_bytes": len(original_kernel)}
