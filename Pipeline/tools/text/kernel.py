import csv
import gzip
import json
import re
from collections import Counter, defaultdict
from dataclasses import dataclass
from hashlib import sha256
from struct import pack, pack_into, unpack_from
from unicodedata import normalize

from text.workspace import UNMAPPED, read_manifest

from common.disc import Disc, image_path, open_base
from text import command_font, field_edits, review
from text.ff7tools import ff7text


SCENE_TABLE = slice(0xF1C, 0xF5C)

# FF7Tools ff7/data.py and the text block indices in ff7-decomp's main_private.h.
TABLES = {
    "command_help": (9, 32), "ability_help": (10, 256), "item_help": (11, 128),
    "weapon_help": (12, 128), "armor_help": (13, 32), "accessory_help": (14, 32),
    "materia_help": (15, 96), "key_item_help": (16, 64), "command": (17, 32),
    "ability": (18, 256), "item": (19, 128), "weapon": (20, 128), "armor": (21, 32),
    "accessory": (22, 32), "materia": (23, 96), "key_item": (24, 64),
    "battle": (25, 128), "summon": (26, 16),
}
REFERENCE_PREFIXES = {
    "command": ("$m_cmd_", "$menu_commandmenu_"), "ability": ("$m_mag_", "$m_smn_"),
    "item": ("$item_",), "weapon": ("$item_w_",), "armor": ("$item_e_arm_",),
    "accessory": ("$item_e_acc_",), "materia": ("$item_m_",), "key_item": ("$key_",),
    "summon": ("$su",),
}


@dataclass(frozen=True)
class Chunk:
    kind: int
    data: bytes
    encoded: bytes


@dataclass(frozen=True)
class Entry:
    start: int
    raw: bytes
    terminated: bool
    used: set


def archive(data):
    kinds = (*range(9), *([9] * 18))
    chunks = []
    offset = 0
    for expected_kind in kinds:
        if offset + 8 > len(data):
            raise ValueError("truncated kernel archive")
        length, size, kind = unpack_from("<3H", data, offset)
        end = offset + 6 + length
        if kind != expected_kind or end > len(data) or data[offset + 6:offset + 8] != b"\x1F\x8B":
            raise ValueError("unexpected kernel archive member")
        raw = gzip.decompress(data[offset + 6:end])
        if len(raw) != size:
            raise ValueError("kernel archive member size did not match")
        chunks.append(Chunk(kind, raw, data[offset:end]))
        offset = end
    if any(data[offset:]):
        raise ValueError("unexpected data after the last kernel archive member")
    return chunks


def expand(data, start, end, used):
    if not 0 <= start < end <= len(data):
        raise ValueError("invalid kernel string address")
    result = bytearray()
    cursor = start
    while cursor < end:
        code = data[cursor]
        if code == 0xF9:
            if cursor + 2 > end:
                raise ValueError("truncated kernel dictionary command")
            arg = data[cursor + 1]
            ref = cursor - (arg & 63) - 1
            limit = ref + (arg >> 6) * 2 + 4
            if limit > cursor:
                raise ValueError("the kernel dictionary points beyond previous bytes")
            used.update((cursor, cursor + 1))
            value, terminated = expand(data, ref, limit, used)
            result.extend(value)
            if terminated:
                return bytes(result), True
            cursor += 2
            continue
        # Dictionary spans count bytes and can end between the two bytes of an ordinary glyph.
        width = 3 if 0xEA <= code <= 0xF0 else 2 if code == 0xF8 else 1
        if cursor + width > end:
            raise ValueError("truncated kernel variable or color")
        used.update(range(cursor, cursor + width))
        if code == 0xFF:
            return bytes(result), True
        result.extend(data[cursor:cursor + width])
        cursor += width
    return bytes(result), False


