import csv
import json
import re
from collections import Counter, defaultdict
from dataclasses import dataclass
from hashlib import sha256
from struct import unpack_from
from unicodedata import normalize

from text.workspace import UNMAPPED, read_manifest

from common import scene_data
from common.disc import Disc, PatchedDisc, image_path, open_base
from text import field_edits, kernel, review
from text.ff7tools import ff7text


ASSET = ("BATTLE", "SCENE.BIN")
NAMES = {"enemy": (0x298, 0xB8, 3), "ability": (0x880, 0x20, 32)}
BANKS = {"formation_message": (0xC80, 0xE80, 4), "enemy_message": (0xE80, 0x1E80, 3)}


def battle_codes(window, japanese_window, font):
    codes, reading = field_edits.native_codes(window, japanese_window, font)
    if sha256(window).hexdigest() == field_edits.KOREAN_WINDOW_SHA256:
        # This manually drawn D-ROP tile differs from the matching Gulim strike.
        codes["험"] = b"\xFC\x96"
        reading[b"\xFC\x96"] = "험"
    return codes, reading


@dataclass(frozen=True)
class Line:
    raw: bytes
    offset: int
    entity_id: int | None
    script: scene_data.Script | None = None

    def display_entry(self):
        return kernel.Entry(self.offset, self.raw, True, set())


def lines(data):
    result = {}
    enemy_ids = unpack_from("<3H", data)
    attack_ids = unpack_from("<32H", data, 0x840)
    for kind, (start, stride, count) in NAMES.items():
        ids = enemy_ids if kind == "enemy" else attack_ids
        for slot in range(count):
            offset = start + slot * stride
            end = scene_data.text_end(data, offset, offset + 32)
            result[kind, slot, None, None] = Line(data[offset:end], offset, ids[slot])
    for kind, (start, end, actors) in BANKS.items():
        scripts, _ = scene_data.script_bank(data[start:end], actors)
        for script in scripts:
            actor, script_slot = script.entries[0]
            entity_id = enemy_ids[actor] if kind == "enemy_message" else None
            messages = ((at, code) for at, code in script.body.items() if code[0] == scene_data.MESSAGE)
            for slot, (at, code) in enumerate(messages):
                result[kind, slot, actor, script_slot] = Line(code[1:-1], start + at, entity_id, script)
    return result


def verdict(original, current, japanese):
    if original is None or current is None or original.entity_id != current.entity_id:
        return "different_slot"
    if japanese is None:
        return "unreadable"
    if kernel.western(japanese) and not review.JAPANESE.search(review.CONTROL.sub("", japanese)):
        return "protected_latin"
    if not review.JAPANESE.search(review.CONTROL.sub("", japanese)):
        return "no_japanese_text"
    if any(word in japanese for word in ("テスト", "おためし", "この字を見たらレポート")):
        return "debug_text"
    if original.script and (
        original.script.entries != current.script.entries
        or original.script.signature(ignore_noops=True) != current.script.signature(ignore_noops=True)
    ):
        return "different_script"
    if not current.raw:
        return "control_or_empty"
    jp_controls = tuple(raw for raw, glyph in kernel.tokens(original.raw) if not glyph)
    ko_controls = tuple(raw for raw, glyph in kernel.tokens(current.raw) if not glyph)
    if jp_controls or ko_controls:
        if (original.script and jp_controls == ko_controls
                and all(0xEA <= raw[0] <= 0xF0 and len(raw) == 3 for raw in ko_controls)):
            return "editable_with_variables"
        return "control_or_empty"
    return "editable"


def encode(value, stock, codes, label):
    variables = [(ff7text.decodeKernel(raw, japanese=True), raw)
                 for raw, glyph in kernel.tokens(stock) if not glyph]
    parts = re.split(r"(\{[^{}]+\})", value)
    if parts[1::2] != [name for name, _ in variables]:
        raise ValueError(f"{label}: the battle text variables differ from the original")
    encoded = bytearray()
    for i, text in enumerate(parts[::2]):
        if i:
            encoded.extend(variables[i - 1][1])
        try:
            encoded.extend(b"".join(codes[char] for char in text))
        except KeyError as exc:
            raise ValueError(f"{label}: no native battle glyph for U+{ord(exc.args[0]):04X}") from exc
    return bytes(encoded)


