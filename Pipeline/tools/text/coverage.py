"""On-demand source coverage audit. This is not part of a normal rebuild."""
import argparse
from collections import Counter
import gzip
from hashlib import sha256
import json
from pathlib import Path
import sys
from unicodedata import normalize

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from common.disc import Disc, image_path
from common import scene_data
from text import chocobo, default_names, field_edits, kernel, menu_catalog, review, scene, tutorial, workspace, world
from text.ff7tools import ff7text


def input_path(project, relative, overlay=None):
    path = overlay / relative if overlay is not None else None
    return path if path is not None and path.is_file() else project / relative


def has_japanese(text):
    return bool(text and review.JAPANESE.search(normalize("NFKC", review.CONTROL.sub("", text))))


def field_rows(project, overlay=None):
    covered = set()
    for path in workspace.field_paths(project / "Pipeline/편집할 파일/FIELD"):
        meta = workspace.metadata_path(path).relative_to(project)
        metadata = json.loads(input_path(project, meta, overlay).read_bytes())
        if metadata.get("unreferenced"):
            continue
        for row in metadata["rows"].values():
            seed = row["seed"]
            if "string_id" in seed:
                covered.update((disc, seed["field"], seed["string_id"]) for disc in seed["discs"])
    if overlay is not None:
        # A recovered field need not have had an editor file before this audit.
        for path in (overlay / "Pipeline/tools/text/metadata/FIELD").glob("*.json"):
            metadata = json.loads(path.read_bytes())
            if metadata.get("unreferenced"):
                continue
            for row in metadata["rows"].values():
                seed = row["seed"]
                if "string_id" in seed:
                    covered.update((disc, seed["field"], seed["string_id"]) for disc in seed["discs"])
    return covered


def executable_coverage(number, japanese, project, overlay=None):
    counts, missing = Counter(), []
    catalogue = {(slot.asset, slot.source_offset): slot for slot in menu_catalog.SLOTS}
    owners = {}
    for owner in menu_catalog.EXTRA_TABLES["source_table_owners"]:
        for index in range(owner["count"]):
            owners[owner["asset"], owner["offset"] + index * owner["size"]] = owner
    for asset in menu_catalog.EXTRA_TABLES["source_tables"]:
        name = asset["asset"]
        key = menu_catalog.asset_path(name, number) if name != "CHOCOBO.BIN" else ("MINI", name)
        raw = japanese.file(*key)[1]
        if raw[8:11] == b"\x1f\x8b\x08":
            raw = gzip.decompress(raw[8:])
        for table in asset["tables"]:
            for index in range(table["count"]):
                at = table["offset"] + index * table["size"]
                data = raw[at:at + table["size"]]
                owner = owners.get((name, at))
                if owner and owner.get("prefix_bytes"):
                    data = data[owner["prefix_bytes"]:]
                text = ff7text.decodeKernel(data, japanese=True)
                counts["source_slots"] += 1
                if not has_japanese(text):
                    counts["original_english_or_empty"] += 1
                    continue
                slot = catalogue.get((name, at))
                if slot:
                    path = input_path(project, Path("Pipeline/편집할 파일") / menu_catalog.edit_path(name), overlay)
                    view = json.loads(path.read_bytes())
                    if slot.japanese not in view:
                        missing.append({"disc": number, "asset": name, "offset": at,
                                        "japanese": text, "reason": "editor key missing"})
                    else:
                        counts["editable_catalogue"] += 1
                elif owner:
                    path = input_path(project, Path("Pipeline/편집할 파일") / owner["view"], overlay)
                    if not path.is_file():
                        missing.append({"disc": number, "asset": name, "offset": at,
                                        "japanese": text, "reason": "owning editor missing"})
                    else:
                        counts["other_build_owner"] += 1
                else:
                    missing.append({"disc": number, "asset": name, "offset": at,
                                    "japanese": text, "reason": "no build owner"})
    return {"disc": number, **counts, "uncovered": missing}


def unused_rows(project, overlay=None):
    view = project / "Pipeline/편집할 파일/FIELD" / workspace.UNUSED_FIELD
    metadata = input_path(project, workspace.metadata_path(view).relative_to(project), overlay)
    if not metadata.is_file():
        return {}
    result = {}
    for info in json.loads(metadata.read_bytes())["rows"].values():
        seed = info["seed"]
        for copy in seed["copies"]:
            entry = seed | copy
            for number in entry["discs"]:
                key = number, entry["field"], entry["string_id"]
                if key in result:
                    raise ValueError(f"duplicate unused source: {key}")
                result[key] = (entry["japanese_hex"], entry["patched_hex"])
    return result


