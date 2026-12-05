"""Actual native KERNEL getter and guarded UI/editor regressions; no disc writes."""
from copy import deepcopy
import json
from pathlib import Path
from struct import pack, unpack_from
import sys
from unittest.mock import patch

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from common.disc import Disc, image_path
from font.psx_pages import dialogue_source, read_glyph_source
from text import kernel, kernel_ui as ui, workspace


def rejected(action):
    try:
        action()
    except ValueError:
        return
    raise AssertionError("protected UI/source input was accepted")


def native_getter(executable, chunks, expected):
    from unicorn import Uc, UC_ARCH_MIPS, UC_MODE_MIPS32, UC_MODE_LITTLE_ENDIAN
    from unicorn import mips_const as r

    base, stop, stack = 0x80000000, 0x80008000, 0x801FF000
    cpu = Uc(UC_ARCH_MIPS, UC_MODE_MIPS32 | UC_MODE_LITTLE_ENDIAN)
    cpu.mem_map(0, 0x200000)
    load, size = unpack_from("<II", executable, 0x18)
    cpu.mem_write(load - base, executable[0x800:0x800 + size])
    text, offsets = bytearray(), []
    for chunk in chunks[9:]:
        offsets.append(len(text))
        text.extend(chunk.data)
    cpu.mem_write(0x80063524 - base, bytes(text))
    cpu.mem_write(0x80069324 - base, pack("<18H", *offsets))
    saved = tuple(getattr(r, "UC_MIPS_REG_" + name) for name in
                  ("S0", "S1", "S2", "S3", "S4", "S5", "S6", "S7", "GP", "FP"))
    for index, raw in expected.items():
        canaries = {reg: 0x14560000 + i for i, reg in enumerate(saved)}
        for reg, value in canaries.items():
            cpu.reg_write(reg, value)
        for reg, value in ((r.UC_MIPS_REG_A0, 8), (r.UC_MIPS_REG_A1, index),
                           (r.UC_MIPS_REG_A2, 8), (r.UC_MIPS_REG_RA, stop),
                           (r.UC_MIPS_REG_SP, stack)):
            cpu.reg_write(reg, value)
        cpu.emu_start(0x80015224, stop, count=100_000)
        assert cpu.reg_read(r.UC_MIPS_REG_PC) == stop, index
        assert cpu.reg_read(r.UC_MIPS_REG_SP) == stack, index
        assert all(cpu.reg_read(reg) == value for reg, value in canaries.items()), index
        pointer = cpu.reg_read(r.UC_MIPS_REG_V0)
        assert bytes(cpu.mem_read(pointer - base, len(raw) + 1)) == raw + b"\xff", index
    assert bytes(cpu.mem_read(0x80063524 - base, len(text))) == text
    return len(expected)


def native_draw_calls(project):
    from unicorn import Uc, UC_ARCH_MIPS, UC_MODE_MIPS32, UC_MODE_LITTLE_ENDIAN, UC_HOOK_CODE
    from unicorn import mips_const as r

    base, stop, stack, string = 0x80000000, 0x80008000, 0x801FF000, 0x80090000
    cpu = Uc(UC_ARCH_MIPS, UC_MODE_MIPS32 | UC_MODE_LITTLE_ENDIAN)
    cpu.mem_map(0, 0x200000)
    calls = []
    expected_index = [0]
    def native(current, pc, size, user):
        if pc == 0x80015224:
            assert current.reg_read(r.UC_MIPS_REG_A0) == 8
            assert current.reg_read(r.UC_MIPS_REG_A1) == expected_index[0]
            current.reg_write(r.UC_MIPS_REG_V0, string)
            current.reg_write(r.UC_MIPS_REG_PC, current.reg_read(r.UC_MIPS_REG_RA))
        elif pc == 0x80027300:
            assert current.reg_read(r.UC_MIPS_REG_A2) == string
            assert current.reg_read(r.UC_MIPS_REG_A3) == 7
            calls.append((current.reg_read(r.UC_MIPS_REG_A0), current.reg_read(r.UC_MIPS_REG_A1)))
            current.reg_write(r.UC_MIPS_REG_PC, current.reg_read(r.UC_MIPS_REG_RA))
        elif pc == 0x80026EF0:
            raise AssertionError("an original small level label was changed to the large renderer")
    cpu.hook_add(UC_HOOK_CODE, native)
    fixtures = (
        ("ROOT", 0x8002289C, 43, 0x800228B8, (117, 88)),
        ("ROOT", 0x800228C0, 44, 0x800228DC, (184, 88)),
        ("FORMMENU.MNU", 0x801D082C, 44, 0x801D0848, (180, 119)),
        ("STATMENU.MNU", 0x801D1164, 44, 0x801D1180, (148, 38)),
    )
    with image_path(Path(project) / "OriginalROM", 1).open("rb") as stream:
        disc = Disc(stream)
        for asset, entry, index, end, coords in fixtures:
            source = disc.file(None, "SLPS_010.57")[1] if asset == "ROOT" else disc.file("MENU", asset)[1]
            data, report = ui.patch_asset(asset, source)
            assert ui.patch_asset(asset, data)[0] == data
            assert ui.patch_asset(asset, data)[1]["changed_calls"] == 0
            permitted = set()
            load = unpack_from("<I", source, 0x18)[0] if asset == "ROOT" else 0x801D0000
            for site in report["small_calls"]:
                at = site - load + 0x800 if asset == "ROOT" else site
                permitted.update(range(at, at + 4))
            assert all(a == b or i in permitted for i, (a, b) in enumerate(zip(source, data, strict=True)))
            broken = bytearray(source)
            at = next(iter(permitted))
            broken[at] ^= 1
            rejected(lambda: ui.patch_asset(asset, broken))
            if asset == "ROOT":
                size = unpack_from("<I", data, 0x1C)[0]
                cpu.mem_write(load - base, data[0x800:0x800 + size])
            else:
                cpu.mem_write(load - base, data)
            expected_index[0] = index
            for reg, value in ((r.UC_MIPS_REG_A0, 8), (r.UC_MIPS_REG_A1, index),
                               (r.UC_MIPS_REG_S0, 88), (r.UC_MIPS_REG_S1, 7),
                               (r.UC_MIPS_REG_RA, stop), (r.UC_MIPS_REG_SP, stack)):
                cpu.reg_write(reg, value)
            calls.clear()
            cpu.emu_start(entry, end, count=10_000)
            assert cpu.reg_read(r.UC_MIPS_REG_PC) == end
            assert calls == [coords], (asset, calls)
            assert cpu.reg_read(r.UC_MIPS_REG_SP) == stack
    return len(fixtures)


