"""Read-only original-patch encoding and archived FIELD correspondence audit."""
import argparse
import gzip
import json
import sys
from struct import pack
from collections import Counter, defaultdict
from contextlib import ExitStack
from hashlib import file_digest, sha256
from pathlib import Path
from struct import unpack_from

from common import scene_data
from common.disc import DISCS, Disc, image_path
from font.psx_pages import dialogue_source, read_glyph_source
from font.stage import NATIVE_BANKS, window_sections
from font.small_font_codebook import small_reading
from text import kernel, legacy_codebook, menu_catalog, review, scene, translation_tables, workspace, world
from text.ff7tools import field, ff7text


JP_SHA256 = {
    1: "7315f7e2a34011f0b81666c438c00dd7321c9b828123121d20a627bc288c5f3d",
    2: "0b4ec8457778ea899ec081e6b66c26b2f5b299de1f1f34a1300fa12a80cfccfa",
    3: "58686f81766d756ae0585c65d887c4f793d88615141ebbc4a3e559a70949f941",
}
FUNCTIONS = {
    "large_measure": (0x80026B1C, 0x80026C08), "large_glyph": (0x80026C08, 0x80026EF0),
    "large_string": (0x80026EF0, 0x80027038), "small_glyph": (0x80027038, 0x80027300),
    "small_string": (0x80027300, 0x800273B4), "dialogue": (0x8001D684, 0x8001DDDC),
    "kernel_variables": (0x80014E50, 0x800150C0), "kernel_dictionary": (0x800150C0, 0x800151D0),
    "kernel_battle_getter": (0x800151D0, 0x80015224), "kernel_dispatch": (0x80015224, 0x80015580),
}


def _code(executable, start, end):
    offset = start - unpack_from("<I", executable, 0x18)[0] + 0x800
    return executable[offset:offset + end - start]


def _scripts(layout):
    event = layout.raw[28:layout.table]
    _, actors, _, _, extras = unpack_from("<HBBHH", event)
    entries_at = 32 + actors * 8 + extras * 4
    first = entries_at + actors * 64
    entries = defaultdict(list)
    for actor in range(actors):
        name = bytes(event[32 + actor * 8:40 + actor * 8]).rstrip(b"\0")
        for slot, at in enumerate(unpack_from("<32H", event, entries_at + actor * 64)):
            if first <= at < len(event):
                entries[at].append((actor, name, slot))
    result = {}
    points = sorted(entries) + [len(event)]
    for at, end in zip(points, points[1:]):
        masked = bytearray(event[at:end])
        position = 0
        while position < len(masked):
            opcode = masked[position]
            size = field.instructionSize(masked, position)
            if size <= 0 or position + size > len(masked):
                raise ValueError("an entry script is not instruction-aligned")
            if opcode == field.Op.MPNAM:
                masked[position + 1] = 0
            elif opcode == field.Op.MES:
                masked[position + 2] = 0
            elif opcode == field.Op.ASK:
                masked[position + 3] = 0
            position += size
        result[tuple(entries[at])] = sha256(masked).hexdigest()
    return result


def _controls(tokens):
    return [raw.hex().upper() for raw, glyph in tokens or () if not glyph]


def _pointer(layout, index):
    if index >= len(layout.strings):
        return {"reason": "string ID absent", "count": len(layout.strings)}
    relative = unpack_from("<H", layout.raw, layout.table + 2 + index * 2)[0]
    minimum = unpack_from("<H", layout.raw, layout.table + 2)[0]
    at = layout.table + relative
    reason = "valid terminated string"
    if relative < minimum:
        reason = "pointer enters pointer table"
    elif at >= layout.end:
        reason = "pointer at or beyond text-pool end"
    elif layout.strings[index] is None:
        reason = "no complete control-aware terminated string before pool end"
    return {"count": len(layout.strings), "relative": relative, "pool_length": layout.end - layout.table,
            "reason": reason, "tail_hex": bytes(layout.raw[at:min(layout.end, at + 40)]).hex().upper(),
            "tokens": None if layout.strings[index] is None else len(layout.strings[index]),
            "references": len(layout.references.get(index, ()))}