def load_manifest(path):
    items = read_manifest(path)
    if not isinstance(items, list):
        raise ValueError("the scene manifest must be a list of edits")
    result = defaultdict(lambda: defaultdict(dict))
    for item in items:
        if not isinstance(item, dict):
            raise ValueError("each battle scene edit must be an object")
        kind, index, slot, discs, value = (item.get(key) for key in ("kind", "scene", "slot", "discs", "text"))
        actor, script = item.get("actor"), item.get("script")
        if (kind not in (*NAMES, *BANKS) or type(index) is not int or not 0 <= index < 256
                or type(slot) is not int or slot < 0 or not isinstance(discs, list) or not discs
                or any(type(n) is not int or n not in (1, 2, 3) for n in discs) or not isinstance(value, str)):
            raise ValueError("invalid battle scene edit")
        label = f"scene {index} {kind} #{slot}"
        if kind in NAMES and (slot >= NAMES[kind][2] or actor is not None or script is not None):
            raise ValueError(f"{label}: invalid name slot")
        if kind in BANKS and (type(actor) is not int or not 0 <= actor < BANKS[kind][2]
                              or type(script) is not int or not 0 <= script < 16):
            raise ValueError(f"{label}: invalid AI entry")
        if not value:
            continue
        if value != value.strip() or not all(isinstance(item.get(key), str) for key in ("japanese_hex", "patched_hex")):
            raise ValueError(f"{label}: provide visible text and both original strings")
        guard = tuple(bytes.fromhex(item[key]) for key in ("japanese_hex", "patched_hex"))
        for number in discs:
            key = kind, slot, actor, script
            if key in result[number][index]:
                raise ValueError(f"Disc {number} {label}: repeated edit")
            result[number][index][key] = (*guard, normalize("NFC", value))
    if not result:
        raise ValueError("the scene manifest has no completed edits")
    return result


def edit_scene(index, japanese, korean, edits, codes):
    jp, ko = map(lines, (japanese, korean))
    result = bytearray(korean)
    messages = defaultdict(dict)
    expected = {}
    for key, (original, stock, value) in edits.items():
        kind, slot, actor, script = key
        label = f"scene {index} {kind} #{slot}"
        first, second = jp.get(key), ko.get(key)
        if first is None or second is None or (first.raw, second.raw) != (original, stock):
            raise ValueError(f"{label}: the Japanese or Korean source differs")
        state = verdict(first, second, kernel.original_text(first.display_entry()))
        if state not in ("editable", "editable_with_variables"):
            raise ValueError(f"{label}: cannot edit {state}")
        source_words = review.LATIN.findall(normalize("NFKC", review.CONTROL.sub("", kernel.original_text(first.display_entry()))))
        translated_words = review.LATIN.findall(normalize("NFKC", review.CONTROL.sub("", value)))
        remaining = iter(translated_words)
        if any(not any(word == candidate for candidate in remaining) for word in source_words):
            raise ValueError(f"{label}: preserve every original English fragment")
        encoded = encode(value, stock, codes, label)
        if kind in NAMES:
            if kind == "enemy":
                encoded += stock[len(stock.rstrip(b"\xE4")):]
            if len(encoded) >= 32:
                raise ValueError(f"{label}: the name exceeds its 32-byte slot")
            result[second.offset:second.offset + len(encoded) + 1] = encoded + b"\xFF"
        else:
            if len(encoded) >= 256:
                raise ValueError(f"{label}: the message exceeds the battle text buffer")
            messages[kind][second.offset - BANKS[kind][0]] = encoded
        expected[key] = encoded
    for kind, replacements in messages.items():
        start, end, actors = BANKS[kind]
        result[start:end] = scene_data.edit_bank(korean[start:end], actors, replacements)
    new = lines(result)
    if new.keys() != ko.keys() or any(line.raw != expected.get(key, ko[key].raw) for key, line in new.items()):
        raise ValueError(f"scene {index}: an untouched battle string changed")
    return bytes(result)


def edit_asset(project, number, disc, font, edits):
    stock = disc.file(*ASSET)[1]
    original = scene_data.archive(stock)
    chunks = kernel.archive(disc.file("INIT", "KERNEL.BIN")[1])
    old_table = scene_data.block_starts(original[0])
    if chunks[2].data[kernel.SCENE_TABLE] != old_table:
        raise ValueError(f"Disc {number}: the scene block index does not match KERNEL.BIN")
    with image_path(project / "OriginalROM-JP", number).open("rb") as stream:
        reference = Disc(stream)
        japanese = scene_data.archive(reference.file(*ASSET)[1])[2]
        from text.legacy_codebook import large_text_codes
        codes = large_text_codes(disc.file("INIT", "WINDOW.BIN")[1],
                                 reference.file("INIT", "WINDOW.BIN")[1], font,
                                 project / "Pipeline/원본자료/한글패치-인코딩/ff7K(PS).tbl", extended=True)
    changes = {index: edit_scene(index, japanese[index], original[2][index], plan, codes)
               for index, plan in edits.items()}
    result, new_table = scene_data.rebuild(stock, original, changes)
    return (*ASSET, result), new_table if old_table != new_table else None