def strings(data, count, small=False):
    entries = []
    for start in unpack_from(f"<{count}H", data):
        if small:
            end = data.index(0xFF, start)
            entries.append(Entry(start, bytes(data[start:end]), True, set(range(start, end + 1))))
            continue
        used = set()
        expanded, terminated = expand(data, start, len(data), used)
        entries.append(Entry(start, expanded, terminated, used))
    return entries


def tokens(data):
    offset = 0
    while offset < len(data):
        code = data[offset]
        if code == 0xF8:
            from font.name_runtime import decode_rare
            if decode_rare(data[offset:offset + 3]) is not None:
                yield data[offset:offset + 3], True
                offset += 3
                continue
        width = 3 if 0xEA <= code <= 0xF0 else 2 if code == 0xF8 or 0xFA <= code <= 0xFE else 1
        if offset + width > len(data):
            raise ValueError("truncated expanded kernel token")
        glyph = code < 0xE7 or 0xFA <= code <= 0xFE
        yield data[offset:offset + width], glyph
        offset += width


def extended_ordinals(data):
    from font.name_runtime import decode_rare
    chunks = archive(data)
    result = set()
    for _, (index, count) in TABLES.items():
        for entry in strings(chunks[index].data, count, index == TABLES["command"][0]):
            if not entry.terminated:
                continue
            for raw, glyph in tokens(entry.raw):
                if glyph and (ordinal := decode_rare(raw)) is not None:
                    result.add(ordinal)
    return tuple(sorted(result))


def show(entry, reading, small=False):
    if not entry.terminated:
        return None
    if small:
        return "".join(reading.get(bytes((value,)), f"<{value:02X}>") for value in entry.raw)
    result = []
    try:
        for raw, glyph in tokens(entry.raw):
            if raw in reading:
                result.append(reading[raw])
            elif not glyph:
                result.append(ff7text.decodeKernel(raw, japanese=True))
            else:
                result.append(f"<{raw.hex().upper()}>")
    except (ValueError, IndexError):
        return None
    return "".join(result)


def western(text):
    return bool(review.LATIN.search(normalize("NFKC", review.CONTROL.sub("", text))))


def status(original, patched, japanese, small=False, *, allow_empty=False):
    if not original.terminated or not patched.terminated or japanese is None:
        return "unreadable"
    if western(japanese) and not review.JAPANESE.search(review.CONTROL.sub("", japanese)):
        return "protected_latin"
    if not review.JAPANESE.search(review.CONTROL.sub("", japanese)):
        return "no_japanese_text"
    if (not patched.raw and not allow_empty
            or not small and any(not glyph for e in (original, patched) for _, glyph in tokens(e.raw))):
        return "control_or_empty"
    return "editable" if patched.raw else "editable_empty"


def table_status(table, index, original, patched, japanese, jp, ko):
    # An offset into the pointer table can decode as text, e.g. command help 0
    # points one byte before command help 1 in both source editions.
    first_text = 2 * TABLES[table][1]
    if original.start < first_text or patched.start < first_text:
        return "pointer_table"
    # The equipment/item description getter indexes the matching name table at
    # the same index. A real item with a terminated empty description is editable.
    # Battle text has an indexed getter even when its translated slot is FF.
    allow_empty = table == "battle" and 0 < index < 128
    if (table == "weapon_help" and japanese or
            not patched.raw and table in ("item_help", "armor_help", "accessory_help")):
        block, count = TABLES[table.removesuffix("_help")]
        named_equipment = all((entry := strings(chunks[block].data, count)[index]).terminated
                              and entry.raw for chunks in (jp, ko))
        if table == "weapon_help" and not named_equipment:
            return "unreadable"
        allow_empty = named_equipment
    state = status(original, patched, japanese, table == "command", allow_empty=allow_empty)
    if (state == "control_or_empty" and original.raw and patched.raw
            and table in ("ability", "ability_help", "battle")):
        a, b = (tuple(raw for raw, glyph in tokens(entry.raw) if not glyph)
                for entry in (original, patched))
        if a and a == b and all(
                raw == b"\xf8\x02" or table == "battle" and 0xEA <= raw[0] <= 0xF0 and len(raw) == 3
                for raw in a):
            return "editable_with_controls"
    return state


