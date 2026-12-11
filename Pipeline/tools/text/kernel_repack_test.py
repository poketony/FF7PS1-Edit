"""Read-only regressions for incomplete-tail and dictionary-window repacking."""
from hashlib import sha256
import json
from pathlib import Path
from struct import pack, unpack_from

import sys

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from common.disc import Disc, image_path
from font.psx_pages import dialogue_source, read_glyph_source
from text import kernel
from text.legacy_codebook import large_text_codes


def rejects(action):
    try:
        action()
    except ValueError:
        return
    raise AssertionError("unsafe or oversized kernel rewrite was accepted")


def guards():
    # Two valid strings and one original unterminated trailing-zero placeholder.
    data = pack("<3H", 6, 8, 12) + b"A\xffBCD\xff\0"
    entries = kernel.strings(data, 3)
    changes = {0: b"EFGH", 1: b"FGH"}
    result = kernel.compact_strings(len(data), entries, changes)
    assert result == pack("<3H", 6, 7, 12) + b"EFGH\xff\xff\0"
    assert kernel.replacements(data, entries, {}) == data
    rejects(lambda: kernel.compact_strings(len(data), entries, {2: b"Z"}))
    rejects(lambda: kernel.compact_strings(len(data), entries, changes, small=True))
    unknown = data[:-1] + b"Q"
    rejects(lambda: kernel.compact_strings(len(unknown), kernel.strings(unknown, 3), changes))
    multibyte = pack("<3H", 6, 8, 11) + b"A\xffBC\xff\0\0"
    rejects(lambda: kernel.compact_strings(len(multibyte), kernel.strings(multibyte, 3), changes))
    rejects(lambda: kernel.compact_strings(len(data), entries, {0: b"Q" * 100, 1: b"R" * 100}))
    complete = pack("<2H", 4, 6) + b"A\xffB\xff\xff"
    full = kernel.compact_strings(len(complete), kernel.strings(complete, 2), {0: b"CD"})
    assert [(e.raw, e.terminated) for e in kernel.strings(full, 2)] == [(b"CD", True), (b"B", True)]
    rejects(lambda: kernel.compact_strings(len(data), entries, {0: b"Z" * 20}, grow_complete=True))
    expanded = kernel.compact_strings(len(complete), kernel.strings(complete, 2),
                                      {0: b"Q" * 20}, grow_complete=True)
    assert len(expanded) > len(complete) and len(expanded) % 4 == 0
    assert [(e.raw, e.terminated) for e in kernel.strings(expanded, 2)] == [
        (b"Q" * 20, True), (b"B", True)]
    # STATMENU reads each position as two bytes, even for one-byte glyphs.
    status_codes = {"가": b"\x4c", "나": b"\xfa\x38"}
    status_labels = "가나 " * 18
    assert kernel.encode_status_glyphs(status_labels, status_codes) == b"\x4c\xe4\xfa\x38" * 18
    rejects(lambda: kernel.encode_status_glyphs(status_labels + "가", status_codes))
    rejects(lambda: kernel.encode_status_glyphs(status_labels, {**status_codes, "가": b"\xf9\x00"}))
    return {"unsafe_cases_rejected": 6, "shared_suffix_and_original_pointer_preserved": True,
            "no_op_unchanged": True, "complete_tables_still_supported": True,
            "complete_table_can_grow": True}


def native_getter(executable, chunks, expected, flags=0):
    from unicorn import Uc, UC_ARCH_MIPS, UC_MODE_MIPS32, UC_MODE_LITTLE_ENDIAN
    from unicorn import mips_const as reg

    base, stop, stack, gp = 0x80000000, 0x80008000, 0x801FF000, 0x80062B94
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
    preserved = tuple(getattr(reg, "UC_MIPS_REG_" + name) for name in
                      ("S0", "S1", "S2", "S3", "S4", "S5", "S6", "S7", "FP"))
    for (enum, index), raw in expected.items():
        canaries = {register: 0x13570000 + i for i, register in enumerate(preserved)}
        for register, value in canaries.items():
            cpu.reg_write(register, value)
        # Native enum13/14 maps to help table6/7 when A2 is zero.
        for name, value in (("A0", enum), ("A1", index), ("A2", flags), ("GP", gp),
                            ("SP", stack), ("RA", stop)):
            cpu.reg_write(getattr(reg, "UC_MIPS_REG_" + name), value)
        cpu.emu_start(0x80015224, stop, count=100_000)
        assert cpu.reg_read(reg.UC_MIPS_REG_PC) == stop
        assert cpu.reg_read(reg.UC_MIPS_REG_SP) == stack
        assert cpu.reg_read(reg.UC_MIPS_REG_GP) == gp
        assert all(cpu.reg_read(register) == value for register, value in canaries.items())
        pointer = cpu.reg_read(reg.UC_MIPS_REG_V0)
        assert bytes(cpu.mem_read(pointer - base, len(raw) + 1)) == raw + b"\xff", (enum, index)
    assert bytes(cpu.mem_read(0x80063524 - base, len(text))) == text
    return len(expected)


