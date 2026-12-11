"""Static UI source/encoding/layout and mixed-renderer CPU checks only."""

import gzip
import json
from copy import deepcopy
from pathlib import Path
from struct import pack, pack_into, unpack_from

from common.disc import Disc, image_path
from font import name_runtime, name_render, small_latin
from font.psx_pages import dialogue_source, read_glyph_source
from text import menu_catalog as menu


def verify(project, views=None):
    font = read_glyph_source(dialogue_source(project / "Pipeline"))
    evidence = menu.verify_evidence(project)
    runtime = name_runtime.runtime_metadata(0x80063704)
    _, wrappers = name_render.build(runtime)
    mixed = wrappers["equipment_mixed"]
    current_draw = {"current_small_draw": 0x80071000, "custom_button_draw_address": 0x80071100}
    reports = []
    for number in (1, 2, 3):
        with image_path(project / "OriginalROM", number).open("rb") as ks, image_path(project / "OriginalROM-JP", number).open("rb") as js:
            stock, jp = Disc(ks), Disc(js)
            window, japanese_window = stock.file("INIT", "WINDOW.BIN")[1], jp.file("INIT", "WINDOW.BIN")[1]
            from text.field_edits import native_codes
            native, _ = native_codes(window, japanese_window, font)
            charset = name_runtime.build_charset(native, dialogue_source(project / "Pipeline"), japanese_window)
            codes, metric = menu.font_context(window, japanese_window, font, {c: charset.codes[c] for c in menu.EXTENDED_MENU_GLYPHS})
            changed_assets = 0
            for asset in sorted({s.asset for s in menu.SLOTS}):
                path = menu.asset_path(asset, number)
                raw, reference = stock.file(*path)[1], jp.file(*path)[1]
                if asset == "BATTLE.X":
                    raw, reference = (gzip.decompress(data[8:]) for data in (raw, reference))
                current = bytearray(raw)
                if asset == "NAMEMENU.MNU":
                    for at, label in zip((0x8EAC, 0x8EB4, 0x8EBC), ("이전", "다음", "영숫자"), strict=True):
                        data = b"".join(codes[c] for c in label) + b"\xFF"
                        assert len(data) <= 8 and sum(metric[codes[c]] for c in label) <= 72
                        current[at:at + 8] = data.ljust(8, b"\0")
                current = bytes(current)
                view = menu.upgrade_view(asset, (views or {}).get(asset))
                assert all(row.keys() == {"일본어", "번역문"} and row["일본어"] == jp_text
                           for jp_text, row in view.items())
                assert menu.compile_view(asset, {k: row["번역문"] for k, row in view.items()}) == menu.compile_view(asset, view)
                complete = menu.apply_asset(asset, current, reference, raw, codes, metric, view, mixed, page_wrappers=wrappers, **current_draw)
                assert len(complete) == len(current)
                assert menu.apply_asset(asset, complete, reference, raw, codes, metric, view, mixed, page_wrappers=wrappers, **current_draw) == complete
                # Simulate menu_ui's already applied legacy rows, then add extras.
                partial = bytearray(current)
                owned = menu.legacy_offsets(asset)
                for slot in menu.slots(asset):
                    if slot.source_offset in owned:
                        partial[slot.offset:slot.offset + slot.size] = complete[slot.offset:slot.offset + slot.size]
                if asset == "ITEMMENU.MNU":
                    partial[0x3ED8:0x3EF0] = complete[0x3ED8:0x3EF0]
                    partial[0x14B0:0x14B4] = complete[0x14B0:0x14B4]
                assert menu.apply_asset(asset, bytes(partial), reference, raw, codes, metric, view,
                                        mixed, extras_only=True, page_wrappers=wrappers, **current_draw) == complete
                allowed = set()
                for (bonus_asset, _), (at, old_x, new_x) in menu.BONUS_LAYOUTS.items():
                    if bonus_asset == asset:
                        allowed.update(range(at, at + 4))
                for slot in menu.slots(asset):
                    if slot.font != "keep":
                        allowed.update(range(slot.offset, slot.offset + slot.size))
                for call in menu.CALLS.get(asset, ()):
                    at = menu._call_offset(asset, call, raw)
                    allowed.update(range(at, at + 4))
                if asset in ("EQIPMENU.MNU", "SHOPMENU.MNU"):
                    at = 0x225C if asset == "EQIPMENU.MNU" else 0x0828
                    allowed.update(range(at, at + 4))
                if asset == "ROOT":
                    at = menu._call_offset(asset, 0x800244B8, raw)
                    allowed.update(range(at, at + 4))
                    allowed.update(range(menu.ROOT_NOTICE_START, menu.ROOT_NOTICE_END))
                    for address, _, _ in menu.ROOT_NOTICE_POINTERS:
                        at = menu._call_offset(asset, address, raw)
                        allowed.update(range(at, at + 8))
                if asset in ("STATMENU.MNU", "FORMMENU.MNU"):
                    at = 0x09FC if asset == "STATMENU.MNU" else 0x0648
                    allowed.update(range(at, at + 4))
                if asset == "FORMMENU.MNU":
                    allowed.update(range(0x12C4, 0x12C8))
                if asset == "BATTLE.X":
                    allowed.update(range(0x4644C, 0x46474))
                    allowed.update(range(0x464B0, 0x464B4))
                if asset == "ITEMMENU.MNU":
                    allowed.update(range(0x14B0, 0x14B4))
                assert all(i in allowed for i, (a, b) in enumerate(zip(current, complete)) if a != b)
                for slot in menu.slots(asset):
                    if slot.font == "small":
                        before = raw[slot.offset:slot.offset + slot.size].split(b"\xFF", 1)[0].replace(b"\x3F", b"")
                        after = complete[slot.offset:slot.offset + slot.size].split(b"\xFF", 1)[0].replace(b"\x3F", b"")
                        if asset != "ROOT" and slot.japanese in ("ギル", "ギルUP"):
                            assert after == small_latin.encode_latin(slot.korean).replace(b"\x3F", b"")
                        else:
                            assert after == menu.encode(slot, menu.compile_view(asset, view)[slot.japanese], codes, metric)[0].split(b"\xFF", 1)[0].replace(b"\x3F", b""), (asset, slot.japanese)
                    if slot.japanese in ("MAXHP   %UP", "MAXMP   %UP"):
                        assert complete[slot.offset:slot.offset + slot.size] == raw[slot.offset:slot.offset + slot.size]
                    if slot.font == "keep":
                        assert complete[slot.offset:slot.offset + slot.size] == current[slot.offset:slot.offset + slot.size]
                # Protection is enforced before any binary patch is made.
                key = next(iter(view))
                tampered = deepcopy(view)
                tampered[key]["일본어"] += "改"
                try:
                    menu.compile_view(asset, tampered)
                except ValueError:
                    pass
                else:
                    raise AssertionError("edited Japanese source was accepted")
                english = next((s for s in menu.slots(asset) if not __import__("re").search("[ぁ-ヶ一-龯]", s.japanese)), None)
                if english:
                    # Public files expose Japanese keys only. Internal views
                    # include protected English to reproduce the original data.
                    public = project / "Pipeline/편집할 파일" / menu.edit_path(asset)
                    assert english.japanese not in json.loads(public.read_bytes())
                changed_assets += 1
            reports.append({"disc": number, "assets": changed_assets, "slots": len(menu.SLOTS)})
    assert {s.size for s in menu.slots("SAVEMENU.MNU") if s.offset in (0x1350C, 0x1352A)} == {30}
    # The former direct-12px shims below are no longer emitted. Current-codec
    # native8 hooks, dispatch arguments and command getters have their CPU
    # regression in current_small_test, including compressed BATTLE.X.
    from text.current_small_test import verify as verify_current
    cpu_report = verify_current(project)
    return {"static_catalogue": reports, "official_reference_keys": len(evidence), "current_renderer": cpu_report,
            "legacy_32_plus_extras": "passed", "source_english_and_edit_views": "protected",
            "slot_bytes_pixels_and_line_spacing": "passed", "human_files_written": False,
            "roms_or_ppfs_written": False, "gameplay_tested": False}


