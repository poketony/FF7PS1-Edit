"""Read actual prepared disc bytes back against current public translation inputs."""
from collections import defaultdict
import json
import re
from struct import unpack_from
from unicodedata import normalize

from build.stage import PPF_HEADER
from common.disc import PatchedDisc
from common import scene_data
from font import field_runtime
from text import workspace, field_edits, field_layout, review, kernel, kernel_ui, menu_ui, scene, world, tutorial
from text.legacy_codebook import large_text_codes


def compact(value):
    return re.sub(r"\s+", "", normalize("NFC", value))


def verify(project, prepared):
    edited = project / "Pipeline/편집할 파일"
    metadata = project / "Pipeline/tools/text/metadata/FIELD"
    scalar = {"kernel": kernel.load_manifest(edited / "INIT/KERNEL.BIN.json"),
              "scene": scene.load_manifest(edited / "BATTLE/SCENE.BIN.json"),
              "world": world.load_manifest(edited / "WORLD/WORLD.BIN.json")}
    result = []
    with workspace.Sources(project) as sources:
        for number in (1, 2, 3):
            jp, ko, _, native, reading, lookup, _ = sources.disc(number)
            codes = large_text_codes(ko.file("INIT", "WINDOW.BIN")[1], jp.file("INIT", "WINDOW.BIN")[1],
                                     sources.font, project / "Pipeline/원본자료/한글패치-인코딩/ff7K(PS).tbl", extended=True)
            source, records = prepared[number]
            assert source.resolve() == sources.project.joinpath("OriginalROM", source.name).resolve()
            with source.open("rb") as stream:
                disc = PatchedDisc(stream, PPF_HEADER + records)
                widths = menu_ui.advances(disc.file("INIT", "WINDOW.BIN")[1])
                font = field_edits.with_japanese_capitals(sources.font, jp.file("INIT", "WINDOW.BIN")[1])
                extended = dict(zip(font[0], font[2], strict=True)) if 13 in font[2] else {}
                counts = {"disc": number, "field_texts": 0, "tutorial_messages": 0,
                          "tutorial_blocks": 0, "kernel_texts": 0, "scene_texts": 0, "world_texts": 0}
                for path in sorted(metadata.glob("*.json")):
                    meta = json.loads(path.read_text(encoding="utf-8"))
                    view = workspace.read_view(workspace.field_path(edited / "FIELD", path.stem))
                    entries = workspace.compile_view(view, meta, path.name)
                    active = {key: info for key, info in meta["rows"].items()
                              if info.get("emit", True) and number in info["seed"]["discs"]}
                    if not active:
                        continue
                    name = path.name[:-5]
                    original, base, _, _, _ = sources.field(number, name)
                    actual = review.read_field(disc.file("FIELD", name)[1])
                    glyph_reading = reading | {raw: char for char, raw in native.items()}
                    added = field_runtime.read_field_glyphs(actual.raw, lookup)
                    glyph_reading |= added
                    assert actual.references == base.references, (number, name, "event/message reference changed")
                    # Window operands may grow; all remaining event bytes must be identical.
                    event = bytearray(actual.raw[28:actual.table])
                    before = bytearray(base.raw[28:base.table])
                    assert len(event) == len(before), (number, name, "event offsets moved")
                    indices = set()
                    for seed in entries:
                        if number not in seed["discs"] or "tutorial_block" in seed:
                            continue
                        indices.add(seed["string_id"])
                        for size in seed.get("window_sizes", []):
                            if number not in size.get("discs", seed["discs"]):
                                continue
                            at = size["offset"] - 28
                            assert event[at:at + 6] == before[at:at + 6]
                            event[at + 6:at + 10] = before[at + 6:at + 10]
                        if seed.get("window_size") or seed.get("window_width"):
                            for ref in base.references.get(seed["string_id"], ()):
                                attached = review.adjacent_window(base, ref)
                                assert attached is not None
                                at = attached[0] - 28
                                event[at + 6:at + 10] = before[at + 6:at + 10]
                    if event != before:
                        metric = widths | {code: (extended[char] & 31) + (extended[char] >> 5)
                                           for code, char in added.items() if char in extended}
                        raw = {index: bytes(actual.raw[span]) for index, span in enumerate(actual.spans)
                               if span is not None and index in base.references}
                        # Use fully rendered text for measurements, while preserving the
                        # exact set of input indices that triggered automatic sizing.
                        expected = [
                            field_layout.resize_ordinary(
                                base, {index: data for index, data in raw.items() if index in indices},
                                metric, added, {}, set(), f"Disc {number} {name}",
                                align_quotes=align, edited=indices)
                            for align in (False, True)
                        ]
                        for address in {offset for candidate in expected for offset in candidate}:
                            at = address - 28
                            if event[at:at + 2] == before[at:at + 2]:
                                continue
                            original = unpack_from("<H", before, at)[0]
                            options = {candidate.get(address, original) for candidate in expected}
                            assert unpack_from("<H", event, at)[0] in options, (number, name, address, options)
                            event[at:at + 2] = before[at:at + 2]
                    # Extra-section pointers can move when the text pool grows.
                    extra_at = base.extras_at - 28
                    event[extra_at:extra_at + len(base.extras) * 4] = before[extra_at:extra_at + len(base.extras) * 4]
                    assert event == before, (number, name, "unexpected script/event edit")
                    blocks = defaultdict(dict)
                    for key, info in active.items():
                        seed = info["seed"]
                        if "tutorial_block" in seed:
                            blocks[seed["tutorial_block"]][seed["tutorial_index"]] = view[key]["번역문"]
                            continue
                        index = seed["string_id"]
                        rendered = review.render(actual.strings[index], glyph_reading)
                        aliases = workspace._aliases(review.render(original.strings[index]), info["japanese"])
                        rendered = workspace._visible(rendered, aliases)
                        wanted = view[key]["번역문"]
                        assert compact(rendered) == compact(wanted), (number, name, key, rendered, wanted)
                        counts["field_texts"] += 1
                    if blocks:
                        jp_blocks = tutorial.extra_blocks(original.raw)[3]
                        actual_blocks = tutorial.extra_blocks(actual.raw)[3]
                        for block, texts in blocks.items():
                            a, b = tutorial.commands(jp_blocks[block]), tutorial.commands(actual_blocks[block])
                            assert [(op, arg) for op, arg in a if op not in (tutorial.TEXT, tutorial.WINDOW)] == [
                                (op, arg) for op, arg in b if op not in (tutorial.TEXT, tutorial.WINDOW)]
                            rendered = "".join(review.render(review.read_string(raw + b"\xff", 0, len(raw) + 1),
                                                             glyph_reading) for op, raw in b if op == tutorial.TEXT)
                            wanted = "".join(texts[i] for i in sorted(texts))
                            assert compact(rendered) == compact(wanted), (number, name, block, rendered, wanted)
                            counts["tutorial_messages"] += len(texts)
                            counts["tutorial_blocks"] += 1
                chunks = kernel.archive(disc.file("INIT", "KERNEL.BIN")[1])
                for table, rows in scalar["kernel"].get(number, {}).items():
                    block, count = kernel.TABLES[table]
                    actual = kernel.strings(chunks[block].data, count, small=table == "command")
                    for index, (_, _, text) in rows.items():
                        if table == "command" or kernel_ui.is_ui(table, index):
                            continue  # The small-font path is checked separately by name_build_test.
                        prefix = "{COLOR 02}"
                        wanted = (b"\xf8\x02" + b"".join(codes[c] for c in text[len(prefix):])
                                  if text.startswith(prefix) else b"".join(codes[c] for c in text))
                        assert actual[index].raw == wanted, (number, table, index)
                        counts["kernel_texts"] += 1
                scenes = scene_data.archive(disc.file("BATTLE", "SCENE.BIN")[1])[2]
                for index, rows in scalar["scene"].get(number, {}).items():
                    actual = scene.lines(scenes[index])
                    for key, (japanese, stock, text) in rows.items():
                        wanted = scene.encode(text, japanese, codes, str(key))
                        if key[0] == "enemy":
                            wanted += stock[len(stock.rstrip(b"\xe4")):]
                        assert actual[key].raw == wanted, (number, index, key)
                        counts["scene_texts"] += 1
                actual = world.strings(world.module(disc.file("WORLD", "WORLD.BIN")[1]))
                world_codes, world_reading, _ = world.fonts(ko.file("INIT", "WINDOW.BIN")[1], jp.file("INIT", "WINDOW.BIN")[1], sources.font)
                for index, (japanese, _, text) in scalar["world"].get(number, {}).items():
                    source_tokens = review.read_string(japanese + b"\xff", 0, len(japanese) + 1)
                    wanted = world.encode(text, source_tokens, world_codes, str(index))
                    decoded = world.display(actual[index], world_reading)
                    assert compact(decoded) == compact(text), (number, index, decoded, text)
                    counts["world_texts"] += 1
                result.append(counts)
                print("Translation readback verified", counts, flush=True)
            sources.clear_fields()
    return result