def editable_text(state, korean):
    return state == "editable_empty" or (
        state in ("editable", "editable_with_controls") and bool(korean) and not UNMAPPED.search(korean)
    )


def encode_with_controls(value, stock, codes, label):
    controls = [(ff7text.decodeKernel(raw, japanese=True), raw)
                for raw, glyph in tokens(stock) if not glyph]
    parts = re.split(r"(\{[^{}]+\})", value)
    if parts[1::2] != [name for name, _ in controls]:
        raise ValueError(f"{label}: the kernel text controls differ from the original")
    output = bytearray()
    for index, part in enumerate(parts[::2]):
        if index:
            output.extend(controls[index - 1][1])
        output.extend(b"".join(codes[char] for char in part))
    return bytes(output)


def original_text(entry):
    try:
        return ff7text.decodeKernel(entry.raw, japanese=True) if entry.terminated else None
    except IndexError:
        return None


def compact_dictionary_strings(values, reverse=False, *, order=None):
    first_text = len(values) * 2
    result = bytearray(first_text)
    addresses = {}
    if order is None:
        order = range(len(values) - 1, -1, -1) if reverse else range(len(values))
    for index in order:
        value = values[index]
        address = addresses.get(value)
        if address is None:
            address = len(result)
            addresses[value] = address
            cursor = 0
            end = len(value) - 1
            while cursor < end:
                lookback = max(first_text, len(result) - 64)
                longest = min(10, (end - cursor) & ~1)
                for length in range(longest, 3, -2):
                    text = value[cursor:cursor + length]
                    # The native getter copies dictionary spans without
                    # recursively expanding F9 commands inside the span.
                    if any(0xE7 <= code < 0xFA or code == 0xFF for code in text):
                        continue
                    source = result.rfind(text, lookback)
                    if source >= 0:
                        distance = len(result) - source - 1
                        result.extend((0xF9, (((length - 4) // 2) << 6) | distance))
                        cursor += length
                        break
                else:
                    code = value[cursor]
                    width = 3 if 0xEA <= code <= 0xF0 else 2 if code == 0xF8 else 1
                    result.extend(value[cursor:cursor + width])
                    cursor += width
            result.append(0xFF)
        pack_into("<H", result, index * 2, address)
    return result


def nearby_dictionary_order(values, reverse=True):
    # Group descriptions with matching four-byte fragments inside the F9 lookback window.
    fragments = []
    for value in values:
        chunks = (value[start:start + 4] for start in range(len(value) - 4))
        fragments.append({chunk for chunk in chunks if all(not 0xE7 <= byte < 0xFA for byte in chunk)})
    remaining = list(range(len(values)))
    if reverse:
        remaining.reverse()
    order, previous = [], set()
    while remaining:
        index = max(remaining, key=lambda i: len(previous & fragments[i]))
        order.append(index)
        remaining.remove(index)
        previous = fragments[index]
    return order


def compact_strings(size, entries, changes, small=False, *, dictionary=True, grow_complete=False):
    incomplete = {i: entry for i, entry in enumerate(entries) if not entry.terminated}
    # The Korean key-item help table points its final placeholders at one
    # trailing 00 byte, without FF. Keep that byte and those pointers exactly.
    if incomplete and (small or any(i in changes or entry.start != size - 1 or
            entry.raw != b"\0" or entry.used != {size - 1} for i, entry in incomplete.items())):
        raise ValueError("a kernel block with incomplete entries has no room for this edit")
    limit = size - 1 if incomplete else size
    values = [changes.get(i, entry.raw) + b"\xFF" if entry.terminated else b"\xFF"
              for i, entry in enumerate(entries)]
    start = len(values) * 2
    result = bytearray(start)
    for i in sorted(range(len(values)), key=lambda index: -len(values[index])):
        raw = values[i]
        address = result.find(raw, start)
        if address == -1:
            address = len(result)
            result.extend(raw)
        pack_into("<H", result, i * 2, address)
    if len(result) > limit and not small and dictionary:
        result = compact_dictionary_strings(values)
        if len(result) > limit:
            # The 64-byte dictionary window depends on physical string order.
            # Keep the same codec and logical indices; try the opposite order.
            alternate = compact_dictionary_strings(values, reverse=True)
            if len(alternate) < len(result):
                result = alternate
        if len(result) > limit:
            alternate = compact_dictionary_strings(values, order=nearby_dictionary_order(values))
            if len(alternate) < len(result):
                result = alternate
    if len(result) > limit:
        if not grow_complete or incomplete:
            raise ValueError(f"the edited kernel text needs {len(result)} bytes in a {limit}-byte block")
        # The native loader derives RAM offsets from each member's uncompressed size.
        # Complete help and battle text tables can grow within the checked allocations.
        size = (len(result) + 3) & ~3
    result = result.ljust(size, b"\xFF")
    if incomplete:
        result[-1] = 0
        for i, entry in incomplete.items():
            pack_into("<H", result, i * 2, entry.start)
    return result


def replacements(data, entries, changes, small=False, *, dictionary=True, grow_complete=False):
    # Retain every byte that an untouched entry reads, including bytes used by its dictionary references.
    result = bytearray(data)
    start = 2 * len(entries)
    held = set(range(start))
    for index, entry in enumerate(entries):
        if index not in changes:
            held.update(entry.used)

    for index, text in sorted(changes.items(), key=lambda pair: -len(pair[1])):
        value = text + b"\xFF"
        original = entries[index].start
        maximum = len(result) - len(value)
        if start <= original <= maximum and held.isdisjoint(range(original, original + len(value))):
            address = original
        else:
            address = next((i for i in range(start, maximum + 1)
                            if held.isdisjoint(range(i, i + len(value)))), None)
        if address is None:
            result = compact_strings(len(data), entries, changes, small, dictionary=dictionary,
                                     grow_complete=grow_complete)
            break
        pack_into("<H", result, 2 * index, address)
        result[address:address + len(value)] = value
        held.update(range(address, address + len(value)))

    check = strings(result, len(entries), small)
    expected = [(changes[i], True) if i in changes else (e.raw, e.terminated) for i, e in enumerate(entries)]
    if [(entry.raw, entry.terminated) for entry in check] != expected:
        raise ValueError("kernel rewrite changed a protected entry or dictionary reference")
    return bytes(result)


def replace_archive(source, chunks, changes):
    output = bytearray()
    for i, chunk in enumerate(chunks):
        if i not in changes:
            output.extend(chunk.encoded)
            continue
        raw = changes[i]
        compressed = gzip.compress(raw, compresslevel=9, mtime=0)
        output.extend(pack("<3H", len(compressed), len(raw), chunk.kind))
        output.extend(compressed)
    if len(output) > len(source):
        raise ValueError("the edited kernel archive exceeds its original CD file size")
    rebuilt = output.ljust(len(source), b"\0")
    if [chunk.data for chunk in archive(rebuilt)] != [changes.get(i, c.data) for i, c in enumerate(chunks)]:
        raise ValueError("kernel archive did not round-trip")
    return rebuilt


def load_manifest(path):
    return load_rows(read_manifest(path))


def load_rows(items):
    if not isinstance(items, list):
        raise ValueError("the kernel manifest must be a list of edits")
    plans = defaultdict(lambda: defaultdict(dict))
    for item in items:
        if not isinstance(item, dict) or not isinstance(item.get("table"), str) or item["table"] not in TABLES:
            raise ValueError("unknown kernel text table")
        table, index, discs, value = (item.get(key) for key in ("table", "index", "discs", "text"))
        if (type(index) is not int or not 0 <= index < TABLES[table][1]
                or not isinstance(discs, list) or not discs
                or any(type(n) is not int or n not in (1, 2, 3) for n in discs)
                or not isinstance(value, str)):
            raise ValueError(f"{table}: invalid kernel text entry or disc list")
        if not value:
            continue
        if not value.strip() or not all(isinstance(item.get(key), str) for key in ("japanese_hex", "patched_hex")):
            raise ValueError(f"{table} #{index}: provide visible text and both source strings")
        jp, base = (bytes.fromhex(item[key]) for key in ("japanese_hex", "patched_hex"))
        for n in discs:
            if index in plans[n][table]:
                raise ValueError(f"Disc {n} {table} #{index}: repeated kernel edit")
            plans[n][table][index] = jp, base, normalize("NFC", value)
    if not plans:
        raise ValueError("the kernel manifest has no completed edits")
    return plans


def edit_asset(project, number, disc, font, edits, defaults=False, scene_index=None):
    from text import kernel_ui

    stock = disc.file("INIT", "KERNEL.BIN")[1]
    window = disc.file("INIT", "WINDOW.BIN")[1]
    with image_path(project / "OriginalROM-JP", number).open("rb") as stream:
        original = Disc(stream)
        reference = archive(original.file("INIT", "KERNEL.BIN")[1])
        japanese_window = original.file("INIT", "WINDOW.BIN")[1]
        from text.legacy_codebook import large_reading, large_text_codes

        table_path = project / "Pipeline/원본자료/한글패치-인코딩/ff7K(PS).tbl"
        codes = large_text_codes(window, japanese_window, font, table_path, extended=True)
    legacy_reading = None
    chunks = archive(stock)
    updated = {}
    if scene_index is not None:
        data = chunks[2].data
        if len(scene_index) != len(data[SCENE_TABLE]):
            raise ValueError("the SCENE.BIN block index has the wrong size")
        updated[2] = data[:SCENE_TABLE.start] + scene_index + data[SCENE_TABLE.stop:]
    if defaults:
        from text import default_names

        default_names.verify_roman(window, japanese_window)
        _, initial = default_names.load(project)
        updated[3] = default_names.patch_slots(
            chunks[3].data, reference[3].data, default_names.PARTY_OFFSET, default_names.PARTY_STRIDE,
            initial, codes,
        )
    ui_context = None
    for name, edits_for_table in edits.items():
        chunk, count = TABLES[name]
        small = name == "command"
        jp, ko = strings(reference[chunk].data, count, small), strings(chunks[chunk].data, count, small)
        if small:
            from text import command_ui
            from font.small_font_codebook import decode_small
            texts = [decode_small(entry.raw, strict=True) for entry in ko]
            if set(edits_for_table) != {i for i, entry in enumerate(ko) if entry.raw}:
                raise ValueError("provide every approved nonempty command before converting its shared codec")
            for index, (expected_jp, expected_ko, value) in edits_for_table.items():
                if (jp[index].raw, ko[index].raw) != (expected_jp, expected_ko):
                    raise ValueError(f"command #{index}: Japanese/Korean source guard differs")
                texts[index] = value
            command_codes, _ = kernel_ui.font_context(window, japanese_window, font)
            updated[chunk] = command_ui.command_current_encoding(
                reference[chunk].data, chunks[chunk].data, tuple(texts), command_codes)
            continue
        glyphs = codes
        changes = {}
        for index, (jp_guard, ko_guard, value) in edits_for_table.items():
            label = f"Disc {number} {name} #{index}"
            if jp[index].raw != jp_guard or ko[index].raw != ko_guard:
                raise ValueError(f"{label}: Japanese or Korean source text differs")
            japanese = original_text(jp[index])
            state = table_status(name, index, jp[index], ko[index], japanese, reference, chunks)
            styled_limit = (name == "ability" and 128 <= index < 200
                            and jp[index].raw.startswith(b"\xf8\x02")
                            and ko[index].raw.startswith(b"\xf8\x02")
                            and all(glyph for entry in (jp[index], ko[index])
                                    for _, glyph in tokens(entry.raw[2:])))
            if state not in ("editable", "editable_empty", "editable_with_controls") and not styled_limit and not (state == "protected_latin" and
                    kernel_ui.allow_latin(name, index, jp[index], ko[index], value)):
                raise ValueError(f"{label}: the original Latin text, control codes or empty entry are protected")
            restore_period = False
            if state in ("editable", "editable_empty", "editable_with_controls"):
                language_pattern = review.LATIN
                if name == "battle":
                    language_pattern = re.compile(r"(?<![A-Za-z0-9])L[12]\+R[12]\+SELECT(?![A-Za-z0-9])|"
                                                  + review.LATIN.pattern)
                original_words = language_pattern.findall(normalize("NFKC", review.CONTROL.sub("", japanese)))
                translated = normalize("NFKC", review.CONTROL.sub("", value))
                position = 0
                for word in original_words:
                    match = re.search(rf"(?<![A-Za-z0-9]){re.escape(word)}(?![A-Za-z0-9])", translated[position:])
                    if match is None:
                        # Some original Korean descriptions already translate or omit an English fragment.
                        # Allow their final period to be restored while keeping the entire old text byte-for-byte.
                        if name.endswith("_help") and japanese.endswith("。") and value.endswith("."):
                            if legacy_reading is None:
                                legacy_reading = large_reading(window, japanese_window, font, table_path)
                            restore_period = show(ko[index], legacy_reading) == value[:-1]
                        if not restore_period:
                            raise ValueError(f"{label}: preserve every original English fragment")
                        break
                    position += match.end()
            try:
                if restore_period:
                    encoded = ko[index].raw + glyphs["."]
                elif kernel_ui.is_ui(name, index):
                    if original_text(jp[index]) != kernel_ui.ROWS[index][0]:
                        raise ValueError(f"{label}: the verified literal UI source differs")
                    if ui_context is None:
                        ui_context = kernel_ui.font_context(window, japanese_window, font)
                    encoded = kernel_ui.encode(index, value, *ui_context)
                else:
                    if state == "editable_with_controls":
                        encoded = encode_with_controls(value, ko[index].raw, glyphs, label)
                    elif styled_limit:
                        prefix = "{COLOR 02}"
                        if not value.startswith(prefix) or review.CONTROL.search(value[len(prefix):]):
                            raise ValueError(f"{label}: preserve the original limit-name color")
                        encoded = b"\xf8\x02" + b"".join(glyphs[char] for char in value[len(prefix):])
                    else:
                        encoded = b"".join(glyphs[char] for char in value)
            except KeyError as exc:
                raise ValueError(f"{label}: no native kernel glyph for U+{ord(exc.args[0]):04X}") from exc
            if encoded != ko[index].raw:
                changes[index] = encoded
        if changes:
            try:
                # Name getters return a pointer to raw glyphs; only description
                # and battle text getters expand newly written F9 references.
                help_table = name.endswith("_help")
                updated[chunk] = replacements(chunks[chunk].data, ko, changes, small,
                                              dictionary=help_table or name == "battle",
                                              grow_complete=help_table or name == "battle")
            except ValueError as exc:
                raise ValueError(f"Disc {number} {name}: {exc}") from exc
    return "INIT", "KERNEL.BIN", replace_archive(stock, chunks, updated) if updated else stock


def edit_command_font(disc):
    chunks = archive(disc.file("INIT", "KERNEL.BIN")[1])
    index, count = TABLES["command"]
    window = disc.file("INIT", "WINDOW.BIN")[1]
    revised = command_font.with_fight_glyph(window, strings(chunks[index].data, count, small=True))
    return "INIT", "WINDOW.BIN", revised


def name_candidates(references):
    index = defaultdict(list)
    for edition in ("Remake", "Rebirth"):
        with (references / f"{edition}.csv").open(encoding="utf-8-sig", newline="") as stream:
            for row in csv.DictReader(stream):
                if row["jp_actor"] or row["kr_actor"] or not row["kr_text"] or "<" in row["kr_text"]:
                    continue
                key = normalize("NFC", row["jp_text"]).strip()
                if not key or "\n" in key or "<" in key:
                    continue
                identifier = row["id"].lower()
                for table, prefixes in REFERENCE_PREFIXES.items():
                    if not identifier.startswith(prefixes):
                        continue
                    if table == "item" and identifier.startswith(("$item_e_", "$item_m_", "$item_w_")):
                        continue
                    index[table, key].append({
                        "edition": edition, "file": row["file"], "id": row["id"], "korean": row["kr_text"],
                    })
    return index


def export(project, output, tables, font, references=review.REFERENCE):
    if output.exists():
        raise ValueError(f"choose a new output folder: {output}")
    modern = name_candidates(references)
    variants = {}
    for number in (1, 2, 3):
        path = image_path(project / "OriginalROM", number)
        reference = image_path(project / "OriginalROM-JP", number)
        with open_base(path, number) as base, reference.open("rb") as original:
            ko, jp = Disc(base), Disc(original)
            assets = tuple(d.file("INIT", name)[1] for d in (jp, ko) for name in ("KERNEL.BIN", "WINDOW.BIN"))
        variants.setdefault(assets, []).append(number)

    output.mkdir(parents=True, exist_ok=False)
    draft, counts = [], Counter()
    transcript = output / "kernel-lines.jsonl"
    with transcript.open("w", encoding="utf-8", newline="\n") as stream:
        for (jp_data, jp_window, ko_data, ko_window), discs in variants.items():
            jp, ko = archive(jp_data), archive(ko_data)
            from font.small_font_codebook import small_reading
            from text.legacy_codebook import large_reading
            codes, _ = field_edits.native_codes(ko_window, jp_window, font)
            reading = large_reading(ko_window, jp_window, font,
                                    project / "Pipeline" / "원본자료" / "한글패치-인코딩" / "ff7K(PS).tbl")
            small_map = small_reading()
            for name in dict.fromkeys(tables) if tables else TABLES:
                block, count = TABLES[name]
                small = name == "command"
                originals = strings(jp[block].data, count, small)
                patched = strings(ko[block].data, count, small)
                table_reading = small_map if small else reading
                table_codes = command_font.GLYPHS if small else codes
                for i, (first, second) in enumerate(zip(originals, patched, strict=True)):
                    # These shared menu labels use the original 8px caller, not the 12px atlas.
                    row_small = small or name == "battle" and i in (43, 44, 45)
                    japanese = original_text(first)
                    korean = show(second, small_map if row_small else table_reading, row_small)
                    verdict = table_status(name, i, first, second, japanese, jp, ko)
                    key = normalize("NFC", japanese or "").strip()
                    candidates = modern[name, key]
                    row = {
                        "table": name, "index": i, "discs": discs, "japanese": japanese,
                        "korean": korean, "japanese_hex": first.raw.hex(" ").upper(),
                        "patched_hex": second.raw.hex(" ").upper(), "status": verdict,
                        "modern_candidates": [
                            {**c, "native_glyphs_available": all(char in table_codes for char in c["korean"])}
                            for c in candidates
                        ],
                    }
                    stream.write(json.dumps(row, ensure_ascii=False) + "\n")
                    counts[verdict] += 1
                    if editable_text(verdict, korean):
                        draft.append({**row, "text": ""})
    (output / "kernel-edits.json").write_text(json.dumps(draft, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    summary = {
        "entries": sum(counts.values()), "status": dict(counts), "draft_entries": len(draft),
        "variants": [{"discs": discs, "japanese_sha256": sha256(assets[0]).hexdigest(),
                      "patched_sha256": sha256(assets[2]).hexdigest()} for assets, discs in variants.items()],
    }
    (output / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return transcript
