"""Read-only ROOT notice storage, pointer and neighbour preservation checks."""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
from struct import pack, unpack_from

import sys

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from common.disc import Disc, PatchedDisc, image_path
from font import name_build, name_runtime
from font.psx_pages import dialogue_source, read_glyph_source
from text import field_edits, menu_catalog as menu, menu_ui


def rejects(action):
    try:
        action()
    except ValueError:
        return
    raise AssertionError("unsafe notice relocation was accepted")


def verify(project):
    from unicorn import Uc, UC_ARCH_MIPS, UC_MODE_MIPS32, UC_MODE_LITTLE_ENDIAN
    from unicorn import mips_const as reg

    project = Path(project)
    root_json = project / "Pipeline/편집할 파일/ROOT/SLPS.json"
    before = sha256(root_json.read_bytes()).hexdigest()
    source = dialogue_source(project / "Pipeline")
    font = read_glyph_source(source)
    view = name_build.menu_views(project)["ROOT"]
    report = {"discs": [], "native_pointer_cases": 0, "unsafe_inputs_rejected": 0}
    for number in (1, 2, 3):
        with image_path(project / "OriginalROM", number).open("rb") as stream:
            disc = Disc(stream)
            key = (None, f"SLPS_010.{56 + number}")
            stock = disc.file(*key)[1]
            window = disc.file("INIT", "WINDOW.BIN")[1]
            revised_window = PatchedDisc(stream, (project / "빌드 결과" /
                f"FF7-Korean-Revision-Disc{number}.ppf").read_bytes()).file("INIT", "WINDOW.BIN")[1]
        with image_path(project / "OriginalROM-JP", number).open("rb") as stream:
            disc = Disc(stream)
            japanese = disc.file(*key)[1]
            japanese_window = disc.file("INIT", "WINDOW.BIN")[1]
        native, _ = field_edits.native_codes(window, japanese_window, font)
        charset = name_runtime.build_charset(native, source, japanese_window)
        codes, metric = menu.font_context(window, japanese_window, font,
                                          {c: charset.codes[c] for c in "튜험"})
        assert codes[")"] == bytes.fromhex("FC05")
        metric.update(menu_ui.advances(revised_window))

        def apply(raw, values=view):
            return menu.apply_asset("ROOT", raw, japanese, stock, codes, metric, values,
                                    current_small_draw=0x800A6000)

        result = apply(stock)
        assert len(result) == len(stock) and apply(result) == result
        assert result[menu.ROOT_NOTICE_END:menu.ROOT_NOTICE_END + 32] == \
               stock[menu.ROOT_NOTICE_END:menu.ROOT_NOTICE_END + 32]
        allowed = {at for slot in menu.slots("ROOT") if slot.font != "keep"
                   for at in range(slot.offset, slot.offset + slot.size)}
        load, size = unpack_from("<II", result, 0x18)
        for address in menu.CALLS["ROOT"]:
            at = menu._call_offset("ROOT", address, stock)
            allowed.update(range(at, at + 4))
        for address, _, _ in menu.ROOT_NOTICE_POINTERS:
            at = menu._call_offset("ROOT", address, stock)
            allowed.update(range(at, at + 8))
        assert all(a == b or i in allowed for i, (a, b) in enumerate(zip(stock, result, strict=True)))

        cells = []
        for slot in menu.slots("ROOT"):
            if slot.source_offset not in menu.ROOT_NOTICE_LAYOUT:
                continue
            expected = b"".join(codes[c] for c in view[slot.japanese]) + b"\xff"
            assert result[slot.offset:slot.offset + len(expected)] == expected
            cells.append({"japanese": slot.japanese, "text": view[slot.japanese],
                          "capacity": slot.size, "encoded_bytes": len(expected)})
        cpu = Uc(UC_ARCH_MIPS, UC_MODE_MIPS32 | UC_MODE_LITTLE_ENDIAN)
        cpu.mem_map(0, 0x200000)
        cpu.mem_write(load - 0x80000000, result[0x800:0x800 + size])
        for address, old_target, target in menu.ROOT_NOTICE_POINTERS:
            old_pair = pack("<2I", 0x3C068005, 0x24C60000 | (old_target & 0xFFFF))
            assert stock.count(old_pair) == 1 and result.count(old_pair) == 0
            assert pack("<I", old_target) not in stock[0x800:]
            cpu.reg_write(reg.UC_MIPS_REG_A2, 0x12345678)
            cpu.emu_start(address, address + 8, count=2)
            assert cpu.reg_read(reg.UC_MIPS_REG_A2) == target
            slot = next(s for s in menu.slots("ROOT")
                        if load + s.offset - 0x800 == target)
            expected = b"".join(codes[c] for c in view[slot.japanese]) + b"\xff"
            assert bytes(cpu.mem_read(target - 0x80000000, len(expected))) == expected
            report["native_pointer_cases"] += 1

        corrupt = bytearray(stock)
        corrupt[menu.ROOT_NOTICE_START] ^= 1
        rejects(lambda: apply(bytes(corrupt)))
        corrupt = bytearray(stock)
        corrupt[menu._call_offset("ROOT", menu.ROOT_NOTICE_POINTERS[0][0], stock)] ^= 1
        rejects(lambda: apply(bytes(corrupt)))
        oversized = deepcopy(view)
        oversized["がうまれた。"] = view["がうまれた。"] + "가" * 32
        rejects(lambda: apply(stock, oversized))
        report["unsafe_inputs_rejected"] += 3
        report["discs"].append({"disc": number, "notice_pool_bytes": 36,
                                "following_pointer_table_preserved": True,
                                "only_declared_bytes_changed": True, "cells": cells})
    assert sha256(root_json.read_bytes()).hexdigest() == before
    report.update(human_translation_unchanged=True, file_writes=0)
    return report


if __name__ == "__main__":
    import sys
    sys.stdout.reconfigure(encoding="utf-8")
    print(json.dumps(verify(Path(__file__).resolve().parents[3]), ensure_ascii=False, indent=2))