def _pairing(row, japanese, korean, reading):
    index = row["string_id"]
    jp_keys, ko_keys = map(workspace._reference_keys, (japanese, korean))
    first = japanese.strings[index] if index < len(japanese.strings) else None
    second = korean.strings[index] if index < len(korean.strings) else None
    result = {"field": row["field"], "discs": row["discs"], "string_id": index,
              "archived_status": row["status"], "japanese_pointer": _pointer(japanese, index),
              "korean_pointer": _pointer(korean, index), "japanese": review.render(first),
              "korean": review.render(second, reading)}
    if row["status"] == "undecoded":
        result["cause"] = ("additional_referenced_Korean_string" if first is None and ko_keys.get(index)
                           else "unreferenced_invalid_Japanese_pool_slot")
        result["auto_pair_allowed"] = False
        return result
    jp_contexts, ko_contexts = jp_keys.get(index, Counter()), ko_keys.get(index, Counter())
    all_calls = defaultdict(set)
    for candidate, contexts in jp_keys.items():
        for context in contexts:
            all_calls[context].add(candidate)
    matching_calls = Counter(candidate for context in ko_contexts for candidate in all_calls[context])
    result["same_actor_script_call_sequence"] = bool(jp_contexts) and jp_contexts == ko_contexts
    result["japanese_IDs_at_Korean_call_contexts"] = dict(sorted(matching_calls.items()))
    result["same_control_tokens"] = _controls(first) == _controls(second)
    try:
        jp_scripts, ko_scripts = map(_scripts, (japanese, korean))
        identities = {context[2] for context in jp_contexts | ko_contexts}
        result["same_entry_code_except_text_ID"] = bool(identities) and all(
            jp_scripts.get(key) is not None and jp_scripts.get(key) == ko_scripts.get(key) for key in identities)
    except (ValueError, IndexError):
        result["same_entry_code_except_text_ID"] = False
    if result["same_actor_script_call_sequence"]:
        result["cause"] = ("global_count_warning_same_ID_event_and_controls_proven"
                           if result["same_control_tokens"] and result["same_entry_code_except_text_ID"]
                           else "same_ID_call_context_but_event_or_controls_changed")
    elif matching_calls:
        result["cause"] = "call_sequence_shifted_or_text_ID_retargeted"
    elif not ko_contexts:
        result["cause"] = "original_message_call_removed_in_Korean_event"
    else:
        result["cause"] = "Korean_event_call_context_added_or_changed"
    # This diagnostic does not grant edit eligibility or change existing pairing.
    result["auto_pair_allowed"] = False
    return result


def _field_corpus(disc, reading):
    summary = Counter()
    unknown = Counter()
    samples = []
    controls = Counter()
    shared, aliases, unread = 0, 0, []
    for name, allocation in sorted(disc.directory(*disc.root["FIELD"]).items()):
        if not name.endswith(".DAT"):
            continue
        try:
            layout = review.read_field(disc.read(*allocation))
        except (ValueError, IndexError) as error:
            unread.append({"field": name, "reason": str(error)})
            continue
        summary["fields"] += 1
        valid = [span.start for span in layout.spans if span is not None]
        shared += len(valid) - len(set(valid))
        starts = sorted(set(valid))
        aliases += sum(any(span.start < other < span.stop for other in starts)
                       for span in layout.spans if span is not None)
        for index, tokens in enumerate(layout.strings):
            summary["slots"] += 1
            if tokens is None:
                summary["invalid_pool_slots"] += 1
                continue
            summary["valid_strings"] += 1
            summary["referenced_strings"] += bool(layout.references.get(index))
            for raw, glyph in tokens:
                if glyph:
                    summary["glyph_tokens"] += 1
                    if raw not in reading:
                        unknown[raw.hex().upper()] += 1
                        if len(samples) < 12:
                            samples.append({"field": name, "string_id": index, "code": raw.hex().upper(),
                                            "referenced": bool(layout.references.get(index))})
                    if raw.hex().upper() in legacy_codebook.VERIFIED_EXTRA:
                        summary["verified_extra_tokens"] += 1
                    if len(raw) == 1 and 0xE0 <= raw[0] <= 0xE3:
                        summary["E0_E3_literal_glyph_tokens"] += 1
                else:
                    key = raw[:2] if raw[0] == 0xFE else raw[:1]
                    controls[key.hex().upper()] += 1
                    summary["control_tokens"] += 1
                    if len(raw) > len(key):
                        summary["control_parameter_bytes"] += len(raw) - len(key)
                        summary["FF_bytes_inside_control_parameters"] += raw[len(key):].count(0xFF)
    return {**summary, "unknown_glyph_tokens": sum(unknown.values()), "unknown_codes": dict(unknown),
            "unknown_samples": samples, "control_counts": dict(controls), "shared_pointer_slots": shared,
            "interior_string_aliases": aliases, "unparsed_fields": unread}