def field_coverage(number, japanese, korean, covered, tutorials, unused, prepared):
    counts, missing = Counter(), []
    called_texts, uncalled_texts = set(), Counter()
    repurposed = []
    for name in sorted(japanese.directory(*japanese.root["FIELD"])):
        if not name.endswith(".DAT"):
            continue
        raw = japanese.file("FIELD", name)[1]
        try:
            layout = review.read_field(raw)
        except (ValueError, IndexError) as error:
            excluded = menu_catalog.EXTRA_TABLES["non_event_fields"].get(name)
            if excluded and sha256(raw).hexdigest() == excluded["sha256"]:
                counts["non_event_assets"] += 1
            else:
                missing.append({"disc": number, "field": name,
                                "reason": f"unclassified event parse failure: {error}"})
            continue
        counts["event_assets"] += 1
        if layout.warning:
            missing.append({"disc": number, "field": name,
                            "reason": f"incomplete event opcode parse: {layout.warning}"})
        target = None
        for index, tokens in enumerate(layout.strings):
            text = review.render(tokens)
            if has_japanese(text) and index not in layout.references:
                uncalled_texts[text] += 1
                key = number, name, index
                if key in covered:
                    continue
                if target is None:
                    target = review.read_field(korean.file("FIELD", name)[1])
                if target.references.get(index):
                    repurposed.append({"field": name, "index": index,
                                       "reason": "Korean-only event repurposes the unused JP slot"})
                elif key not in unused:
                    missing.append({"disc": number, "field": name, "index": index,
                                    "japanese": text, "reason": "unused text has no editor row"})
                elif (review.join_bytes(tokens), review.join_bytes(target.strings[index])) != unused[key]:
                    missing.append({"disc": number, "field": name, "index": index,
                                    "reason": "unused editor source bytes differ"})
                else:
                    counts["unused_editor_copies"] += 1
        if layout.extras:
            for block, extra in enumerate(tutorial.extra_blocks(layout.raw)[3]):
                if extra.startswith(b"AKAO"):
                    counts["music_extra_blocks"] += 1
                    continue
                try:
                    commands = tutorial.commands(extra)
                except ValueError as error:
                    missing.append({"disc": number, "field": name, "block": block,
                                    "reason": f"unclassified extra block: {error}"})
                    continue
                index = 0
                western = any(entry["field"] == name and entry["block"] == block
                              and entry["sha256"] == sha256(extra).hexdigest()
                              for entry in menu_catalog.EXTRA_TABLES["western_tutorials"])
                for op, value in commands:
                    if op != tutorial.TEXT:
                        continue
                    text = ff7text.decodeKernel(value + b"\xff", japanese=not western)
                    if has_japanese(text):
                        counts["tutorial_japanese_lines"] += 1
                        if (number, name, block, index) not in tutorials:
                            missing.append({"disc": number, "field": name, "block": block,
                                            "index": index, "japanese": text, "reason": "no tutorial editor row"})
                    else:
                        counts["tutorial_original_english"] += 1
                    index += 1
        for index, calls in layout.references.items():
            tokens = layout.strings[index] if index < len(layout.strings) else None
            source = review.render(tokens)
            if tokens is None:
                missing.append({"disc": number, "field": name, "index": index,
                                "reason": "called source string is unreadable"})
            elif has_japanese(source):
                called_texts.add(source)
                counts["called_japanese_entries"] += 1
                counts["message_calls"] += len(calls)
                if (number, name, index) not in covered:
                    missing.append({"disc": number, "field": name, "index": index,
                                    "japanese": source, "reason": "no editor row"})
            else:
                counts["original_english_or_controls"] += 1
        # TIN_2..4 fetch status text indirectly, without MES/ASK/MPNAM.
        for field_name, index in field_edits.INDIRECT_STATUS_MESSAGES:
            if name == field_name and has_japanese(review.render(layout.strings[index])):
                called_texts.add(review.render(layout.strings[index]))
                counts["indirect_japanese_entries"] += 1
                if (number, name, index) not in covered:
                    missing.append({"disc": number, "field": name, "index": index,
                                    "reason": "indirect status has no editor row"})
        # Inspect actual Korean event calls too: the old patch sometimes added
        # a call to a Japanese slot that the Japanese events never referenced.
        active = review.read_field(field_edits.restore_split_messages(
            name, prepared.get(name) or korean.file("FIELD", name)[1]))
        for index in active.references.keys() - layout.references.keys():
            if not has_japanese(review.render(layout.strings[index])):
                continue
            composite = field_edits.legacy_composite(number, name, index, layout, active)
            if composite is None or (number, name, index) not in covered:
                missing.append({"disc": number, "field": name, "index": index,
                                "reason": "Korean-only event call has no verified editor mapping"})
            else:
                counts["korean_only_composite_entries"] += 1
    return {"disc": number, **counts,
            "uncalled_japanese_pool_copies": sum(uncalled_texts.values()),
            "uncalled_variants_not_called_elsewhere": len(uncalled_texts.keys() - called_texts),
            "legacy_repurposed_slots": repurposed,
            "uncovered": missing}