def verify_mixed(executable, window):
    from unicorn import Uc, UC_ARCH_MIPS, UC_MODE_MIPS32, UC_MODE_LITTLE_ENDIAN
    from unicorn import mips_const as reg
    from font.stage import window_sections
    base, gp, stack, stop, poly, ot = 0x80000000, 0x80070000, 0x801FE000, 0x801F0000, 0x80077DC8, 0x80095000
    address = 0x800A1000
    executable = small_latin.patch_menu_renderer(executable)
    cpu = Uc(UC_ARCH_MIPS, UC_MODE_MIPS32 | UC_MODE_LITTLE_ENDIAN)
    cpu.mem_map(0, 0x200000)
    load, size = unpack_from("<II", executable, 0x18)
    cpu.mem_write(load - base, executable[0x800:0x800 + size])
    code = menu.mixed_draw_program(address)
    assert len(code) == 68
    cpu.mem_write(address - base, code)
    runtime = name_runtime.runtime_metadata(0x80063704)
    draw_code, _ = name_render.build(runtime)
    resident = name_runtime.runtime_bytes(runtime["address"], 0, draw_code=draw_code)[0]
    cpu.mem_write(runtime["address"] - base, resident)
    cpu.mem_write(0xA0000, window_sections(window)[-1])
    cpu.mem_write(0x70628, pack("<I", 0x800A0000))
    saved = [getattr(reg, "UC_MIPS_REG_" + name) for name in
             ("S0", "S1", "S2", "S3", "S4", "S5", "S6", "S7", "FP")]
    canaries = {r: 0x12345600 + n for n, r in enumerate(saved)}
    def run(entry, source, data, xy=(100, 120), color=7):
        cpu.mem_write(gp - base, bytes(0x400))
        cpu.mem_write(gp + 0xB8 - base, b"\x40\x00")
        cpu.mem_write(gp + 0x2C0 - base, pack("<I", ot))
        cpu.mem_write(ot - base, pack("<I", 0xFFFFFF))
        cpu.mem_write(poly - base, bytes(4096))
        cpu.mem_write(0x62DA4, pack("<I", poly))
        cpu.mem_write(source - base, data + b"\xFF" * 256)
        for r, value in canaries.items():
            cpu.reg_write(r, value)
        for r, value in ((reg.UC_MIPS_REG_A0, xy[0]), (reg.UC_MIPS_REG_A1, xy[1]),
                         (reg.UC_MIPS_REG_A2, source), (reg.UC_MIPS_REG_A3, color),
                         (reg.UC_MIPS_REG_SP, stack), (reg.UC_MIPS_REG_GP, gp), (reg.UC_MIPS_REG_RA, stop)):
            cpu.reg_write(r, value & 0xFFFFFFFF)
        cpu.emu_start(entry, stop, count=100_000)
        assert cpu.reg_read(reg.UC_MIPS_REG_PC) == stop
        assert cpu.reg_read(reg.UC_MIPS_REG_SP) == stack
        assert all(cpu.reg_read(r) == value for r, value in canaries.items())
        end = unpack_from("<I", bytes(cpu.mem_read(0x62DA4, 4)))[0]
        return bytes(cpu.mem_read(poly - base, end - poly)), cpu.reg_read(reg.UC_MIPS_REG_V0)
    comparisons = 0
    for source in (0x800B0000, 0x801D8524, 0x801D8554, 0x801D8564, 0x801D8570, 0x801D8584, 0x801D8634, 0x801D61D3, 0x801D61E4, 0x801D6294):
        for value in range(256):
            raw = bytes((value, 255))
            assert run(address, source, raw) == run(menu.SMALL_DRAW, source, raw)
            comparisons += 1
    for source in (0x801D8574, 0x801D8594, 0x801D8630, 0x801D61D4, 0x801D61F4, 0x801D6290):
        for raw in (b"\xB4\xFF", b"\xFC\x58\xFF", b"\xFA\x11\xFB\x10\xFF"):
            assert run(address, source, raw) == run(menu.LARGE_DRAW, source, raw)
            comparisons += 1
    return {"bytes": len(code), "native_packet_comparisons": comparisons,
            "small_stat_slots_excluded": [0x801D8524, 0x801D8534, 0x801D8544, 0x801D8554, 0x801D8564],
            "arguments_callee_registers_and_stack": "preserved", "native_sdk_helpers": True}