def extended_ordinals(data):
    """Collect actual extended text glyphs, skipping native variables and colors."""
    from font.name_runtime import decode_rare
    result = set()
    for chunk in scene_data.archive(data)[2]:
        for line in lines(chunk).values():
            at = 0
            while at < len(line.raw):
                ordinal = decode_rare(line.raw[at:at + 3])
                if ordinal is not None:
                    result.add(ordinal)
                    at += 3
                else:
                    code = line.raw[at]
                    at += 3 if 0xEA <= code <= 0xF1 else 2 if code == 0xF8 or 0xFA <= code <= 0xFE else 1
    return tuple(sorted(result))


def references(directory):
    result = defaultdict(list)
    for edition in ("Remake", "Rebirth"):
        with (directory / f"{edition}.csv").open(encoding="utf-8-sig", newline="") as stream:
            for row in csv.DictReader(stream):
                identifier = row["id"].lower()
                value = row["kr_text"].strip()
                japanese = normalize("NFC", row["jp_text"].strip())
                if not value or "<" in value or "\n" in value or not japanese:
                    continue
                if identifier.startswith(("$en_", "$bt_")):
                    kind = "enemy" if identifier.startswith("$en_") else "ability"
                    result[kind, japanese].append({"edition": edition, "file": row["file"],
                                                    "id": row["id"], "korean": value})
    return result


def formation_members(data, formations):
    enemies, abilities = defaultdict(set), defaultdict(set)
    for formation in formations:
        start = 0x118 + (formation % 4) * 0x60
        for offset in range(start, start + 0x60, 0x10):
            enemy, = unpack_from("<H", data, offset)
            if enemy != 0xFFFF:
                enemies[enemy].add(formation)
    start, stride, count = NAMES["enemy"]
    for index, enemy in enumerate(unpack_from(f"<{count}H", data)):
        if enemy in enemies:
            for ability in unpack_from("<16H", data, start + index * stride + 0x48):
                if ability != 0xFFFF:
                    abilities[ability].update(enemies[enemy])
    return enemies, abilities