def editor_keys(project, overlay=None):
    covered = {kind: set() for kind in workspace.KINDS.values()}
    tutorials = set()
    for relative, kind in workspace.KINDS.items():
        path = project / "Pipeline/편집할 파일" / relative
        metadata = json.loads(input_path(project, workspace.metadata_path(path).relative_to(project), overlay).read_bytes())
        for info in metadata["rows"].values():
            seed = info["seed"]
            for disc in seed.get("discs", (1, 2, 3)):
                if kind == "kernel":
                    key = disc, seed["table"], seed["index"]
                elif kind == "scene":
                    key = disc, seed["scene"], seed["kind"], seed["slot"], seed["actor"], seed["script"]
                elif kind == "world":
                    key = disc, seed["index"]
                else:
                    key = disc, seed.get("kind", "racer"), seed["index"]
                covered[kind].add(key)
    for path in workspace.field_paths(project / "Pipeline/편집할 파일/FIELD"):
        meta = workspace.metadata_path(path).relative_to(project)
        for info in json.loads(input_path(project, meta, overlay).read_bytes())["rows"].values():
            seed = info["seed"]
            if "tutorial_block" in seed:
                tutorials.update((disc, seed["field"], seed["tutorial_block"], seed["tutorial_index"])
                                 for disc in seed["discs"])
    return covered, tutorials