def verify(project):
    project = Path(project)
    human = project / "Pipeline/편집할 파일/INIT/KERNEL.BIN.json"
    sheet = project / "Pipeline/편집할 파일/INIT/WINDOW.BIN/작은 글꼴.png"
    protected = {path: sha256(path.read_bytes()).hexdigest() for path in (human, sheet)}
    plans = kernel.load_manifest(human)
    font = read_glyph_source(dialogue_source(project / "Pipeline"))
    report = {"guards": guards(), "discs": []}
    for number in (1, 2, 3):
        with image_path(project / "OriginalROM", number).open("rb") as stream:
            disc = Disc(stream)
            stock = disc.file("INIT", "KERNEL.BIN")[1]
            window = disc.file("INIT", "WINDOW.BIN")[1]
            executable = disc.file(None, f"SLPS_010.{56 + number}")[1]
        with image_path(project / "OriginalROM-JP", number).open("rb") as stream:
            japanese = Disc(stream).file("INIT", "WINDOW.BIN")[1]
        codes = large_text_codes(window, japanese, font, extended=True)
        chunks = kernel.archive(stock)
        updates, expected, tables = {}, {}, []
        for table, enum in (("key_item_help", 14), ("materia_help", 13)):
            block, count = kernel.TABLES[table]
            source = chunks[block].data
            entries = kernel.strings(source, count)
            changes = {i: b"".join(codes[c] for c in value)
                       for i, (_, _, value) in plans[number][table].items()}
            changed = {i: value for i, value in changes.items() if value != entries[i].raw}
            result = kernel.replacements(source, entries, changed, grow_complete=True)
            actual = kernel.strings(result, count)
            assert len(result) == len(source) or (len(result) > len(source) and len(result) % 4 == 0
                                                   and all(e.terminated for e in entries))
            assert [(e.raw, e.terminated) for e in actual] == [
                (changes[i], True) if i in changes else (e.raw, e.terminated)
                for i, e in enumerate(entries)]
            incomplete = [i for i, e in enumerate(entries) if not e.terminated]
            for i in incomplete:
                assert actual[i].start == entries[i].start and actual[i].used == entries[i].used
            if incomplete:
                assert result[-1:] == source[-1:]
            values = [changes.get(i, e.raw) + b"\xff" if e.terminated else b"\xff"
                      for i, e in enumerate(entries)]
            forward = kernel.compact_dictionary_strings(values)
            reverse = kernel.compact_dictionary_strings(values, reverse=True)
            tables.append({"table": table, "block_bytes": len(source), "all_entries_preserved": count,
                           "edited_indices": sorted(changed), "incomplete_pointers_preserved": incomplete,
                           "forward_packed_bytes": len(forward), "reverse_packed_bytes": len(reverse)})
            updates[block] = result
            expected.update({(enum, i): raw for i, raw in changes.items()})
        archive = kernel.replace_archive(stock, chunks, updates)
        revised = kernel.archive(archive)
        assert len(archive) == len(stock)
        assert all(a.encoded == b.encoded for i, (a, b) in enumerate(zip(chunks, revised, strict=True))
                   if i not in updates)
        cases = native_getter(executable, revised, expected)
        report["discs"].append({"disc": number, "tables": tables, "native_getter_cases": cases,
                                "other_25_members_byte_exact": True})
    assert protected == {path: sha256(path.read_bytes()).hexdigest() for path in protected}
    report.update(native_getter_cases=sum(row["native_getter_cases"] for row in report["discs"]),
                  human_translation_and_png_unchanged=True, file_writes=0)
    return report


if __name__ == "__main__":
    import argparse
    import sys
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", type=Path, default=Path(__file__).resolve().parents[3])
    print(json.dumps(verify(parser.parse_args().project), ensure_ascii=False, indent=2))