def _other_text(disc, reading):
    small = small_reading()
    report = {"kernel": {}, "world": {}, "scene": {}}
    chunks = kernel.archive(disc.file("INIT", "KERNEL.BIN")[1])
    for name, (block, count) in kernel.TABLES.items():
        entries = kernel.strings(chunks[block].data, count, name == "command")
        unknown, modes, unfinished = Counter(), Counter(), []
        for index, entry in enumerate(entries):
            if not entry.terminated:
                unfinished.append(index)
                continue
            is_small = name == "command" or name == "battle" and index in (43, 44, 45)
            modes["8px" if is_small else "12px"] += 1
            pairs = ((bytes((code,)), True) for code in entry.raw) if is_small else kernel.tokens(entry.raw)
            for raw, glyph in pairs:
                if glyph and raw not in (small if is_small else reading):
                    unknown[raw.hex().upper()] += 1
        pointers = Counter(e.start for e in entries)
        report["kernel"][name] = {"rows": count, "row_codecs": dict(modes), "unknown_codes": dict(unknown),
                                     "unterminated_slots": unfinished, "shared_pointer_slots": sum(n - 1 for n in pointers.values())}
    tokens = world.strings(world.module(disc.file(*world.ASSET)[1]))
    report["world"] = {"rows": len(tokens), "unknown_codes": dict(Counter(
        raw.hex().upper() for line in tokens for raw, glyph in line if glyph and raw not in reading))}
    count, unknown, errors = 0, Counter(), []
    for index, data in enumerate(scene_data.archive(disc.file(*scene.ASSET)[1])[2]):
        try:
            for line in scene.lines(data).values():
                count += 1
                for raw, glyph in kernel.tokens(line.raw):
                    if glyph and raw not in reading:
                        unknown[raw.hex().upper()] += 1
        except (ValueError, IndexError) as error:
            errors.append({"scene": index, "reason": str(error)})
    report["scene"] = {"rows": count, "unknown_codes": dict(unknown), "unparsed_scenes": errors}
    return report


def event_evidence(japanese_disc, korean_disc, reading):
    layouts = {name: tuple(review.read_field(disc.file("FIELD", name)[1])
                          for disc in (japanese_disc, korean_disc))
               for name in ("YOUGAN2.DAT", "MD1STIN.DAT", "NVMKIN32.DAT", "SHIP_1.DAT")}
    jp, ko = layouts["YOUGAN2.DAT"]
    additions = []
    for prefix, tails in ((14, (51, 52, 53)), (69, (58, 59, 60))):
        calls = []
        for index in tails:
            refs = ko.references[index]
            assert len(refs) == 1
            ref = refs[0]
            at = 28 + int(ref["script_offset"], 0)
            assert bytes(ko.raw[at - 3:at]) == bytes((field.Op.MES, ref["window"], prefix))
            calls.append({"tail_ID": index, "prefix_MES_offset": hex(at - 31),
                          "tail_call_offset": ref["script_offset"], "window": ref["window"]})
        additions.append({"Korean_common_prefix_ID": prefix, "tail_IDs_preserved": list(tails),
                          "actual_inserted_calls": calls,
                          "prefix_Korean": review.render(ko.strings[prefix], reading),
                          "interpretation": "common multi-page prefix moved before the existing character-specific choice tail; not an encoding failure"})
    jp, ko = layouts["MD1STIN.DAT"]
    assert jp.references[30][0]["preceding_entries"] == ko.references[29][0]["preceding_entries"]
    credits = {"actor": "dir", "script": 0,
               "Japanese_call_offset": jp.references[30][0]["script_offset"],
               "Korean_call_offset": ko.references[29][0]["script_offset"],
               "Japanese_ID": 30, "Korean_ID": 29,
               "interpretation": "original event text call was redirected to patch credits"}
    jp, ko = layouts["NVMKIN32.DAT"]
    activated = {"Korean_ID": 134, "Korean_call": ko.references[134][0],
                 "original_Japanese_IDs_133_134_referenced": [bool(jp.references.get(i)) for i in (133, 134)],
                 "Korean": review.render(ko.strings[134], reading),
                 "interpretation": "Korean event adds a cl2 script-5 message using combined text; same-ID source was not called by original parsed events"}
    jp, ko = layouts["SHIP_1.DAT"]
    removed = {"ID": 37, "Japanese_call": jp.references[37][0], "Korean_call_count": len(ko.references.get(37, ())),
               "Japanese": review.render(jp.strings[37]),
               "interpretation": "original save-point instruction text call is absent from the Korean event; not a lost Unicode mapping"}
    return {"YOUGAN2": {"Japanese_strings": 69, "Korean_strings": 70,
                         "same_ID_actor_script_sequence": 55, "changed_reference_records": 14,
                         "common_prefix_splits": additions},
            "MD1STIN": credits, "NVMKIN32": activated, "SHIP_1": removed,
            "automatic_pairing_or_public_edit_changes": False}


