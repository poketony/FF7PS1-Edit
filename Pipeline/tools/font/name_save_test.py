"""Native memory-card read/preview checks using RAM mocks only."""

from struct import pack, unpack_from

from common.disc import Disc, image_path
from font import name_runtime as name, name_save
from font.psx_pages import dialogue_source, read_glyph_source
from text.field_edits import native_codes


def verify(project):
    from unicorn import Uc, UC_ARCH_MIPS, UC_MODE_MIPS32, UC_MODE_LITTLE_ENDIAN, UC_HOOK_CODE, UC_HOOK_MEM_READ
    from unicorn.mips_const import (
        UC_MIPS_REG_A0, UC_MIPS_REG_A1, UC_MIPS_REG_A2, UC_MIPS_REG_A3,
        UC_MIPS_REG_V0, UC_MIPS_REG_RA, UC_MIPS_REG_PC, UC_MIPS_REG_SP, UC_MIPS_REG_GP,
        UC_MIPS_REG_S0, UC_MIPS_REG_S1, UC_MIPS_REG_S2, UC_MIPS_REG_S3,
        UC_MIPS_REG_S4, UC_MIPS_REG_S5, UC_MIPS_REG_S6, UC_MIPS_REG_S7, UC_MIPS_REG_FP,
    )
    with image_path(project / "OriginalROM", 1).open("rb") as stream:
        disc = Disc(stream)
        executable = disc.file(None, "SLPS_010.57")[1]
        source_menu = disc.file("MENU", "SAVEMENU.MNU")[1]
        window = disc.file("INIT", "WINDOW.BIN")[1]
    with image_path(project / "OriginalROM-JP", 1).open("rb") as stream:
        japanese_disc = Disc(stream)
        japanese = japanese_disc.file("INIT", "WINDOW.BIN")[1]
        from text import review
        map_entries, variable_entries, variable_max = 0, 0, 0
        for filename, (lba, length) in japanese_disc.directory(*japanese_disc.root["FIELD"]).items():
            if not filename.endswith(".DAT"):
                continue
            try:
                strings, refs, warning = review.field_data(japanese_disc.read(lba, length))
            except (ValueError, IndexError, KeyError):
                continue
            for index, events in refs.items():
                if not any(event["opcode"] == "mpnam" for event in events):
                    continue
                map_entries += 1
                tokens = strings[index]
                variables = sum(not glyph and 0xEA <= raw[0] <= 0xF5 for raw, glyph in tokens) if tokens else 0
                variable_entries += int(variables > 0)
                variable_max = max(variable_max, variables)
        assert (map_entries, variable_entries, variable_max) == (634, 13, 1)
    font = dialogue_source(project / "Pipeline")
    codes, _ = native_codes(window, japanese, read_glyph_source(font))
    charset = name.build_charset(codes, font, japanese)
    runtime, metadata = name.runtime_bytes(0x80063704, 317797)
    menu, report = name_save.patch_menu(source_menu, metadata)
    assert name_save.patch_menu(menu, metadata)[0] == menu
    assert len(menu) == len(source_menu)
    assert menu[0x2030:0x2D04] == source_menu[0x2030:0x2D04]  # SaveWork load/write/serializer code unchanged.
    assert len(runtime) <= name.KERNEL_CAPACITY - 16598
    sectors_raw = name.packed_bank(charset)
    sectors = [sectors_raw[i:i + 2048] for i in range(0, len(sectors_raw), 2048)]
    base, stop, sp = 0x80000000, 0x80082000, 0x801FF000
    cpu = Uc(UC_ARCH_MIPS, UC_MODE_MIPS32 | UC_MODE_LITTLE_ENDIAN)
    cpu.mem_map(0, 0x200000)
    load, size = unpack_from("<II", executable, 0x18)
    cpu.mem_write(load - base, executable[0x800:0x800 + size])
    cpu.mem_write(0x1D0000, menu.ljust(0x1C000, b"\0"))
    cpu.mem_write(metadata["address"] - base, runtime)
    names = [first + n * stride for first, count, stride in name.NAME_RANGES for n in range(count)]
    for index, address in enumerate(names):
        value = name.encode_rare(index * 2) + name.encode_rare(index * 2 + 1)
        cpu.mem_write(address - base, value + (b"\xff" if index < 9 else b""))
    # Garbage in uninitialized slots must not enter the cache or even be read.
    header_base = name_save.SAVE_HEADER_NAMES - 8
    cpu.mem_write(header_base - base, b"\xf8\x10\x42" * (15 * 0x54 // 3))
    state = {"slot": 0, "open_failure": False, "whole": None, "plain": False,
             "native_card": False, "written": b""}
    initialized = set()
    cd_reads, header_reads = [], []
    saved = (UC_MIPS_REG_S0, UC_MIPS_REG_S1, UC_MIPS_REG_S2, UC_MIPS_REG_S3,
             UC_MIPS_REG_S4, UC_MIPS_REG_S5, UC_MIPS_REG_S6, UC_MIPS_REG_S7,
             UC_MIPS_REG_FP, UC_MIPS_REG_GP)

    def mem_reads(current, access, address, size, value, user):
        if header_base <= address < header_base + 15 * 0x54:
            slot = (address - header_base) // 0x54
            assert slot in initialized, ("uninitialized preview header read", slot)
            header_reads.append(slot)

    def external(current, pc, size, user):
        value = None
        if pc == 0x80042C10:  # sprintf path; no host filesystem access.
            value = 0
        elif pc == 0x80042958:  # open the emulated card file.
            value = 0xFFFFFFFF if state["open_failure"] else 1
        elif pc == 0x80042968:  # read the complete header/file into emulated RAM.
            count = current.reg_read(UC_MIPS_REG_A2)
            target = current.reg_read(UC_MIPS_REG_A1)
            if state["native_card"]:
                assert count in (0x280, 0x2000)
                data = state["written"][:count]
                assert len(data) == count
            elif state["whole"] is None:
                assert count == 0x280
                slot = state["slot"]
                header = bytearray(0x54)
                raw = b"!" if state["plain"] else name.encode_rare(32 + slot * 2) + name.encode_rare(33 + slot * 2)
                header[8:15] = raw + b"\xff"
                place = b"!\xff" if state["plain"] else b"!" * 8 + name.encode_rare(62 + slot * 2) + name.encode_rare(63 + slot * 2) + b"\xff"
                header[0x28:0x28 + len(place)] = place
                data = bytes(0x200) + bytes(header) + bytes(0x2C)
            else:
                assert count == 0x2000
                data = bytes(0x200) + state["whole"] + bytes(0xD0C)
            current.mem_write(target - base, data)
            value = count
        elif pc in (0x80042988, 0x800429C8):  # close/delete
            value = 0
        elif pc == 0x80042978 and state["native_card"]:
            count = current.reg_read(UC_MIPS_REG_A2)
            source = current.reg_read(UC_MIPS_REG_A1)
            assert count == 0x2000
            state["written"] = bytes(current.mem_read(source - base, count))
            value = count
        elif pc == 0x801D25B0 and not state["native_card"]:
            # Exercise the preview update without serializing the earlier synthetic payload.
            value = 0
        elif pc == name_save.CLEANUP:
            value = 0x77
        elif pc == 0x80034A8C:
            value = 0
        elif pc == name.CD_LOAD_FILE:
            lba = current.reg_read(UC_MIPS_REG_A0)
            assert current.reg_read(UC_MIPS_REG_A1) == 2048
            target = current.reg_read(UC_MIPS_REG_A2)
            assert 317797 <= lba < 317797 + len(sectors)
            current.mem_write(target - base, sectors[lba - 317797])
            cd_reads.append(lba)
            value = 0
        if value is not None:
            current.reg_write(UC_MIPS_REG_V0, value)
            current.reg_write(UC_MIPS_REG_PC, current.reg_read(UC_MIPS_REG_RA))

    cpu.hook_add(UC_HOOK_CODE, external)
    cpu.hook_add(UC_HOOK_MEM_READ, mem_reads)

    def call(entry, argument=0):
        for i, reg in enumerate(saved):
            cpu.reg_write(reg, 0x12345000 + i)
        cpu.reg_write(UC_MIPS_REG_A0, argument)
        cpu.reg_write(UC_MIPS_REG_RA, stop)
        cpu.reg_write(UC_MIPS_REG_SP, sp)
        cpu.emu_start(entry, stop, count=2_000_000)
        assert cpu.reg_read(UC_MIPS_REG_PC) == stop, hex(entry)
        assert cpu.reg_read(UC_MIPS_REG_SP) == sp, hex(entry)
        assert all(cpu.reg_read(reg) == 0x12345000 + i for i, reg in enumerate(saved)), hex(entry)
        return cpu.reg_read(UC_MIPS_REG_V0)

    # Cold or invalid preview pointers must leave unread header garbage alone.
    assert call(metadata["preload_cd"]) == 1
    assert not header_reads
    assert unpack_from("<I", bytes(cpu.mem_read(metadata["header"] - base, 4)))[0] == 32 + len(name.STATIC_MENU_ORDINALS)
    state["open_failure"] = True
    before = len(cd_reads)
    assert call(metadata["save_header_loaded"], 0) == 1
    assert len(cd_reads) == before and not header_reads
    assert bytes(cpu.mem_read(metadata["preview_range"] - base, 4)) == bytes(4)
    state["open_failure"] = False
    header_read_start = len(cd_reads)
    for slot in range(15):
        state["slot"] = slot
        initialized.add(slot)
        assert call(metadata["save_header_loaded"], slot) == 0
        expected = len(name.STATIC_MENU_ORDINALS) + 4 * (slot + 1)
        count = unpack_from("<I", bytes(cpu.mem_read(metadata["header"] - base, 4)))[0]
        assert count == expected, (slot, count, expected)
        assert unpack_from("<I", bytes(cpu.mem_read(metadata["preview_range"] + 12 - base, 4)))[0] == (1 << (slot + 1)) - 1
    distributed_header_reads = len(cd_reads) - header_read_start
    assert bytes(cpu.mem_read(metadata["tile72"] - base, 72)) == bytes(72)
    for ordinal in [*range(32, 92), *name.STATIC_MENU_ORDINALS]:
        pointer = call(metadata["lookup"], ordinal)
        assert pointer != 0
        assert bytes(cpu.mem_read(pointer - base, 37)) == charset.records[ordinal * 37:(ordinal + 1) * 37]
    assert call(metadata["lookup"], 0) == 0  # Current names are suspended only while preview is active.
    # A successful save directly replaces the preview header; it does not call
    # LoadSaveHeader. Execute native WriteSaveSlot and its post-save refresh.
    symbols = tuple(range(name.RARE_COUNT, name.GLYPH_COUNT))
    new_leader = b"".join(name.encode_rare(i) for i in symbols[:2])
    new_owner = b"".join(name.encode_rare(i) for i in symbols[2:])
    cpu.mem_write(names[0] - base, new_leader + b"\xff")
    cpu.mem_write(names[8] - base, new_owner + b"\xff")
    cpu.mem_write(0x8009BD34 + 8 - base, new_leader + b"\xff")
    cpu.mem_write(0x8009BD34 + 0x28 - base, b"!" * 8 + new_owner + b"\xff")
    assert call(metadata["lookup"], symbols[0]) == 0
    assert call(metadata["save_slot_written"], 0) == 0
    for ordinal in symbols:
        assert call(metadata["lookup"], ordinal) != 0
    assert call(metadata["lookup"], 32) == 0
    # The patched native card-scan entry clears context on every rescan,
    # including a different card opened without leaving the main menu.
    cpu.reg_write(UC_MIPS_REG_SP, sp)
    cpu.reg_write(UC_MIPS_REG_RA, stop)
    old_s0 = cpu.reg_read(UC_MIPS_REG_S0)
    cpu.emu_start(name_save.SAVE_MASK_ENTRY, name_save.SAVE_MASK_ENTRY + 8, count=64)
    assert cpu.reg_read(UC_MIPS_REG_PC) == name_save.SAVE_MASK_ENTRY + 8
    assert cpu.reg_read(UC_MIPS_REG_SP) == sp - 0x58
    assert unpack_from("<I", bytes(cpu.mem_read(sp - 0x20 - base, 4)))[0] == old_s0
    assert bytes(cpu.mem_read(metadata["preview_range"] - base, 4)) == bytes(4)
    assert bytes(cpu.mem_read(metadata["preview_range"] + 12 - base, 4)) == bytes(4)
    # Simulate leaving the save overlay: the normal guard clears registration
    # before collecting, so stale header memory is never read again.
    initialized.clear()
    before = len(header_reads)
    assert call(metadata["save_exit"]) == 0x77
    assert len(header_reads) == before
    assert bytes(cpu.mem_read(metadata["preview_range"] - base, 4)) == bytes(4)
    assert bytes(cpu.mem_read(metadata["preview_range"] + 12 - base, 4)) == bytes(4)
    for ordinal in (*symbols, *name.STATIC_MENU_ORDINALS):
        assert call(metadata["lookup"], ordinal) != 0
    assert call(metadata["lookup"], 34) == 0
    # The native full-save loader copies its existing 0x10F4 payload verbatim.
    whole = bytearray((i * 7) % 231 for i in range(0x10F4))
    for i, address in enumerate(names):
        at = address - 0x8009BD34
        whole[at:at + 6] = name.encode_rare(i * 2) + name.encode_rare(i * 2 + 1)
        if i < 9:
            whole[at + 6] = 0xFF
    whole[names[0] - 0x8009BD34:names[0] - 0x8009BD34 + 6] = new_leader
    state["whole"] = bytes(whole)
    assert call(0x801D2030, 0) == 0
    assert bytes(cpu.mem_read(0x8009BD34 - base, 0x10F4)) == bytes(whole)
    # Ordinary names request only the intentional static menu syllables.
    state.update({"whole": None, "plain": True})
    default_start = len(cd_reads)
    default_steps = []
    for slot in range(15):
        state["slot"] = slot
        initialized.add(slot)
        before = len(cd_reads)
        assert call(metadata["save_header_loaded"], slot) == 0
        default_steps.append(len(cd_reads) - before)
    default_reads = len(cd_reads) - default_start
    fixed_sectors = len({i // name.GLYPHS_PER_SECTOR for i in name.STATIC_MENU_ORDINALS})
    assert default_steps == [fixed_sectors] + [0] * 14
    assert default_reads == fixed_sectors
    assert unpack_from("<I", bytes(cpu.mem_read(metadata["header"] - base, 4)))[0] == len(name.STATIC_MENU_ORDINALS)
    # Run the complete native write and both reads with actual 10-byte names.
    # The mixed fixture puts an existing F8 glyph beyond the old 6-byte scan.
    savemap, card = 0x8009BD34, 0x801E6F9C
    five_two_byte = b"".join(code for char, code in sorted(charset.codes.items())
                             if "가" <= char <= "힣" and len(code) == 2)[:10]
    assert len(five_two_byte) == 10
    tail_ordinal = 100
    mixed = five_two_byte[:6] + name.encode_rare(tail_ordinal) + b"\xB4"
    legacy = (b"ABCDEF", new_leader, new_owner)
    state["native_card"] = True
    for port in (0, 0x10):
        for leader in (five_two_byte, mixed):
            payload = bytearray(whole)
            payload[0x4F8:0x4FC] = bytes((0, 1, 2, 255))
            payload[0xB80:0xB84] = pack("<I", 4321)
            payload[0xF0C:0xF0F] = b"\xB4\xB5\xFF"
            for index, name_bytes in enumerate((leader, *legacy)):
                offset = names[index] - savemap
                payload[offset:offset + 12] = (name_bytes + b"\xFF").ljust(12, b"\xA5")
                payload[offset + 12:offset + 15] = bytes((0x90 + index, 0xA0 + index, 0xB0 + index))
            cpu.mem_write(savemap - base, bytes(payload))
            cpu.mem_write(card - base, b"\xA5" * 0x2000)
            assert call(name_save.WRITE_SLOT, port) == 0
            saved_payload = bytes(cpu.mem_read(savemap - base, 0x10F4))
            assert state["written"][0x200:0x12F4] == saved_payload
            assert state["written"][0x12F4:] == b"\xA5" * (0x2000 - 0x12F4)
            assert saved_payload[8:19] == leader + b"\xFF"
            for index in range(4):
                offset = names[index] - savemap
                assert saved_payload[offset:offset + 15] == payload[offset:offset + 15]
            cpu.mem_write(header_base - base, bytes(0x54))
            assert call(metadata["save_header_loaded"], port) == 0
            assert bytes(cpu.mem_read(header_base + 8 - base, 11)) == leader + b"\xFF"
            assert bool(call(metadata["lookup"], tail_ordinal)) == (leader == mixed)
            cpu.mem_write(savemap - base, b"\xA9" * 0x10F4)
            assert call(0x801D2030, port) == 0
            assert bytes(cpu.mem_read(savemap - base, 0x10F4)) == saved_payload
    return {"save_headers_loaded": 15, "native_long_name_card_roundtrips": 4,
            "native_long_name_preview_and_equipment_preserved": True, "original_name_symbol_load_save_preview": len(symbols), "maximum_preview_glyphs_cached": 60 + len(name.STATIC_MENU_ORDINALS),
            "packed_record_stride": 37, "uninitialized_header_reads": 0,
            "failed_reads_do_not_register_or_preload": True,
            "native_header_and_full_SaveWork_load_preserve_bytes": True,
            "card_io_mocked_in_ram": True, "resident_bytes": len(runtime),
            "source_save_format_unchanged": True,
            "native_save_success_and_exit_refresh": True,
            "mpnam_source_entries": map_entries, "mpnam_name_variable_entries": variable_entries,
            "mpnam_max_player_variables": variable_max,
            "synthetic_15_header_CD_reads": distributed_header_reads,
            "ordinary_15_header_CD_reads": default_reads, "ordinary_header_read_steps": default_steps}