def referenced_text(data, index, formations):
    """Conservative AI consumers in formations present in an active encounter table."""
    slots = {n % 4 for n in formations if n // 4 == index}
    if not slots:
        return set()
    enemies, _ = formation_members(data, (index * 4 + slot for slot in slots))
    enemy_ids = unpack_from("<3H", data)
    result, attacks = set(), set()
    for kind, (start, end, actors) in BANKS.items():
        scripts, _ = scene_data.script_bank(data[start:end], actors)
        for script in scripts:
            if not any((actor in slots if kind == "formation_message" else enemy_ids[actor] in enemies)
                       for actor, _ in script.entries):
                continue
            actor, entry = script.entries[0]
            messages = sum(code[0] == scene_data.MESSAGE for code in script.body.values())
            result.update((kind, slot, actor, entry) for slot in range(messages))
            ops = tuple(script.body.items())
            branch_targets = {script.start + int.from_bytes(code[1:], "little")
                              for code in script.body.values() if code[0] in scene_data.JUMPS}
            for (_, command), (at, attack), (call, opcode) in zip(ops, ops[1:], ops[2:]):
                if (command == b"\x60\x20" and attack[0] in (0x60, 0x61) and opcode == b"\x92"
                        and not branch_targets.intersection((at, call))):
                    attacks.add(int.from_bytes(attack[1:], "little"))
    ids = unpack_from("<32H", data, 0x840)
    result.update(("ability", slot, None, None) for slot, attack in enumerate(ids)
                  if attack in attacks and ids.count(attack) == 1)
    return result


def developer_scene(entries):
    names = {kernel.original_text(line.display_entry()) or ""
             for key, line in entries.items() if key[0] == "enemy"}
    return (any(name.startswith("テスト") for name in names)
            or {"ふせや かずまさクン", "まつむら やすしクン"} <= names)


def editable_text(state, korean):
    return bool(korean) and not UNMAPPED.search(korean) and state in ("editable", "editable_with_variables")


def export(project, output, font, formations=(), revision=None):
    from text import world
    if output.exists():
        raise ValueError(f"choose a new output folder: {output}")
    if revision is not None:
        from build.stage import STEM

    modern = references(project / "Pipeline" / "원본자료" / "리메이크-리버스")
    selected = defaultdict(list)
    for formation in formations:
        selected[formation // 4].append(formation)
    variants = {}
    for number in (1, 2, 3):
        src = image_path(project / "OriginalROM-JP", number)
        dst = image_path(project / "OriginalROM", number)
        with src.open("rb") as original, open_base(dst, number) as target:
            jp, base = Disc(original), Disc(target)
            ko = (PatchedDisc(target, (revision / f"{STEM}-Disc{number}.ppf").read_bytes())
                  if revision is not None else base)
            assets = (jp.file(*ASSET)[1], jp.file("INIT", "WINDOW.BIN")[1],
                      ko.file(*ASSET)[1], base.file("INIT", "WINDOW.BIN")[1],
                      frozenset(world.encounter_formations(jp.file(*world.ASSET)[1])
                                & world.encounter_formations(base.file(*world.ASSET)[1]))
                      if revision is None else frozenset())
        variants.setdefault(assets, []).append(number)

    output.mkdir(parents=True, exist_ok=False)
    draft, counts = [], Counter()
    transcript = output / "scene-lines.jsonl"
    with transcript.open("w", encoding="utf-8", newline="\n") as stream:
        for (jp_data, jp_window, ko_data, ko_window, encounters), discs in variants.items():
            sources = [scene_data.archive(data)[2] for data in (jp_data, ko_data)]
            from text.legacy_codebook import large_reading
            codes, _ = battle_codes(ko_window, jp_window, font)
            reading = large_reading(ko_window, jp_window, font,
                                    project / "Pipeline" / "원본자료" / "한글패치-인코딩" / "ff7K(PS).tbl")
            for index, (japanese, korean) in enumerate(zip(*sources, strict=True)):
                if selected and index not in selected:
                    continue
                jp, ko = map(lines, (japanese, korean))
                developer = developer_scene(jp)
                referenced = (referenced_text(japanese, index, encounters)
                              & referenced_text(korean, index, encounters))
                if selected:
                    group = selected[index]
                    enemies, abilities = formation_members(japanese, group)
                for key in dict.fromkeys((*jp, *ko)):
                    kind, slot, actor, script = key
                    first, second = jp.get(key), ko.get(key)
                    if selected:
                        entity = (first or second).entity_id
                        if kind == "formation_message":
                            appearances = {index * 4 + actor} & set(group)
                        else:
                            appearances = (abilities if kind == "ability" else enemies).get(entity, set())
                        if not appearances:
                            continue
                    original = kernel.original_text(first.display_entry()) if first else None
                    current = kernel.show(second.display_entry(), reading) if second else None
                    if not original and not current:
                        continue
                    try:
                        status = verdict(first, second, original)
                    except ValueError:
                        status = "unreadable"
                    candidates = modern[kind, normalize("NFC", (original or "").strip())]
                    row = {"scene": index, "kind": kind, "slot": slot, "actor": actor, "script": script,
                           "entity_id": first.entity_id if first else None, "discs": discs,
                           "japanese": original, "korean": current, "status": status,
                           "japanese_hex": first.raw.hex(" ").upper() if first else None,
                           "patched_hex": second.raw.hex(" ").upper() if second else None,
                           "modern_candidates": [{**c, "native_glyphs_available": all(char in codes for char in c["korean"])}
                                                 for c in candidates]}
                    if selected:
                        row["formations"] = sorted(appearances)
                    if key in referenced:
                        row["world_encounter_reference"] = True
                    stream.write(json.dumps(row, ensure_ascii=False) + "\n")
                    counts[kind, status] += 1
                    if (revision is None and not developer and editable_text(status, current)
                            and first.entity_id != 0xFFFF):
                        draft.append({**row, "text": ""})
    summary = {
        "entries": sum(counts.values()), "draft_entries": len(draft),
        "candidate_entries": sum(bool(row["modern_candidates"]) for row in draft),
        "counts": {kind: {status: n for (table, status), n in counts.items() if table == kind}
                   for kind in (*NAMES, *BANKS)},
        "variants": [{"discs": discs, "japanese_sha256": sha256(a[0]).hexdigest(), "patched_sha256": sha256(a[2]).hexdigest()}
                     for a, discs in variants.items()],
    }
    if selected:
        summary["formations"] = sorted(formation for group in selected.values() for formation in group)
    if revision is None:
        (output / "scene-edits.json").write_text(json.dumps(draft, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (output / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return transcript