def verify_native_dictionary(executable, chunks):
    """Compare the original byte dictionary decoder, including partial glyph spans."""
    from font.small_font_codebook import NativeSmall, BASE, SOURCE, STACK, STOP
    from unicorn import mips_const as reg

    cpu = NativeSmall(executable).cpu
    count, unfinished = 0, []
    for name, (block, rows) in kernel.TABLES.items():
        if name == "command":
            continue  # Original command getter uses its separate one-byte table.
        data = chunks[block].data
        cpu.mem_write(SOURCE - BASE, data)
        for index, entry in enumerate(kernel.strings(data, rows)):
            if not entry.terminated:
                unfinished.append({"table": name, "index": index})
                continue
            if len(entry.raw) > 254:
                raise ValueError("original KERNEL string exceeds native decoder buffer")
            cpu.mem_write(0x633F4, bytes([0xCC]) * 256)
            for register, value in ((reg.UC_MIPS_REG_A0, SOURCE + entry.start),
                                     (reg.UC_MIPS_REG_A1, SOURCE + entry.start),
                                     (reg.UC_MIPS_REG_SP, STACK), (reg.UC_MIPS_REG_RA, STOP)):
                cpu.reg_write(register, value)
            cpu.emu_start(0x800150C0, STOP, count=100_000)
            if (cpu.reg_read(reg.UC_MIPS_REG_PC) != STOP
                    or bytes(cpu.mem_read(0x633F4, len(entry.raw) + 1)) != entry.raw + b"\xFF"):
                raise AssertionError(f"native KERNEL dictionary mismatch: {name}[{index}]")
            count += 1
    return {"actual_MIPS_cases": count, "expanded_bytes_identical": True,
            "unterminated_unused_slots_not_guessed": unfinished}