def scalar_coverage(number, japanese, korean, covered, project):
    counts, missing, excluded = Counter(), [], []
    ja, ko = (kernel.archive(d.file("INIT", "KERNEL.BIN")[1]) for d in (japanese, korean))
    for table, (block, count) in kernel.TABLES.items():
        a, b = (kernel.strings(chunks[block].data, count, table == "command") for chunks in (ja, ko))
        for index, (first, second) in enumerate(zip(a, b, strict=True)):
            text = kernel.original_text(first)
            if not has_japanese(text):
                counts["kernel_empty_or_original_english"] += 1
            elif (number, table, index) in covered["kernel"]:
                counts["kernel_editor_rows"] += 1
            elif first.start < 2 * count or second.start < 2 * count:
                excluded.append({"asset": "KERNEL.BIN", "table": table, "index": index,
                                 "japanese": text, "reason": "unused command-0 help points inside pointer table"})
            else:
                missing.append({"asset": "KERNEL.BIN", "table": table, "index": index,
                                "japanese": text, "reason": "no kernel editor row"})
    for index, data in enumerate(scene_data.archive(japanese.file(*scene.ASSET)[1])[2]):
        lines = scene.lines(data)
        developer = scene.developer_scene(lines)
        for key, line in lines.items():
            text = kernel.original_text(line.display_entry())
            if not has_japanese(text):
                counts["scene_empty_or_original_english"] += 1
                continue
            if (number, index, *key) in covered["scene"]:
                counts["scene_editor_rows"] += 1
            elif line.entity_id == 0xFFFF:
                counts["scene_unassigned_entity_slots"] += 1
            elif developer or scene.verdict(line, line, text, index) == "debug_text":
                excluded.append({"asset": "SCENE.BIN", "scene": index, "key": key,
                                 "japanese": text, "reason": "developer/test battle text"})
            else:
                missing.append({"asset": "SCENE.BIN", "scene": index, "key": key,
                                "japanese": text, "reason": "no battle editor row"})
    for index, tokens in enumerate(world.strings(world.module(japanese.file(*world.ASSET)[1]))):
        text = world.display(tokens)
        if not has_japanese(text):
            counts["world_empty_or_original_english"] += 1
        elif (number, index) in covered["world"]:
            counts["world_editor_rows"] += 1
        else:
            missing.append({"asset": "WORLD.BIN", "index": index, "japanese": text,
                            "reason": "no world editor row"})
    raw = chocobo.overlay(japanese.file(*chocobo.ASSET)[1])
    for kind, start, count, stride, size in (chocobo.SPECIAL, chocobo.RACERS):
        for index in range(count):
            text = chocobo.render(raw[start + index * stride:start + index * stride + size])
            if not has_japanese(text):
                counts["chocobo_original_english"] += 1
            elif (number, kind, index) in covered["chocobo"]:
                counts["chocobo_editor_rows"] += 1
            else:
                missing.append({"asset": "CHOCOBO.BIN", "kind": kind, "index": index,
                                "japanese": text, "reason": "no racer editor row"})
    for index, (table, item) in enumerate(chocobo.PRIZE_ITEMS):
        block, count = kernel.TABLES[table]
        entry = kernel.strings(ja[block].data, count)[item]
        at = chocobo.PRIZES[1] + index * chocobo.PRIZES[3]
        if (chocobo.render(raw[at:at + chocobo.PRIZES[4]]) != kernel.original_text(entry)
                or (number, table, item) not in covered["kernel"]):
            missing.append({"asset": "CHOCOBO.BIN", "prize": index, "reason": "kernel prize link missing"})
        else:
            counts["chocobo_linked_kernel_prizes"] += 1
    names, initial = default_names.load(project)
    menu = japanese.file("MENU", "NAMEMENU.MNU")[1]
    for index, (text, _) in enumerate(names):
        at = default_names.MENU_OFFSET + index * default_names.NAME_SIZE
        if ff7text.decodeKernel(menu[at:at + default_names.NAME_SIZE], japanese=True) != text:
            missing.append({"asset": "NAMEMENU.MNU", "name": index, "reason": "default name source differs"})
        else:
            counts["default_name_menu_slots"] += 1
    counts["default_name_initial_slots"] = sum(bool(text) for text, _ in initial)
    return {"disc": number, **counts, "excluded": excluded, "uncovered": missing}


def audit(project, overlay=None):
    covered = field_rows(project, overlay)
    scalars, tutorials = editor_keys(project, overlay)
    unused = unused_rows(project, overlay)
    result = {"source": menu_catalog.EXTRA_TABLES["source"],
              "scope": "JP International executable tables, FIELD calls/tutorials, KERNEL, SCENE, WORLD, CHOCOBO and default names",
              "executable": [], "field": [], "scalar": [],
              "excluded_logic_literals": menu_catalog.EXTRA_TABLES["logic_literals"],
              "scope_exclusions": ["A slot reused for a different Korean-only event is excluded from unused-copy fanout to preserve that event."],
              "roms_or_build_outputs_written": False}
    for number in (1, 2, 3):
        with image_path(project / "OriginalROM-JP", number).open("rb") as stream, image_path(project / "OriginalROM", number).open("rb") as ko:
            japanese, korean = Disc(stream), Disc(ko)
            result["executable"].append(executable_coverage(number, japanese, project, overlay))
            from build.stage import prepared_dialogue

            prepared = prepared_dialogue(project, number, korean, False, True)
            result["field"].append(field_coverage(number, japanese, korean, covered, tutorials, unused, prepared))
            result["scalar"].append(scalar_coverage(number, japanese, korean, scalars, project))
    result["uncovered_count"] = sum(len(row["uncovered"]) for section in ("field", "executable", "scalar")
                                    for row in result[section])
    return result


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--project", type=Path, default=Path(__file__).resolve().parents[3])
    cli.add_argument("--output", type=Path)
    args = cli.parse_args()
    result = audit(args.project)
    output = args.output or args.project / "Pipeline/검수·보관/텍스트-범위-대조.json"
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"uncovered_count": result["uncovered_count"], "report": str(output),
                      "roms_or_build_outputs_written": False}, ensure_ascii=False))
    return int(bool(result["uncovered_count"]))


if __name__ == "__main__":
    raise SystemExit(main())

