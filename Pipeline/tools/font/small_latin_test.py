"""Narrow native-code checks for the small-font J escape, without gameplay."""

import gzip
from pathlib import Path
from struct import pack, unpack_from

from common.disc import Disc, PatchedDisc, image_path
from font import name_runtime, small_latin as font
from text.kernel import TABLES, archive, strings


def verify(project):
    from unicorn import Uc, UC_ARCH_MIPS, UC_MODE_MIPS32, UC_MODE_LITTLE_ENDIAN
    from unicorn.mips_const import (
        UC_MIPS_REG_A0, UC_MIPS_REG_A1, UC_MIPS_REG_A2, UC_MIPS_REG_A3,
        UC_MIPS_REG_RA, UC_MIPS_REG_PC, UC_MIPS_REG_SP, UC_MIPS_REG_GP, UC_MIPS_REG_V0,
        UC_MIPS_REG_S0, UC_MIPS_REG_S1, UC_MIPS_REG_S2, UC_MIPS_REG_S3,
        UC_MIPS_REG_S4, UC_MIPS_REG_S5, UC_MIPS_REG_S6, UC_MIPS_REG_S7, UC_MIPS_REG_FP,
    )

    base, buffer, source, stop = 0x80000000, 0x80090000, 0x80094000, 0x80080000
    gp, sp, ot = 0x80062B94, 0x801FF000, 0x80098000
    saved = (UC_MIPS_REG_S0, UC_MIPS_REG_S1, UC_MIPS_REG_S2, UC_MIPS_REG_S3,
             UC_MIPS_REG_S4, UC_MIPS_REG_S5, UC_MIPS_REG_S6, UC_MIPS_REG_S7, UC_MIPS_REG_FP)
    canaries = {reg: 0x12345600 + i for i, reg in enumerate(saved)}

    def cpu_for(executable):
        load, size = unpack_from("<II", executable, 0x18)
        cpu = Uc(UC_ARCH_MIPS, UC_MODE_MIPS32 | UC_MODE_LITTLE_ENDIAN)
        cpu.mem_map(0, 0x200000)
        cpu.mem_write(load - base, executable[0x800:0x800 + size])

        # The game initializes this GP in its native bootstrap. Execute the
        # actual SDK helpers, including AddPrim's caller-register side effects.
        at = 0x800 + 0x80011140 - load
        assert executable[at:at + 8] == pack("<II", 0x3C1C8006, 0x279C2B94)
        return cpu

    def run(cpu, entry, value, limit=64, xy=(100, 120), color=7):
        cpu.mem_write(0x80062DA4 - base, pack("<I", buffer))
        cpu.mem_write(buffer - base, bytes(0x2000))
        cpu.mem_write(gp + 0x2C0 - base, pack("<I", ot))
        cpu.mem_write(ot - base, pack("<I", 0xFFFFFF))
        cpu.mem_write(gp + 0xB8 - base, bytes((limit,)))
        argument = value
        if isinstance(value, bytes):
            cpu.mem_write(source - base, value + bytes(256))
            argument = source
        for register, value in canaries.items():
            cpu.reg_write(register, value)
        for register, value in (
            (UC_MIPS_REG_A0, xy[0] & 0xFFFFFFFF), (UC_MIPS_REG_A1, xy[1] & 0xFFFFFFFF),
            (UC_MIPS_REG_A2, argument), (UC_MIPS_REG_A3, color),
            (UC_MIPS_REG_RA, stop), (UC_MIPS_REG_SP, sp), (UC_MIPS_REG_GP, gp),
        ):
            cpu.reg_write(register, value)
        cpu.emu_start(entry, stop, count=100_000)
        assert cpu.reg_read(UC_MIPS_REG_PC) == stop
        assert cpu.reg_read(UC_MIPS_REG_SP) == sp
        assert all(cpu.reg_read(register) == value for register, value in canaries.items())
        end = unpack_from("<I", bytes(cpu.mem_read(0x80062DA4 - base, 4)))[0]
        assert buffer <= end <= buffer + 64 * 2 * 16
        return bytes(cpu.mem_read(buffer - base, end - buffer))

    reports = []
    for number in (1, 2, 3):
        with image_path(project / "OriginalROM", number).open("rb") as stream:
            disc = PatchedDisc(stream, (project / "빌드 결과" / f"FF7-Korean-Revision-Disc{number}.ppf").read_bytes())
            executable = disc.file(None, f"SLPS_010.{56 + number}")[1]
            # This check also runs after publication: recover the two original
            # routines from the immutable Korean source for the comparator.
            stock = Disc(stream).file(None, f"SLPS_010.{56 + number}")[1]
            window = disc.file(*font.ASSET)[1]
            commands = archive(disc.file("INIT", "KERNEL.BIN")[1])
            kernel_strings = 0
            for name, (block, count) in TABLES.items():
                entries = strings(commands[block].data, count, small=name == "command")
                assert all(font.J_ESCAPE not in entry.raw for entry in entries)
                kernel_strings += len(entries)
            battle = gzip.decompress(disc.file("BATTLE", "BATTLE.X")[1][8:])
            assert font.J_ESCAPE not in battle
            menus = 0
            for name in disc.directory(*disc.root["MENU"]):
                if not name.endswith(".MNU"):
                    continue
                data = disc.file("MENU", name)[1]
                if name == "NAMEMENU.MNU":
                    # Portrait pixels may contain F1 F1. The sidebar now uses
                    # the resident 8px renderer shared with the item menu.
                    call = unpack_from("<I", data, 0xFF0)[0]
                    assert call >> 26 == 3
                    assert call == unpack_from("<I", disc.file("MENU", "ITEMMENU.MNU")[1], 0x1398)[0]
                    offset = (0x80000000 | (call & 0x03FFFFFF) << 2) - name_runtime.KERNEL_RAM
                    code = commands[name_runtime.KERNEL_MEMBER].data
                    assert 0 <= offset < len(code)
                    assert unpack_from("<3I", code, offset) == (0x27BDFFC0, 0xAFB00010, 0xAFB10014)
                    assert all(unpack_from("<I", data, at)[0] != 0x0C009CC0
                               for at in range(0, len(data) - 3, 4))
                    assert font.J_ESCAPE not in data[0x8EAC:0x8ECC]
                else:
                    assert font.J_ESCAPE not in data
                menus += 1
            private_overlays = []
            for directory in ("MINI", "WORLD"):
                for name in disc.directory(*disc.root[directory]):
                    if not name.endswith(".BIN"):
                        continue
                    data = disc.file(directory, name)[1]
                    if data[8:11] != b"\x1F\x8B\x08":
                        continue
                    raw = gzip.decompress(data[8:])
                    references = sum(raw.count(pack("<I", value)) for value in
                                     (0x0C009CC0, 0x0C009C0E, font.STRING_DRAW, font.SINGLE_LETTER))
                    assert references == 0, (directory, name)
                    private_overlays.append(f"{directory}/{name}")
        with image_path(project / "OriginalROM-JP", number).open("rb") as stream:
            japanese = Disc(stream).file(*font.ASSET)[1]
        restored = font.restore_window(window, japanese)
        assessment = font.assess(japanese, restored)
        assert all(row["status"] == "identical" for row in assessment["characters"].values())
        assert all(row["status"] == "identical" for row in assessment["essential_symbols"].values())
        assert font.restore_window(restored, japanese) == restored
        revised = font.patch_menu_renderer(executable)
        assert font.patch_menu_renderer(revised) == revised
        old, new = cpu_for(stock), cpu_for(revised)
        comparisons = 0
        for color in (0, 7, 15):
            for xy in ((100, 120), (-8, 32760), (32767, -32768)):
                for value in range(256):
                    first = run(old, font.SINGLE_LETTER, value, xy=xy, color=color)
                    second = run(new, font.SINGLE_LETTER, value, xy=xy, color=color)
                    assert first == second, (number, value, xy, color)
                    assert all(first[at + 12:at + 14] != bytes((0xE8, 0x90)) for at in range(0, len(first), 16))
                    comparisons += 1
        sentinel = run(new, font.SINGLE_LETTER, font.J_SENTINEL)
        assert len(sentinel) == 16 and sentinel[12:14] == bytes((0xE8, 0x90))
        for value in range(256):
            raw = bytes((value, 0xFF))
            assert run(old, font.STRING_DRAW, raw) == run(new, font.STRING_DRAW, raw)
        for text in ("PG.1", "SPACE", "DEL", "OK", "RESET", "HP", "MP", "AP", "MAXHP", "MAXMP"):
            encoded = font.encode_latin(text) + b"\xFF"
            assert run(old, font.STRING_DRAW, encoded) == run(new, font.STRING_DRAW, encoded)
        for color in (0, 7, 15):
            for xy in ((100, 120), (-8, 32760), (32767, -32768)):
                raw = b"\x00\x2D\x31\x32\xF1\xFF"
                assert run(old, font.STRING_DRAW, raw, xy=xy, color=color) == run(new, font.STRING_DRAW, raw, xy=xy, color=color)
                assert run(new, font.STRING_DRAW, font.J_ESCAPE + b"\xFF", xy=xy, color=color) == run(new, font.SINGLE_LETTER, font.J_SENTINEL, xy=xy, color=color)
        for limit in (0, 1, 2, 63, 64):
            for raw in (b"\xF1\xFF", b"\xF1\x00\xFF", b"\xFC\x2D\xFF", b"\x31\x32\xFF", b"\xB4" * 65 + b"\xFF"):
                assert run(old, font.STRING_DRAW, raw, limit) == run(new, font.STRING_DRAW, raw, limit)
            escaped = run(new, font.STRING_DRAW, font.J_ESCAPE * 65 + b"\xFF", limit)
            assert len(escaped) == limit * 16
            assert all(escaped[at + 12:at + 14] == bytes((0xE8, 0x90)) for at in range(0, len(escaped), 16))
        assert not run(new, font.STRING_DRAW, 0)
        assert not run(new, font.STRING_DRAW, 0x80200000, limit=0)
        for text in ("J", "AJZ", "J.J", "J J"):
            result = run(new, font.STRING_DRAW, font.encode_latin(text) + b"\xFF")
            assert len(result) == len(text) * 16
            for i, char in enumerate(text):
                x, y = unpack_from("<hh", result, i * 16 + 8)
                assert (x, y) == (100 + i * 8, 120)
                if char == "J":
                    assert result[i * 16 + 12:i * 16 + 14] == bytes((0xE8, 0x90))
        reports.append({"disc": number, "unchanged_single_byte_cases": comparisons,
                        "kernel_strings_without_escape": kernel_strings, "menus_checked": menus,
                        "battle_escape_occurrences": 0, "existing_single_byte_sprite_mapping_unchanged": 256,
                        "private_overlays_without_global_renderer_references": private_overlays,
                        "latin_characters": 36, "essential_symbols": 7,
                        "string_decoder_bytes": len(font.string_program()),
                        "escape": font.J_ESCAPE.hex(" ").upper(), "j_physical_tile": f"{font.J_TILE:02X}"})
    return {"native_checks": reports, "sprite_sdk_helpers_stubbed": False,
            "native_gp": f"{gp:08X}", "sdk_execution": "native SetShadeTex/GetClut/AddPrim",
            "gameplay_tested": False, "escape_termination_limits_and_saved_registers": "passed"}


if __name__ == "__main__":
    import json
    print(json.dumps(verify(Path(__file__).resolve().parents[3]), ensure_ascii=False, indent=2))