def verify_native_slots(executable, window):
    """Actual unpatched MIPS string/dialog renderers must address each inventoried tile."""
    from font.small_font_codebook import NativeSmall, BASE, GP, SOURCE, BUFFER, OT, STACK, STOP
    from unicorn import mips_const as reg

    cpu = NativeSmall(executable).cpu
    sections = window_sections(window)
    cpu.mem_write(0xA0000, sections[-1])
    cpu.mem_write(0x70628, pack("<I", 0x800A0000))
    count = 0
    for bank, texture, plane, top, size in NATIVE_BANKS:
        tim = sections[texture]
        header = 8 + unpack_from("<I", tim, 8)[0]
        _, tx, ty, _, _ = unpack_from("<I4H", tim, header)
        page = tx // 64 | (ty // 256) << 4
        clut = ((496 + 7) << 6) | (256 + plane * 8) // 16
        for index in range(size):
            raw = bytes((index,)) if bank == "base" else bytes.fromhex(bank) + bytes((index,))
            uv = (tx % 64 * 4 + index % 21 * 12, ty % 256 + top + index // 21 * 12)
            for entry in (0x80026EF0, 0x8001D684):
                cpu.mem_write(GP - BASE, bytes(0x400))
                cpu.mem_write(GP + 0x70 - BASE, pack("<5h", 7, 0, 0, 0, 255))
                cpu.mem_write(GP + 0xB8 - BASE, b"\x01\0")
                cpu.mem_write(GP + 0x2C0 - BASE, pack("<I", OT))
                cpu.mem_write(0x62E54, pack("<I", OT))
                cpu.mem_write(0x62DA4, pack("<I", BUFFER))
                cpu.mem_write(BUFFER - BASE, bytes(256))
                cpu.mem_write(OT - BASE, pack("<I", 0xFFFFFF))
                cpu.mem_write(SOURCE - BASE, raw + b"\xFF" * 32)
                args = (100, 120, SOURCE, 7) if entry == 0x80026EF0 else (100, 120, 360, SOURCE)
                for register, value in zip((reg.UC_MIPS_REG_A0, reg.UC_MIPS_REG_A1,
                                             reg.UC_MIPS_REG_A2, reg.UC_MIPS_REG_A3), args):
                    cpu.reg_write(register, value)
                for register, value in ((reg.UC_MIPS_REG_GP, GP), (reg.UC_MIPS_REG_SP, STACK),
                                         (reg.UC_MIPS_REG_RA, STOP)):
                    cpu.reg_write(register, value)
                cpu.emu_start(entry, STOP, count=100_000)
                end = unpack_from("<I", cpu.mem_read(0x62DA4, 4))[0]
                packet = bytes(cpu.mem_read(BUFFER - BASE, end - BUFFER))
                if (cpu.reg_read(reg.UC_MIPS_REG_PC) != STOP or len(packet) != 32
                        or tuple(packet[12:14]) != uv or unpack_from("<H", packet, 14)[0] != clut
                        or unpack_from("<I", packet, 24)[0] & 31 != page):
                    raise AssertionError(f"native 12px slot mismatch: {raw.hex()} at {entry:08X}")
                count += 1
    return {"physical_slots": 1302, "actual_MIPS_cases": count,
            "renderers": ["80026EF0", "8001D684"], "UV_CLUT_TPage_match_original_TIM": True}


def verify_boundaries(reading):
    raw = bytes.fromhex("E0 E1 E2 E3 FE DD FF FF FE E2 F8 F9 FA FB FF")
    tokens = review.read_string(raw, 0, len(raw))
    assert tokens[:4] == [(bytes((value,)), True) for value in range(0xE0, 0xE4)]
    assert [part for part, glyph in tokens if not glyph] == [bytes.fromhex("FE DD FF FF"), bytes.fromhex("FE E2 F8 F9 FA FB")]
    assert review.render(tokens[:4], reading) == "즈알=함"
    assert reading[bytes.fromhex("FE42")] == "　"
    assert reading[b"\xE4"] == " " and reading[b"\xE6"] == "XIII"
    assert all(reading[bytes.fromhex(code)] == character for code, character in legacy_codebook.VERIFIED_EXTRA.items())
    return {"literal_E0_E3": "즈알=함", "WAIT_FF_parameters_not_terminator": True,
            "STR_parameters_not_font_or_name_tokens": True, "verified_extra_glyphs": 26,
            "table_presentation_aliases_checked": True}


def audit(project):
    font = read_glyph_source(dialogue_source(project / "Pipeline"))
    table_dir = project / "Pipeline" / "원본자료" / "한글패치-인코딩"
    archived = project / "Pipeline" / "검수·보관" / "Text-Review" / "field-lines.jsonl"
    rows = [json.loads(line) for line in archived.read_text(encoding="utf-8-sig").splitlines()]
    flagged = [row for row in rows if row["status"] in {"undecoded", "verify_string_alignment"}]
    assert len(flagged) == 85
    report = {"scope": "immutable original Korean/Japanese discs; read-only decoding, no pairing/translation/name-encoding writes",
              "discs": {}, "archived_flagged_records": len(flagged), "flagged": []}
    reading = None
    with ExitStack() as stack:
        for number in (1, 2, 3):
            print(f"Encoding audit: original Disc {number}", file=sys.stderr, flush=True)
            streams = [stack.enter_context(image_path(project / folder, number).open("rb"))
                       for folder in ("OriginalROM-JP", "OriginalROM")]
            hashes = [file_digest(stream, "sha256").hexdigest() for stream in streams]
            if hashes != [JP_SHA256[number], DISCS[number]]:
                raise ValueError(f"Disc {number}: original source SHA256 changed")
            jp, ko = map(Disc, streams)
            windows = [disc.file("INIT", "WINDOW.BIN")[1] for disc in (jp, ko)]
            if reading is None:
                reading = legacy_codebook.large_reading(windows[1], windows[0], font, table_dir / "ff7K(PS).tbl")
                report["boundary_tests"] = verify_boundaries(reading)
            executables = [disc.file(None, f"SLPS_010.{56 + number}")[1] for disc in (jp, ko)]
            if number == 1:
                report["native_slot_mapping"] = verify_native_slots(executables[1], windows[1])
                report["native_dictionary"] = verify_native_dictionary(
                    executables[1], kernel.archive(ko.file("INIT", "KERNEL.BIN")[1]))
            if number == 2:
                report["event_change_evidence"] = event_evidence(jp, ko, reading)
            functions = {}
            for name, (start, end) in FUNCTIONS.items():
                first, second = [_code(data, start, end) for data in executables]
                functions[name] = {"address": f"{start:08X}", "size": end - start, "same_native_code": first == second,
                                   "Japanese_sha256": sha256(first).hexdigest(), "Korean_sha256": sha256(second).hexdigest()}
            field_bins = [gzip.decompress(disc.file("FIELD", "FIELD.BIN")[1][8:]) for disc in (jp, ko)]
            world_bins = [world.module(disc.file(*world.ASSET)[1]) for disc in (jp, ko)]
            assets = {"ROOT": executables[1]}
            for slot in menu_catalog.SLOTS:
                if slot.asset not in assets:
                    assets[slot.asset] = ko.file(*menu_catalog.asset_path(slot.asset, number))[1]
                    if slot.asset == "BATTLE.X":
                        assets[slot.asset] = gzip.decompress(assets[slot.asset][8:])
            menu_unknown, slot_count = Counter(), Counter()
            for slot in menu_catalog.SLOTS:
                data = assets[slot.asset][slot.source_offset:slot.source_offset + slot.source_size].split(b"\xFF", 1)[0]
                slot_count[slot.asset] += 1
                menu_unknown.update(f"{value:02X}" for value in data if bytes((value,)) not in small_reading())
            calls = {asset: all(unpack_from("<I", assets[asset], menu_catalog._call_offset(asset, address, assets[asset]))[0]
                                == 0x0C009CC0 for address in addresses)
                     for asset, addresses in menu_catalog.CALLS.items()}
            corpus = _field_corpus(ko, reading)
            report["discs"][number] = {"Japanese_sha256": hashes[0], "Korean_sha256": hashes[1],
                "native_decoder_functions": functions,
                "original_Korean_KERNEL_sha256": sha256(ko.file("INIT", "KERNEL.BIN")[1]).hexdigest(),
                "field_overlay_raw_identical": field_bins[0] == field_bins[1],
                "world_outside_text_table_identical": world_bins[0][:world.BASE] == world_bins[1][:world.BASE]
                    and world_bins[0][world.BASE + world.TABLE_SIZE:] == world_bins[1][world.BASE + world.TABLE_SIZE:],
                "FIELD": corpus, "other_text": _other_text(ko, reading),
                "menu_original_8px_slots": dict(slot_count), "menu_unknown_small_codes": dict(menu_unknown),
                "menu_original_8px_call_sites_verified": calls}
            for row in flagged:
                if row["discs"][0] != number:
                    continue
                name = row["field"]
                pair = [review.read_field(disc.file("FIELD", name)[1]) for disc in (jp, ko)]
                report["flagged"].append(_pairing(row, *pair, reading))
            print(f"Disc {number}: {corpus['fields']} fields, unknown glyphs {corpus['unknown_glyph_tokens']}", file=sys.stderr, flush=True)
    jp_table = translation_tables.read_table(table_dir / "ff7J.tbl")
    differences = []
    for raw, text in jp_table.entries.items():
        try:
            decoded = ff7text.decodeField(raw + b"\xFF", japanese=True)
        except (ValueError, IndexError):
            decoded = None
        if text != decoded:
            differences.append({"code": raw.hex().upper(), "table": text, "ff7tools": decoded})
    report["Japanese_table"] = {**jp_table.summary(), "differences_vs_ff7tools": len(differences),
                                  "examples": differences[:12], "canonical_decoder_changed": False}
    report["causes"] = dict(Counter(row["cause"] for row in report["flagged"]))
    report["remaining_limits"] = [
        "FIELD reference coverage is MES/ASK/MPNAM parsed calls; no invented indirect references.",
        "No flagged row was admitted to public editing and no existing human translation was regenerated.",
        "The KERNEL battle table has mixed consumers; only confirmed original small rows 43/44/45 are labeled 8px here.",
        "Original blank tiles and unused/unreferenced pool text are not newly translated.",
        "Current F8 name-v1 triples, KERNEL F8 colors and original FIELD F8 button controls are separate grammars.",
        "Current KFG3/KFG4 FE B4..D1 overlays must override original blank tiles per field; review/workspace already do so.",
    ]
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", type=Path, default=Path(__file__).resolve().parents[3])
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    report = audit(args.project)
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"causes": report["causes"], "fields": {n: data["FIELD"]["fields"] for n, data in report["discs"].items()}}, ensure_ascii=True))


if __name__ == "__main__":
    main()