def verify(project, proposal=None):
    project = Path(project)
    proposal = ui.prepare(project) if proposal is None else proposal
    before = json.loads(proposal["before"].decode("utf-8-sig"))
    old_metadata = json.loads(proposal["meta_before"].decode("utf-8"))
    assert all(proposal["view"][key] == value for key, value in before.items())
    assert all(proposal["metadata"]["rows"][key] == value for key, value in old_metadata["rows"].items())
    assert all(set(value) == {"일본어", "번역문"} for value in proposal["view"].values())
    seeds = workspace.compile_view(proposal["view"], proposal["metadata"])
    plans = kernel.load_rows(seeds)
    key = next(key for key in proposal["view"] if key.startswith("전투-"))
    changed = deepcopy(proposal["view"])
    changed[key]["일본어"] += "!"
    rejected(lambda: workspace.compile_view(changed, proposal["metadata"]))
    removed = deepcopy(proposal["view"])
    del removed[key]
    rejected(lambda: workspace.compile_view(removed, proposal["metadata"]))
    concurrent = dict(proposal, before=proposal["before"] + b"\n")
    with patch.object(ui, "prepare", return_value=concurrent), patch.object(ui, "preflight", return_value={}), \
            patch.object(workspace, "_write_json") as writer:
        rejected(lambda: ui.register(project))
        writer.assert_not_called()
    result = ui.preflight(project, proposal)
    font = read_glyph_source(dialogue_source(project / "Pipeline"))
    with image_path(project / "OriginalROM", 1).open("rb") as stream, \
            image_path(project / "OriginalROM-JP", 1).open("rb") as japanese_stream:
        ko, jp = Disc(stream), Disc(japanese_stream)
        codes, metric = ui.font_context(ko.file("INIT", "WINDOW.BIN")[1], jp.file("INIT", "WINDOW.BIN")[1], font)
        original = kernel.archive(ko.file("INIT", "KERNEL.BIN")[1])
        reference = kernel.archive(jp.file("INIT", "KERNEL.BIN")[1])
        block, count = kernel.TABLES["battle"]
        source_rows = kernel.strings(original[block].data, count)
        japanese_rows = kernel.strings(reference[block].data, count)
        for index in ui.LATIN_GUARDS:
            text = ui.ROWS[index][1]
            assert ui.allow_latin("battle", index, japanese_rows[index], source_rows[index], text)
            word = ui.LATIN_GUARDS[index][2]
            rejected(lambda index=index, text=text, word=word: ui.allow_latin(
                "battle", index, japanese_rows[index], source_rows[index], text.replace(word, word.lower())))
            rejected(lambda index=index, text=text: ui.allow_latin(
                "battle", index, japanese_rows[index], source_rows[index], text + " HP"))
        assert not ui.allow_latin("battle", 20, japanese_rows[20], source_rows[20], "AP")
        rejected(lambda: kernel.edit_asset(project, 1, ko, font, {
            "battle": {20: (japanese_rows[20].raw, source_rows[20].raw, "AP")}}))
        rejected(lambda: ui.encode(44, "다음 레벨까지:" * 20, codes, metric))
        rejected(lambda: ui.encode(0, "경험치\n", codes, metric))
        rejected(lambda: ui.encode(0, "경험치{NEW}", codes, metric))
        assert ui.RARE_CODES == {"튜": b"\xf8\x14\x61", "험": b"\xf8\x14\xb5"}
        rebuilt = kernel.edit_asset(project, 1, ko, font, plans[1], defaults=True)[2]
        rows = kernel.strings(kernel.archive(rebuilt)[block].data, count)
        expected = {index: ui.encode(index, plans[1]["battle"][index][2], codes, metric) for index in ui.ROWS}
        assert all(rows[index].raw == value for index, value in expected.items())
        result["native_getter_cases"] = native_getter(ko.file(None, "SLPS_010.57")[1], kernel.archive(rebuilt), expected)
    result["native_dynamic_draw_cases"] = native_draw_calls(project)
    result.update({"source_editor_and_latin_guards": "passed", "concurrent_edit_guard": "passed",
                   "existing_user_rows_preserved": True, "original_english_AP20_untouched": True})
    return result


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    print(json.dumps(verify(Path(__file__).resolve().parents[3]), ensure_ascii=False, indent=2))