def verify_bonuses(executable, window, assets, codes, metric):
    from unicorn import Uc, UC_ARCH_MIPS, UC_MODE_MIPS32, UC_MODE_LITTLE_ENDIAN
    from unicorn import mips_const as reg
    from font.stage import NATIVE_BANKS, native_fonts, window_sections
    from font.name_keyboard import letter_glyph

    base, gp, sp, stop, poly, ot = 0x80000000, 0x80070000, 0x801FE000, 0x80081000, 0x80077DC8, 0x80095000
    executable = small_latin.patch_menu_renderer(executable)
    cpu = Uc(UC_ARCH_MIPS, UC_MODE_MIPS32 | UC_MODE_LITTLE_ENDIAN)
    cpu.mem_map(0, 0x200000)
    load, size = unpack_from("<II", executable, 0x18)
    cpu.mem_write(load - base, executable[0x800:0x800 + size])
    runtime = name_runtime.runtime_metadata(0x80063704)
    draw_code, _ = name_render.build(runtime)
    resident = name_runtime.runtime_bytes(runtime["address"], 0, draw_code=draw_code)[0]
    cpu.mem_write(runtime["address"] - base, resident)
    cpu.mem_write(0xA0000, window_sections(window)[-1])
    cpu.mem_write(0x70628, pack("<I", 0x800A0000))
    large_banks = native_fonts(window)[1]
    small_pixels, _ = small_latin.atlas(window)
    raw_metric = {}
    offset = 0
    for label, _, _, _, count in NATIVE_BANKS:
        prefix = b"" if label == "base" else bytes.fromhex(label)
        raw_metric.update((prefix + bytes((i,)), value)
                          for i, value in enumerate(window_sections(window)[-1][offset:offset + count]))
        offset += count
    starts = {
        ("SHOPMENU.MNU", 0x61B4): 0x0734, ("SHOPMENU.MNU", 0x61C4): 0x0714,
        ("SHOPMENU.MNU", 0x60E4): 0x0754, ("SHOPMENU.MNU", 0x6104): 0x0774,
        ("SHOPMENU.MNU", 0x6114): 0x0794, ("SHOPMENU.MNU", 0x60F4): 0x07B4,
        ("EQIPMENU.MNU", 0x8554): 0x2168, ("EQIPMENU.MNU", 0x8564): 0x2148,
        ("EQIPMENU.MNU", 0x8484): 0x2188, ("EQIPMENU.MNU", 0x84A4): 0x21A8,
        ("EQIPMENU.MNU", 0x84B4): 0x21C8, ("EQIPMENU.MNU", 0x8494): 0x21E8,
    }
    rows = []
    for key, start in starts.items():
        asset, source_at = key
        slot = next(s for s in menu.slots(asset) if s.source_offset == source_at)
        text, number_x = menu.bonus_layout(slot, slot.korean, codes, metric)
        data, _ = menu.encode(slot, slot.korean, codes, metric)
        assert len(data) <= 16
        suffix_at = text.index("%UP")
        prefix_ink, suffix_ink, expected_positions = [], [], []
        cursor = 18
        for index, char in enumerate(text):
            if slot.font == "small":
                code = (small_latin.KO_CODES | small_latin.ESSENTIAL_SYMBOLS)[char]
                bitmap = small_latin.tile(small_pixels, code)
                draw_x, advance, width = cursor, 8, 8
            else:
                bitmap = letter_glyph(large_banks, codes[char])
                draw_x, advance, width = cursor + (raw_metric[codes[char]] >> 5), metric[codes[char]], 12
            expected_positions.append((draw_x, 152))
            occupied = [i % width for i, value in enumerate(bitmap) if value]
            if char == " ":
                assert not occupied, "the reserved numeric gap is not transparent"
            elif occupied:
                group = prefix_ink if index < suffix_at else suffix_ink
                group.append((draw_x + min(occupied), draw_x + max(occupied) + 1))
            cursor += advance
        prefix_right = max(right for left, right in prefix_ink)
        suffix_left = min(left for left, right in suffix_ink)
        assert prefix_right <= number_x and number_x + 21 <= suffix_left
        cpu.mem_write(0x1D0000, assets[asset])
        end = 0x801D07F0 if asset == "SHOPMENU.MNU" else 0x801D2224
        runs = 0
        for value in (0, 1, 9, 10, 99, 100, 255):
            cpu.mem_write(gp - base, bytes(0x400))
            cpu.mem_write(gp + 0xB8 - base, b"\x40\x00")
            cpu.mem_write(gp + 0x2C0 - base, pack("<I", ot))
            cpu.mem_write(ot - base, pack("<I", 0xFFFFFF))
            cpu.mem_write(poly - base, bytes(4096))
            cpu.mem_write(0x62DA4, pack("<I", poly))
            cpu.mem_write(0xB001B, bytes((value,)))
            pointer_at = 0x801D6D30 if asset == "SHOPMENU.MNU" else 0x801D8910
            cpu.mem_write(pointer_at - base, pack("<I", 0x800B0000))
            cpu.reg_write(reg.UC_MIPS_REG_SP, sp)
            cpu.reg_write(reg.UC_MIPS_REG_GP, gp)
            cpu.reg_write(reg.UC_MIPS_REG_RA, stop)
            cpu.emu_start(0x801D0000 + start, end, count=100_000)
            assert cpu.reg_read(reg.UC_MIPS_REG_PC) == end
            assert cpu.reg_read(reg.UC_MIPS_REG_SP) == sp
            limit = unpack_from("<I", bytes(cpu.mem_read(0x62DA4, 4)))[0]
            blob = bytes(cpu.mem_read(poly - base, limit - poly))
            at, labels, numbers = 0, [], []
            while at < len(blob):
                tag = unpack_from("<I", blob, at)[0]
                count = tag >> 24
                command = unpack_from("<I", blob, at + 4)[0] >> 24
                if command == 0x75:  # native fixed-size 8px textured sprite
                    labels.append(unpack_from("<hh", blob, at + 8))
                elif command == 0x65 and count == 4:
                    x, y = unpack_from("<hh", blob, at + 8)
                    width, height = unpack_from("<2H", blob, at + 16)
                    if (width, height) == (7, 8):
                        numbers.append((x, x + width, y))
                    else:
                        assert (width, height) == (12, 12)
                        labels.append((x, y))
                at += (count + 1) * 4
            assert at == len(blob)
            assert labels == expected_positions, (asset, source_at, labels, expected_positions)
            assert numbers and all(y == 152 for left, right, y in numbers)
            assert all(prefix_right <= left and right <= suffix_left for left, right, y in numbers)
            assert all(number_x <= left and right <= number_x + 21 for left, right, y in numbers)
            if value >= 100:
                assert len(numbers) == 3 and min(x for x, right, y in numbers) == number_x
                assert max(right for x, right, y in numbers) == number_x + 21
            runs += 1
        rows.append({"asset": asset, "label": slot.korean, "encoded_bytes": len(data),
                     "numeric_x": number_x, "numeric_right": number_x + 21,
                     "prefix_ink_right": prefix_right, "suffix_ink_left": suffix_left, "cases": runs})
    return {"rows": rows, "real_sdk_fragment_cases": sum(row["cases"] for row in rows),
            "three_7px_digits_and_percent_suffix": "no overlap"}


if __name__ == "__main__":
    import json
    print(json.dumps(verify(Path(__file__).resolve().parents[3]), ensure_ascii=False, indent=2))
