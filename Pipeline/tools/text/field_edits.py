import json
import re
from collections import Counter, defaultdict
from difflib import SequenceMatcher
from hashlib import sha256
from struct import pack_into, unpack_from
from unicodedata import normalize

from text.workspace import metadata_path, read_manifest, read_view

from common.disc import Disc, data_allocation, image_path
from common.field import FieldCapacityError, pack_field
from font import field_runtime as runtime
from font.rasterize import SYMBOLS
from font.stage import dialogue_slots, native_fonts, packed_dialogue_repertoire, verified_dialogue_slots
from text import review
from text.choice_spacing import preserve_choice_indents
from text.ff7tools.ff7text import normalCharsJP
from text.ff7tools import field as runtime_script


KOREAN_WINDOW_SHA256 = "4ba4c4bbbe5192cfeaea9fbf6beb9a81f7aba2056a0cc1bc8bb2061781477a84"
NATIVE_GLYPH_OVERRIDES = {
    " ": b"\xE4", ",": b"\x3D", ".": b"\x3E", "해": b"\x01", "헤": b"\x46", "핸": b"\xFC\x91",
}
SHARED_PUNCTUATION = {b"\xCE": "・"}


INDIRECT_STATUS_MESSAGES = {("TIN_2.DAT", 2), ("TIN_3.DAT", 2),
                            ("TIN_4.DAT", 2), ("TIN_4.DAT", 5)}


def legacy_composite(number, name, index, original, target):
    """D2/3's Korean flashback joins unused JP 133+134 at a new MES call."""
    if number not in (2, 3) or name != "NVMKIN32.DAT" or index != 134:
        return None
    from text.field_layout import script_graph
    source_event, _ = script_graph(original)
    target_event, _ = script_graph(target)
    expected = [{"opcode": "mes", "script_offset": "0x0a96", "window": 3,
                 "preceding_entries": [["cl2", slot] for slot in range(5, 32)]}]
    if (sha256(source_event.scriptCode).hexdigest()
            != "cdb87afd221a3bff2b94fdf0af99dea32f21e6449be553028743558362eb9bf0"
            or sha256(target_event.scriptCode).hexdigest()
            != "db21273bfd71dfebaf554ca32049883ebcf74406ce7e9424c6ab089267e59505"
            or original.references.get(133) or original.references.get(134)
            or target.references.get(134) != expected):
        raise ValueError("NVMKIN32 #134: the verified Korean-only composite call changed")
    return original.strings[133] + [(b"\xe8", False)] + original.strings[134]


def missing_save_help(name, layout, index):
    if name != "SHIP_1.DAT" or index != 37 or layout.references.get(index):
        return False
    from text.field_layout import script_graph
    event, _ = script_graph(layout)
    return sha256(event.scriptCode).hexdigest() == "7317e244d25b6226e33e7298e01b331730b85dc1d96d6a00bade697d06d8f40b"


def restore_save_help(name, data, edited):
    if name != "SHIP_1.DAT" or 37 not in edited:
        return data
    entry = edited[37]
    if not (entry[2] or entry[3] or entry[5]):
        raise ValueError("SHIP_1 #37: 삭제된 안내창은 번역문을 먼저 입력한 뒤 복원할 수 있습니다")
    from text.field_layout import script_graph
    layout = review.read_field(data)
    if not missing_save_help(name, layout, 37):
        raise ValueError("SHIP_1 #37: the removed save-point help script no longer matches")
    event, graph = script_graph(layout)
    insert = 0xF71
    crossing = [(offset, runtime_script.targetOffset(event.scriptCode, offset))
                for block in graph.values() for offset in block.instructions
                if (target := runtime_script.targetOffset(event.scriptCode, offset)) is not None
                and min(offset, target) < insert <= max(offset, target)]
    if sorted(set(crossing)) != [(0xF67, 0xF75)] or event.scriptCode[0xF6C] != 9:
        raise ValueError("SHIP_1 #37: the verified help branch changed")
    added = bytes.fromhex("50 00 34 00 0A 00 C8 00 39 00 40 00 25 5F 5F 5F")
    raw = bytearray(layout.raw)
    code = 28 + event.scriptBaseAddress
    raw[code + 0xF6C] += len(added)
    pointer_table = 28 + 32 + len(event.actorNames) * 8 + len(layout.extras) * 4
    for at in range(pointer_table, code, 2):
        pointer, = unpack_from("<H", raw, at)
        if pointer >= event.scriptBaseAddress + insert:
            pack_into("<H", raw, at, pointer + len(added))
    pack_into("<H", raw, 32, layout.table - 28 + len(added))
    shift_sections(layout, raw, len(added))
    raw[code + insert:code + insert] = added
    result = pack_field(data, raw, name, capacity=data_allocation(len(data)))
    checked = review.read_field(result)
    if checked.raw != raw or len(checked.references.get(37, ())) != 1:
        raise ValueError("SHIP_1 #37: the restored help call failed verification")
    return result


def restore_split_messages(name, data):
    """Undo only six old Korean prefix calls; translated tails contain the original whole message."""
    if name != "YOUGAN2.DAT":
        return data
    layout = review.read_field(data)
    sites = ((0x177D, 14), (0x1799, 14), (0x17B5, 14),
             (0x1822, 69), (0x183E, 69), (0x185A, 69))
    raw = bytearray(layout.raw)
    if all(raw[28 + at:31 + at] == b"\x5f" * 3 for at, _ in sites):
        return data
    for at, index in sites:
        if raw[28 + at:31 + at] != bytes((0x40, 1, index)):
            raise ValueError("YOUGAN2: the verified split-message prefix call changed")
        raw[28 + at:31 + at] = b"\x5f" * 3
    result = pack_field(data, raw, name, capacity=data_allocation(len(data)))
    checked = review.read_field(result)
    removed = {at for at, _ in sites}
    expected = {index: [ref for ref in refs if int(ref["script_offset"], 0) not in removed]
                for index, refs in layout.references.items()}
    expected = {index: refs for index, refs in expected.items() if refs}
    if checked.strings != layout.strings or checked.references != expected:
        raise ValueError("YOUGAN2: restoring message calls changed other text or references")
    return result


def native_codes(window, japanese_window, font):
    matched = dialogue_slots(window, packed_dialogue_repertoire(font))
    if not verified_dialogue_slots(matched):
        return {}, {}
    reading = {}
    reserved = {bytes((0xFE, slot)) for slot in runtime.SLOTS}
    for key, char in matched.items():
        raw = bytes.fromhex(key)
        if raw not in reserved and review.editable_glyph((raw, True)):
            reading[raw] = char

    # Compare shared symbols with Japanese before treating the original codes as printable Unicode.
    for raw in sorted(review.identical_glyphs(japanese_window, window)):
        if raw in reserved or review.read_string(raw + b"\xFF", 0, len(raw) + 1) != [(raw, True)]:
            continue
        if not review.editable_glyph((raw, True)):
            continue
        char = SHARED_PUNCTUATION.get(raw)
        if char is not None:
            reading[raw] = char
        else:
            char = review.render([(raw, True)])
            if char and len(char) == 1 and (" " <= char <= "~" or char in SYMBOLS):
                reading[raw] = char
    codes = {}
    for raw, char in reading.items():
        codes.setdefault(char, raw)
    if "・" in codes:
        codes["ㆍ"] = codes["・"]  # Existing translations may use the old CE alias.
    if sha256(window).hexdigest() == KOREAN_WINDOW_SHA256:
        codes.update(NATIVE_GLYPH_OVERRIDES)
        reading.update({raw: char for char, raw in NATIVE_GLYPH_OVERRIDES.items()})
        # The Japanese executable draws these bytes as ordinary glyphs. Keep
        # existing run boundaries and expose the matched tiles for exact edits.
        reading.update({bytes.fromhex(key): matched[key] for key in ("E0", "E1", "E2", "E3") if key in matched})
    return codes, reading


def field_native_codes(window, japanese_window, font):
    # FIELD can reuse the existing full-size capitals. Keep this out of the
    # base codec used to assign saved-name and shared small-font glyph IDs.
    codes, reading = native_codes(window, japanese_window, font)
    if sha256(window).hexdigest() == KOREAN_WINDOW_SHA256:
        from string import ascii_uppercase
        from font.name_keyboard import LATIN_CODES, letter_glyph

        korean_banks, japanese_banks = native_fonts(window)[1], native_fonts(japanese_window)[1]
        for character, raw in zip(ascii_uppercase, LATIN_CODES, strict=True):
            reference = bytes((normalCharsJP.index(character),))
            if letter_glyph(korean_banks, raw) != letter_glyph(japanese_banks, reference):
                raise ValueError(f"the native English {character} glyph differs from Japanese")
            codes[character], reading[raw] = raw, character
    return codes, reading


def map_name_codes(native, reading):
    # The Japanese menu displays these two verified native slots as map-name glyphs.
    aliases = {char: raw for raw, char in reading.items() if raw in (b"\xE1", b"\xE3")}
    return aliases | native


def with_japanese_capitals(font, japanese_window):
    characters, bitmaps, widths = font
    original_widths, atlases = native_fonts(japanese_window)
    _, _, atlas = atlases[0]
    bitmaps, widths = bytearray(bitmaps), bytearray(widths)
    for character in "ABCDEFGHIJKLMNOPQRSTUVWXYZ":
        original = normalCharsJP.index(character)
        x, y = original % 21 * 12, original // 21 * 12
        pixels = atlas.crop((x, y, x + 12, y + 12)).tobytes()
        index = characters.index(character)
        start = index * runtime.GLYPH_BYTES
        bitmaps[start:start + runtime.GLYPH_BYTES] = bytes(
            sum((pixel // 85) << (2 * shift) for shift, pixel in enumerate(pixels[row:row + 4]))
            for row in range(0, len(pixels), 4)
        )
        widths[index] = original_widths[original]
    # Story drafts also preserve these original Japanese punctuation glyphs.
    # Append only to the FIELD rendering view; the saved-name codebook stays fixed.
    from font.brackets import shifted
    characters = list(characters)
    for character in "・ー．αβ⑬":
        if character in characters:
            continue
        slot = normalCharsJP.index(character)
        pixels = atlas.crop((slot % 21 * 12, slot // 21 * 12,
                             slot % 21 * 12 + 12, slot // 21 * 12 + 12)).tobytes()
        bearing = original_widths[slot] >> 5
        levels = shifted(bytes(value // 85 for value in pixels), bearing)
        bitmaps.extend(sum(levels[at + shift] << (2 * shift) for shift in range(4))
                       for at in range(0, len(levels), 4))
        widths.append((original_widths[slot] & 31) + bearing)
        characters.append(character)
    return characters, bytes(bitmaps), bytes(widths)


def load_manifest(path):
    items = read_manifest(path)
    if not items and isinstance(items, list):
        meta = metadata_path(path)
        if meta is None or not meta.is_file() or not isinstance(read_view(path), dict):
            raise ValueError("the field edit manifest must contain a list of edits")
    return group_manifest(items)


def group_manifest(items):
    if not isinstance(items, list):
        raise ValueError("the field edit manifest must contain a list of edits")
    grouped = defaultdict(lambda: defaultdict(dict))
    if not items:
        return grouped
    expanded = []
    for entry in items:
        copies = entry.get("copies") if isinstance(entry, dict) else None
        if copies is None:
            expanded.append(entry)
            continue
        if not isinstance(copies, list) or not copies or not entry.get("unreferenced"):
            raise ValueError("unused dialogue copies require verified unreferenced source slots")
        base = {k: v for k, v in entry.items() if k != "copies"}
        for copy in copies:
            if (not isinstance(copy, dict) or not {"field", "string_id", "discs"} <= copy.keys()
                    or not copy.keys() <= {"field", "string_id", "discs", "japanese_hex", "patched_hex"}):
                raise ValueError("invalid unused dialogue copy")
            expanded.append(base | copy)
    items = expanded
    for entry in items:
        if not isinstance(entry, dict) or not isinstance(entry.get("field"), str):
            raise ValueError("each field edit must name a FIELD .DAT file")
        if "tutorial_block" in entry:
            from text import tutorial
            name, key, prepared = tutorial.load_entry(entry)
            for disc in prepared["discs"]:
                if key in grouped[disc][name]:
                    raise ValueError(f"repeated tutorial row: {name} {key}")
                grouped[disc][name][key] = prepared
            continue
        name = entry["field"].upper()
        number = entry["string_id"]
        discs = entry["discs"]
        if (not re.fullmatch(r"[A-Z0-9_]+\.DAT", name) or type(number) is not int
                or not 0 <= number <= (0x7FFE if entry.get("unreferenced") else 255)
                or not isinstance(discs, list) or not discs
                or any(type(disc) is not int or disc not in (1, 2, 3) for disc in discs)):
            raise ValueError("invalid field name, string number or disc list")
        if not isinstance(entry.get("japanese_hex"), str) or not isinstance(entry.get("patched_hex"), str):
            raise ValueError(f"{name} #{number}: provide both complete source strings in hexadecimal")
        japanese = bytes.fromhex(entry["japanese_hex"])
        patched = bytes.fromhex(entry["patched_hex"])
        label = f"{name} #{number}"
        modes = {"replace", "replace_runs", "rewrite_runs"} & entry.keys()
        unused = entry.get("unreferenced", False)
        if type(unused) is not bool or unused and modes != {"rewrite_runs"}:
            raise ValueError(f"{label}: invalid unused dialogue source guard")
        editor_window = entry.get("editor_window")
        if unused and editor_window is not None:
            raise ValueError(f"{label}: 미사용 대사는 표시할 창이 없어 창 크기를 지정할 수 없습니다")
        if entry.get("window_only") and editor_window is not None:
            for disc in discs:
                windows = grouped[disc][name]
                if number in windows:
                    raise ValueError(f"Disc {disc} {name} #{number}: repeated field edit")
                windows[number] = (japanese, patched, [], {}, None, None, None, False, None,
                                   False, False, False, False, editor_window, False)
            continue
        if not japanese or len(modes) != 1 or (not patched and "rewrite_runs" not in modes):
            raise ValueError(f"{label}: provide source bytes and choose one replacement format")
        japanese_layout = entry.get("japanese_layout", False)
        if type(japanese_layout) is not bool or (japanese_layout and "rewrite_runs" not in modes):
            raise ValueError(f"{label}: Japanese line breaks require a full rewrite")
        japanese_parentheses = entry.get("japanese_parentheses", False)
        if type(japanese_parentheses) is not bool or (japanese_parentheses and not japanese_layout):
            raise ValueError(f"{label}: replacing Japanese parentheses requires the Japanese layout")
        allow_empty_runs = entry.get("allow_empty_runs", False)
        if type(allow_empty_runs) is not bool or (allow_empty_runs and not japanese_layout):
            raise ValueError(f"{label}: empty text gaps require the original Japanese layout")
        flexible_layout = entry.get("flexible_layout", False)
        if type(flexible_layout) is not bool or flexible_layout and not japanese_layout:
            raise ValueError(f"{label}: flexible line/page breaks require the Japanese template")
        line_reflow = entry.get("line_reflow", False)
        if type(line_reflow) is not bool or line_reflow and (flexible_layout or "rewrite_runs" not in modes):
            raise ValueError(f"{label}: editing line breaks requires a complete rewrite")
        duplicate_of = entry.get("duplicate_of")
        if duplicate_of is not None and (
            "rewrite_runs" not in modes or japanese_layout or not patched
            or type(duplicate_of) is not int or not 0 <= duplicate_of <= 255 or duplicate_of == number
        ):
            raise ValueError(f"{label}: restoring a duplicate requires another string and a full rewrite")
        window_width = entry.get("window_width")
        if window_width is not None and (
            not isinstance(window_width, list) or len(window_width) != 2
            or any(type(value) is not int for value in window_width)
            or not 0 < window_width[0] < window_width[1] <= 320
        ):
            raise ValueError(f"{label}: provide the original and enlarged window widths")
        window_size = entry.get("window_size")
        if window_size is not None:
            if (window_width is not None or not japanese_layout or not isinstance(window_size, list)
                    or len(window_size) != 4 or any(type(value) is not int for value in window_size)):
                raise ValueError(f"{label}: restore a window by providing both original and enlarged dimensions")
            old_width, old_height, new_width, new_height = window_size
            if (not (0 < old_width <= new_width <= 304 and 0 < old_height <= new_height <= 217)
                    or (old_width, old_height) == (new_width, new_height)):
                raise ValueError(f"{label}: the restored window must fit inside the screen")
            window_width = [old_width, new_width, old_height, new_height]
        sizes = entry.get("window_sizes")
        if sizes is not None:
            if window_width is not None or not isinstance(sizes, list) or not sizes:
                raise ValueError(f"{label}: provide distinct guarded window definitions")
            offsets = set()
            for size in sizes:
                if (not isinstance(size, dict) or size.keys() not in ({"offset", "id", "before", "after"}, {"offset", "id", "before", "after", "discs"})
                        or type(size["offset"]) is not int or size["offset"] < 28
                        or type(size["id"]) is not int or not 0 <= size["id"] <= 255
                        or not isinstance(size["before"], list) or len(size["before"]) != 4
                        or not isinstance(size["after"], list) or len(size["after"]) != 2
                        or any(type(n) is not int for n in size["before"] + size["after"])):
                    raise ValueError(f"{label}: invalid guarded window definition")
                scope = size.get("discs", discs)
                if (not isinstance(scope, list) or not scope or any(type(n) is not int or n not in discs for n in scope)
                        or len(scope) != len(set(scope))
                        or any((n, size["offset"]) in offsets for n in scope)):
                    raise ValueError(f"{label}: overlapping or invalid per-disc window definitions")
                w, h = size["before"][2:]
                new_w, new_h = size["after"]
                if not (0 < w <= new_w <= max(304, w) and 0 < h <= new_h <= max(217, h)):
                    raise ValueError(f"{label}: enlarged windows must fit the native screen")
                offsets.update((n, size["offset"]) for n in scope)
            window_width = {"windows": sizes}
        substitutions, runs, rewrite = [], {}, None
        latin = entry.get("preserve_latin")
        if latin is not None and (
            "rewrite_runs" not in modes or not isinstance(latin, list) or not latin
            or any(not isinstance(value, str) or not review.LATIN.fullmatch(value) for value in latin)
        ):
            raise ValueError(f"{label}: provide the original Latin fragments for a full rewrite")
        if "replace_runs" in entry:
            changes = entry["replace_runs"]
            if not isinstance(changes, list) or not changes:
                raise ValueError(f"{label}: provide at least one dialogue run")
            for change in changes:
                if (not isinstance(change, dict) or type(change.get("run")) is not int
                        or change["run"] < 0 or change["run"] in runs or not isinstance(change.get("text"), str)):
                    raise ValueError(f"{label}: invalid or repeated dialogue run")
                value = normalize("NFC", change["text"])
                if value and not value.strip():
                    raise ValueError(f"{label}: a replacement run must contain visible text")
                runs[change["run"]] = value
            runs = {index: value for index, value in runs.items() if value}
            if not runs:
                continue
        elif "rewrite_runs" in entry:
            values = entry["rewrite_runs"]
            if (not isinstance(values, list) or not values or any(
                    not isinstance(value, str) or "\r" in value or not (flexible_layout or line_reflow) and "\n" in value
                    or (flexible_layout or line_reflow)
                    and review.CONTROL.search(value.replace("{NEW}", "") if flexible_layout else value) for value in values)
                    or not any(value.strip() for value in values)):
                raise ValueError(f"{label}: provide one visible replacement for each glyph run")
            rewrite = [normalize("NFC", value) for value in values]
        else:
            changes = entry["replace"]
            if (not isinstance(changes, list) or not changes
                    or any(not isinstance(change, dict) or not isinstance(change.get("bytes"), str)
                           or not isinstance(change.get("text"), str) or not change["text"] for change in changes)):
                raise ValueError(f"{label}: provide at least one glyph replacement")
            substitutions = [(bytes.fromhex(change["bytes"]), change["text"]) for change in changes]
            if any(not old for old, _ in substitutions):
                raise ValueError(f"{label}: the replaced glyph sequence cannot be empty")
        for disc in discs:
            if number in grouped[disc][name]:
                raise ValueError(f"Disc {disc} {name} #{number}: repeated field edit")
            scoped_window = window_width
            if isinstance(window_width, dict):
                scoped_window = {"windows": [row for row in sizes if disc in row.get("discs", discs)]}
            grouped[disc][name][number] = (
                japanese, patched, substitutions, runs, scoped_window, rewrite, latin, japanese_layout, duplicate_of,
                japanese_parentheses, allow_empty_runs, flexible_layout, line_reflow, editor_window, unused,
            )
    if not grouped:
        raise ValueError("the field edit manifest has no completed replacements")
    return grouped


def replace_glyphs(tokens, substitutions, codes, label, reading):
    # Match whole printable tokens so these edits cannot split a multi-byte glyph or a control.
    result = list(tokens)
    for old, text in substitutions:
        wanted = review.read_string(old + b"\xFF", 0, len(old) + 1)
        printable = all(review.editable_glyph((raw, glyph)) or (glyph and raw in reading)
                        for raw, glyph in wanted)
        if not wanted or not printable or b"".join(raw for raw, _ in wanted) != old:
            raise ValueError(f"{label}: the replacement bytes must be complete printable glyphs")
        size = len(wanted)
        positions = [i for i in range(len(result) - size + 1) if result[i:i + size] == wanted]
        if len(positions) != 1:
            raise ValueError(f"{label}: a glyph substitution must match exactly once")
        start = positions[0]
        result[start:start + size] = [(codes[char], True) for char in text]
    return b"".join(raw for raw, _ in result)


def replace_runs(tokens, changes, codes, label, reading, spans=None, flexible_layout=False, *, line_reflow=False):
    spans = list(review.glyph_runs(tokens)) if spans is None else spans
    if max(changes) >= len(spans):
        raise ValueError(f"{label}: the edited dialogue run does not exist")
    result = [raw for raw, _ in tokens]
    for index in sorted(changes, reverse=True):
        span = spans[index]
        previous = result[span]
        text = changes[index]
        if flexible_layout:
            if reading:
                raise ValueError("flexible text layout requires the Japanese template")
            encoded = []
            for part in re.split(r"(\{NEW\}|\n)", text.replace("{NEW}\n", "{NEW}")):
                encoded.extend([b"\xe8"] if part == "{NEW}" else [b"\xe7"] if part == "\n" else [codes[c] for c in part])
        else:
            encoded = [b"\xe7" if line_reflow and char == "\n" else codes[char] for char in text]
        if reading:
            old = [reading.get(raw) for raw in previous]
            for before, after, count in SequenceMatcher(None, old, text, autojunk=False).get_matching_blocks():
                # Both native space glyphs decode as ASCII space. Do not let a
                # matching run move a wide indent into prose (or vice versa).
                # The separate dialogue alignment pass handles line indents.
                for offset in range(count):
                    if text[after + offset] != " ":
                        encoded[after + offset] = previous[before + offset]
        result[span] = encoded
    return b"".join(result)


def ask_text_ids(data):
    """Index messages that can be passed to the choice spacing rule."""
    layout = review.read_field(data)
    return tuple(sorted(i for i, refs in layout.references.items()
                        if any(ref["opcode"] == "ask" for ref in refs)))


def editable_with_japanese_parentheses(token):
    return review.editable_glyph(token) or token == (b"\xe0", True)


def unreferenced_template(source):
    """Unused source text has no event consumers; keep its control tokens."""
    printable = lambda token: token[1] or token[0] in (b"\xe7", b"\xe8")
    return source, list(review.glyph_runs(source, printable)), {}


# FSHIP_25 #011: restore only the verified RAINBOW -> WHITE source reset.
ORIGINAL_COLOR_LAYOUTS = frozenset({
    ('ef12dd838da9e3c0e94bc90eaf409a5830d481168b031468d7620a74a61f81a7', 'a8b32a41ce5a4347cae2ce5e77746fd827a80467b179fb05005662a9f511282e'),
    ('ef12dd838da9e3c0e94bc90eaf409a5830d481168b031468d7620a74a61f81a7', 'ea0ccf192005b5f832a501303cd9e67f525a89bb82db83beb9746a1f9d8edba0'),
})


def rewrite_template(source, target, reading, japanese_layout=False, japanese_parentheses=False, allow_empty_runs=False,
                     flexible_layout=False, *, line_reflow=False):
    def glyph_spans(tokens, editable):
        if line_reflow:
            printable = editable
            editable = lambda token: printable(token) or token == (b"\xe7", False)
        if not allow_empty_runs:
            return list(review.glyph_runs(tokens, editable))
        result, start = [], 0
        for index, token in enumerate(tokens):
            if not editable(token):
                result.append(slice(start, index))
                start = index + 1
        result.append(slice(start, len(tokens)))
        return result

    if japanese_layout:
        source_controls = [raw for raw, glyph in source if not glyph and raw != b"\xe7"]
        target_controls = [raw for raw, glyph in target if not glyph and raw != b"\xe7"]
        if source_controls != target_controls:
            # A flattened message can omit the original page breaks and text colors.
            truncated_layout = not target_controls and all(
                raw == b"\xe8" or (len(raw) == 2 and raw[0] == 0xFE and 0xD4 <= raw[1] <= 0xD9)
                for raw in source_controls
            )
            # A localized line can omit one player name that was variable in the original.
            missing_name = any(
                len(raw) == 1 and 0xEA <= raw[0] <= 0xF2
                and source_controls[:index] + source_controls[index + 1:] == target_controls
                for index, raw in enumerate(source_controls)
            )
            # A damaged line can be missing a pause that the Japanese script used.
            missing_pauses = all(
                op == "equal" or (
                    op == "delete" and all(raw.startswith(b"\xfe\xdd") for raw in source_controls[start:end])
                )
                for op, start, end, _, _ in SequenceMatcher(None, source_controls, target_controls, autojunk=False).get_opcodes()
            )
            def presentation(raw):
                return (raw == b"\xe8"
                        or len(raw) == 1 and 0xEA <= raw[0] <= 0xF2
                        or len(raw) == 1 and 0xF6 <= raw[0] <= 0xF9
                        or len(raw) == 2 and raw[0] == 0xFE and 0xD2 <= raw[1] <= 0xD9
                        or raw == b"\xfe\xdc" or raw.startswith(b"\xfe\xdd"))
            # Restore original page/name/color/pause presentation. STR memory
            # slices, numeric substitutions, buttons and other controls must
            # still agree exactly with the patched event.
            original_presentation = (
                [raw for raw in source_controls if not presentation(raw)]
                == [raw for raw in target_controls if not presentation(raw)]
            )
            if not (truncated_layout or missing_name or missing_pauses or original_presentation):
                original_pair = tuple(sha256(b"".join(raw for raw, _ in tokens)).hexdigest()
                                      for tokens in (source, target))
                if original_pair not in ORIGINAL_COLOR_LAYOUTS:
                    raise ValueError("Japanese line breaks cannot change other dialogue controls")
    if japanese_layout or all(glyph and raw in (b"\x3f", b"\xe4") for raw, glyph in target):
        original_editable = editable_with_japanese_parentheses if japanese_parentheses else review.editable_glyph
        editable = lambda token: original_editable(token) or flexible_layout and token in ((b"\xe7", False), (b"\xe8", False))
        return source, glyph_spans(source, editable), {}

    def printable(token):
        raw, glyph = token
        return glyph and (raw in reading or review.editable_glyph(token))

    return target, glyph_spans(target, printable), reading


def replace_strings(layout, edits, name):
    raw = bytearray(layout.raw)
    relocated = {}
    for index, new in edits.items():
        span = layout.spans[index]
        shared = any(i != index and other is not None and other.start < span.stop and span.start <= other.stop
                     for i, other in enumerate(layout.spans))
        if shared or len(new) > span.stop - span.start:
            relocated[index] = new + b"\xFF"
        else:
            raw[span] = new.ljust(span.stop - span.start, b"\xFF")
    if not relocated:
        return raw

    # Keep the first pointer at the storage boundary used to recover the table's entry count.
    prefix = relocated.pop(0, b"")
    origin = layout.spans[0].start if prefix else layout.end
    added = bytearray()
    append_at = layout.end + len(prefix) - layout.table
    for index, text in relocated.items():
        offset = append_at + len(added)
        if offset > 0xFFFF:
            raise ValueError(f"{name}: a relocated string exceeds the native 16-bit offset")
        pack_into("<H", raw, layout.table + 2 + index * 2, offset)
        added.extend(text)

    if prefix:
        for index, span in enumerate(layout.spans[1:], 1):
            if index in relocated or span is None:
                continue
            offset = span.start + len(prefix) - layout.table
            if offset > 0xFFFF:
                raise ValueError(f"{name}: the shifted string exceeds the native 16-bit offset")
            pack_into("<H", raw, layout.table + 2 + index * 2, offset)

    growth = (len(prefix) + len(added) + 3) & ~3
    padding = growth - len(prefix) - len(added)
    old_end = layout.end - layout.table
    for index, span in enumerate(layout.spans):
        if span is not None:
            continue
        at = layout.table + 2 + index * 2
        offset, = unpack_from("<H", raw, at)
        if old_end <= offset < old_end + growth:
            # Keep an out-of-range pointer from addressing a newly appended string.
            offset += growth
            if offset > 0xFFFF:
                raise FieldCapacityError(f"{name}: the shifted unused string exceeds the native 16-bit offset")
            pack_into("<H", raw, at, offset)
    shift_sections(layout, raw, growth)
    return raw[:origin] + prefix + raw[origin:layout.end] + added + bytes(padding) + raw[layout.end:]


def shift_sections(layout, raw, growth):
    # Preserve the alignment and bytes of the extra blocks and the six following sections.
    for index, offset in enumerate(layout.extras):
        pack_into("<I", raw, layout.extras_at + 4 * index, offset + growth)
    for index, pointer in enumerate(layout.pointers[1:], 1):
        pack_into("<I", raw, 4 * index, pointer + growth)


def compact_strings(layout, edits, name, sort_by_text=False):
    start = layout.table + 2 + 2 * len(layout.spans)
    if any(span is None for span in layout.spans) or layout.spans[0].start != start:
        raise ValueError(f"{name}: cannot compact a field with an incomplete string table")
    order = list(range(len(layout.spans)))
    if sort_by_text:
        order[1:] = sorted(order[1:], key=lambda i: edits.get(i, bytes(layout.raw[layout.spans[i]])))
    unused = bytearray(layout.raw[start:layout.end])
    for span in layout.spans:
        begin, end = span.start - start, span.stop + 1 - start
        unused[begin:end] = bytes(end - begin)
    if unused.strip(b"\0\xff"):
        # Keep unindexed retail/patch data at its exact address. Compact only
        # the indexed strings around those barriers; never discard opaque bytes.
        covered = bytearray(layout.end - start)
        for span in layout.spans:
            covered[span.start - start:span.stop + 1 - start] = bytes([1]) * (span.stop + 1 - span.start)
        barriers, at = [], 0
        while at < len(covered):
            if covered[at]:
                at += 1
                continue
            end = at + 1
            while end < len(covered) and not covered[end]:
                end += 1
            if bytes(layout.raw[start + at:start + end]).strip(b"\0\xff"):
                barriers.append((start + at - layout.table, start + end - layout.table))
            at = end
        table = bytearray(layout.raw[layout.table:layout.end])
        for span in layout.spans:
            begin, end = span.start - layout.table, span.stop + 1 - layout.table
            table[begin:end] = bytes(end - begin)
        cursor, offsets = start - layout.table, {}
        for index in order:
            span = layout.spans[index]
            value = edits.get(index, bytes(layout.raw[span]))
            if value not in offsets:
                length = len(value) + 1
                for begin, end in barriers:
                    if cursor < end and cursor + length > begin:
                        cursor = end
                if index == 0 and cursor != start - layout.table:
                    raise ValueError(f"{name}: the first string cannot cross opaque data")
                if cursor + length > len(table):
                    table.extend(bytes(cursor + length - len(table)))
                offsets[value] = cursor
                table[cursor:cursor + length] = value + b"\xff"
                cursor += length
            offset = offsets[value]
            if offset > 0xFFFF:
                raise ValueError(f"{name}: a compacted string exceeds the native 16-bit offset")
            pack_into("<H", table, 2 + index * 2, offset)
        for begin, end in barriers:
            if table[begin:end] != layout.raw[layout.table + begin:layout.table + end]:
                raise ValueError(f"{name}: compaction changed opaque data")
        table.extend(bytes((layout.end - layout.table - len(table)) % 4))
        raw = bytearray(layout.raw)
        shift_sections(layout, raw, len(table) - (layout.end - layout.table))
        return raw[:layout.table] + table + raw[layout.end:]

    table = bytearray(layout.raw[layout.table:start])
    offsets = {}
    for index in order:
        span = layout.spans[index]
        value = edits.get(index, bytes(layout.raw[span]))
        if value not in offsets:
            # A native string pointer may share a terminated suffix, including
            # the empty string. Keep string 0 first: its offset encodes the count.
            shared = next((offset + len(previous) - len(value)
                           for previous, offset in offsets.items() if previous.endswith(value)), None)
            offsets[value] = len(table) if shared is None else shared
            if shared is None:
                table.extend(value + b"\xff")
        offset = offsets[value]
        if offset > 0xFFFF:
            raise ValueError(f"{name}: a compacted string exceeds the native 16-bit offset")
        pack_into("<H", table, 2 + index * 2, offset)
    previous_size = layout.end - layout.table
    table.extend(bytes((previous_size - len(table)) % 4))
    raw = bytearray(layout.raw)
    shift_sections(layout, raw, len(table) - previous_size)
    return raw[:layout.table] + table + raw[layout.end:]


def glyph_inventory_view(name, source, source_refs, layout, edits):
    # These two BLACKBG5 debug messages display the currently loaded font's tiles.
    # Keep both strings intact, but do not reserve the blank tiles they enumerate.
    if name != "BLACKBG5.DAT" or any(span is None for span in layout.spans):
        return layout.raw
    rows = ((9, "0x086c", "db70b8ed4de709afd35d4ba00bee87d60d91592a5913b070d6d7ee550f59b372"),
            (10, "0x0879", "aa480b0f029a81e73b450e469bb7efdd206d0c7a1d449ea5862d0867ffb97467"))
    allocation = bytearray(layout.raw)
    for index, address, digest in rows:
        references = [{"opcode": "mes", "script_offset": address, "window": 1,
                       "preceding_entries": [["zangan", 1]]}]
        if (index in edits or index >= min(len(source), len(layout.spans))
                or source[index] is None or source_refs.get(index) != references
                or layout.references.get(index) != references):
            return layout.raw
        span = layout.spans[index]
        if (sha256(b"".join(raw for raw, _ in source[index])).hexdigest() != digest
                or sha256(layout.raw[span]).hexdigest() != digest
                or any(other.start <= span.stop and span.start <= other.stop
                       for i, other in enumerate(layout.spans) if i != index)):
            return layout.raw
        at = span.start
        for raw, glyph in layout.strings[index]:
            if glyph and len(raw) == 2 and raw[0] == 0xFE and raw[1] in runtime.SLOTS:
                allocation[at] = 0
            at += len(raw)
    return allocation


def rewritten_glyph_inventory(layout, edits, allocation):
    # Unused Japanese strings can occupy every scratch glyph even when the
    # current edit replaces those strings. Reserve only glyphs that survive.
    if not any(entry[-1] for entry in edits.values()):
        return allocation
    rewritten = {index for index, entry in edits.items() if entry[5] is not None}
    protected = bytearray(len(layout.raw))
    for index, span in enumerate(layout.spans):
        if span is not None and index not in rewritten:
            protected[span] = b"\x01" * (span.stop - span.start)
    result = bytearray(allocation)
    for index in rewritten:
        at = layout.spans[index].start
        for raw, glyph in layout.strings[index]:
            if (glyph and len(raw) == 2 and raw[0] == 0xFE and raw[1] in runtime.SLOTS
                    and not any(protected[at:at + 2])):
                result[at] = 0
            at += len(raw)
    return result


def add_field(number, name, jp, current, font, edits, natives=None, tutorials=None, *, advances=None,
              align_quotes=False, sizing=None, allow_relocation=False):
    source, source_refs, source_error = review.field_data(jp)
    current = restore_save_help(name, current, edits)
    layout = review.read_field(current)
    target = layout.strings
    if name == "NVMKIN32.DAT" and 134 in edits and number in (2, 3):
        source = list(source)
        source_refs = dict(source_refs)
        source[134] = legacy_composite(number, name, 134, review.read_field(jp), layout)
        source_refs[134] = layout.references[134]
    if source_error or layout.warning:
        raise ValueError(f"Disc {number} {name}: could not validate the field script")
    native, reading = natives or ({}, {})
    tutorial_edits, tutorial_native, tutorial_widths = tutorials or ({}, {}, {})
    map_names = set()
    window_edits = {}
    fixed_windows = set()
    line_edits = set()
    requests = {}
    for i, (japanese, patched, substitutions, runs, window_width, rewrite, latin, japanese_layout, duplicate_of, parentheses,
            empty_runs, flexible, line_reflow, editor_window, unused) in edits.items():
        if line_reflow:
            line_edits.add(i)
        label = f"Disc {number} {name} #{i}"
        if i >= min(len(source), len(target)) or source[i] is None or target[i] is None:
            raise ValueError(f"{label}: unavailable dialogue string")
        if unused and (source_refs.get(i) or layout.references.get(i)):
            raise ValueError(f"{label}: the unused source slot is called by an event")
        if bytes(layout.raw[layout.spans[i]]) != patched:
            raise ValueError(f"{label}: the current Korean text does not match")
        if review.join_bytes(source[i]) != japanese.hex(" ").upper():
            raise ValueError(f"{label}: the Japanese original does not match")
        if duplicate_of is not None and (
            duplicate_of >= min(len(source), len(target)) or source[duplicate_of] is None
            or target[duplicate_of] != target[i] or source[duplicate_of] == source[i]
        ):
            raise ValueError(f"{label}: the patched duplicate must have a different Japanese original")
        if editor_window is not None:
            requests[i] = editor_window
            if not (substitutions or runs or rewrite):
                continue
        original = review.render(source[i])
        literal = normalize("NFKC", review.CONTROL.sub("", original or ""))
        if not review.JAPANESE.search(literal):
            original_runs = [review.render(source[i][span]) for span in review.glyph_runs(source[i])]
            if (japanese_layout or duplicate_of is not None or not latin or rewrite != original_runs
                    or [raw for raw, glyph in source[i] if not glyph]
                    != [raw for raw, glyph in target[i] if not glyph]):
                raise ValueError(f"{label}: a Latin-only source permits glyph restoration only")
        if review.LATIN.findall(literal) != (latin or []):
            raise ValueError(f"{label}: the protected Latin fragments differ from the original")
        events = Counter((ref["opcode"], ref["window"]) for ref in source_refs.get(i, []))
        current_events = Counter((ref["opcode"], ref["window"]) for ref in layout.references.get(i, []))
        indirect = (name, i) in INDIRECT_STATUS_MESSAGES and not events and not current_events
        if not unused and not indirect and (not events or events != current_events):
            raise ValueError(f"{label}: the original and patched script references do not match")
        if (not unused and (runs or rewrite) and len(source) != len(target)
                and not (name == "NVMKIN32.DAT" and i == 134 and number in (2, 3))):
            from text.workspace import _reference_keys
            if (_reference_keys(review.read_field(jp)).get(i)
                    != _reference_keys(layout).get(i)):
                raise ValueError(f"{label}: differing message counts require identical actor/script calls")
        if events and all(opcode == "mpnam" for opcode, _ in events):
            map_names.add(i)
        if flexible and any(ref["opcode"] == "ask" for ref in layout.references.get(i, ())):
            raise ValueError(f"{label}: choice rows cannot be reflowed")
        if isinstance(window_width, dict):
            for size in window_width["windows"]:
                at = size["offset"]
                if (at + 10 > layout.table or layout.raw[at] not in (0x2F, 0x50)
                        or layout.raw[at + 1] != size["id"]
                        or list(unpack_from("<4h", layout.raw, at + 2)) != size["before"]):
                    raise ValueError(f"{label}: the guarded window definition changed")
                window_edits[at + 6] = max(window_edits.get(at + 6, 0), size["after"][0])
                window_edits[at + 8] = max(window_edits.get(at + 8, 0), size["after"][1])
        elif window_width is not None:
            old_width, new_width, *heights = window_width
            for ref in layout.references[i]:
                attached = review.adjacent_window(layout, ref)
                if attached is None:
                    raise ValueError(f"{label}: the message has no matching adjacent window size opcode")
                at, (left, _, width, height) = attached
                fixed_windows.add(at)
                # FieldDialogSetSize shifts wide windows left to keep their right edge at x=312.
                if width != old_width or not 0 <= left < 320 or new_width > 304:
                    raise ValueError(f"{label}: the original window width differs or the enlargement leaves the screen")
                window_edits[at + 6] = max(window_edits.get(at + 6, 0), new_width)
                if heights:
                    old_height, new_height = heights
                    if height != old_height:
                        raise ValueError(f"{label}: the original window height differs")
                    window_edits[at + 8] = max(window_edits.get(at + 8, 0), new_height)

    map_codes = map_name_codes(native, reading)
    requested = []
    for i, (_, _, substitutions, runs, _, rewrite, _, _, _, _, _, flexible, line_reflow, _, _) in edits.items():
        available = map_codes if i in map_names else native
        requested.extend(new for _, new in substitutions)
        requested.extend(char for text in (rewrite if rewrite is not None else runs.values())
                         for char in (text.replace("{NEW}", "").replace("\n", "") if flexible else
                                      text.replace("\n", "") if line_reflow else text) if char not in available)
    requested.extend(char for entry in tutorial_edits.values() for char in entry["text"] if char not in tutorial_native)
    codes, payload = {}, b""
    if requested:
        # The second DAT pointer starts the walkmesh after the event section.
        event_end = layout.pointers[1] - runtime.MAP_HEADER_RAM
        try:
            allocation = glyph_inventory_view(name, source, source_refs, layout, edits)
            allocation = rewritten_glyph_inventory(layout, edits, allocation)
            codes, payload = runtime.glyph_records(allocation, font, "".join(requested), event_end=event_end)
        except ValueError as exc:
            raise ValueError(f"Disc {number} {name}: {exc}") from exc
    run_codes = codes | native
    map_run_codes = codes | map_codes
    texts = {}
    for i, (_, _, substitutions, runs, _, rewrite, _, japanese_layout, duplicate_of, parentheses,
            empty_runs, flexible, line_reflow, _, unused) in edits.items():
        label = f"Disc {number} {name} #{i}"
        selected_codes = map_run_codes if i in map_names else run_codes
        if rewrite is not None:
            # A verified overwrite has no usable Korean text controls at this index.
            if unused:
                template, spans, matches = unreferenced_template(source[i])
            else:
                existing = [] if duplicate_of is not None else target[i]
                template, spans, matches = rewrite_template(source[i], existing, reading, japanese_layout, parentheses,
                                                           empty_runs, flexible, line_reflow=line_reflow)
            if len(rewrite) != len(spans):
                raise ValueError(f"{label}: expected {len(spans)} replacement glyph runs")
            result = replace_runs(template, dict(enumerate(rewrite)), selected_codes, label, matches, spans, flexible,
                                  line_reflow=line_reflow)
        elif runs:
            result = replace_runs(target[i], runs, selected_codes, label, reading)
        else:
            result = replace_glyphs(target[i], substitutions, codes, label, reading)
        choice_rows = set()
        for ref in layout.references.get(i, ()):
            if ref["opcode"] == "ask":
                at = 28 + int(ref["script_offset"], 16)
                first, last = layout.raw[at + 4:at + 6]
                choice_rows.update(range(first, last + 1))
        if choice_rows and target[i]:
            result = preserve_choice_indents(target[i], result, choice_rows)
        if result != bytes(layout.raw[layout.spans[i]]):
            texts[i] = result
    if (line_edits or requests) and advances is None:
        raise ValueError(f"Disc {number} {name}: dialogue layout edits require native FIELD metrics")
    if advances is not None and edits:
        from text.field_layout import resize_ordinary
        font_widths = dict(zip(font[0], font[2], strict=True)) if codes and 13 in font[2] else {}
        added = {code: char for char, code in codes.items()}
        # FIELD glyph records carry the packed native bearing and glyph advance.
        added_widths = {code: (width & 31) + (width >> 5)
                        for code, char in added.items() if (width := font_widths.get(char)) is not None}
        window_edits.update(resize_ordinary(
            layout, texts, advances | added_widths, added, window_edits, fixed_windows,
            f"Disc {number} {name}", align_quotes=align_quotes, line_edits=line_edits, edited=edits,
            requested=requests, sizing=sizing,
        ))
    if not texts and not window_edits and not tutorial_edits:
        return current, None

    capacity = data_allocation(len(current))

    def pack_map(combined):
        if tutorial_edits:
            from text import tutorial
            combined = tutorial.replace_extras(jp, layout, combined, tutorial_edits, codes | tutorial_native, tutorial_widths)
        for address, new_width in window_edits.items():
            pack_into("<H", combined, address, new_width)
        trailer = None
        if payload:
            at = (len(combined) + 3) & ~3
            trailer = runtime.MAP_HEADER_RAM + at
            combined = combined.ljust(at, b"\0") + payload
        if runtime.MAP_HEADER_RAM + len(combined) > runtime.MAP_TEXTURE_RAM:
            raise FieldCapacityError(f"Disc {number} {name}: the expanded field overlaps the texture buffer")
        result = pack_field(current, combined, name, capacity=capacity, allow_overflow=True)
        return result, combined, trailer

    # A partially invalid table cannot be reordered. The append path preserves
    # invalid slots and is still subject to the round-trip and raw RAM guards.
    complete = (layout.spans and all(span is not None for span in layout.spans)
                and layout.spans[0].start == layout.table + 2 + 2 * len(layout.spans))
    attempts = [lambda: replace_strings(layout, texts, name)]
    if complete:
        attempts.extend((lambda: compact_strings(layout, texts, name),
                         lambda: compact_strings(layout, texts, name, sort_by_text=True)))
    best = None
    for build_body in attempts:
        try:
            candidate = pack_map(build_body())
        except FieldCapacityError as exc:
            limit = exc
            continue
        if len(candidate[0]) <= capacity:
            best = candidate
            break
        if best is None or len(candidate[0]) < len(best[0]):
            best = candidate
    if best is None:
        raise limit
    result, combined, trailer = best
    if len(result) > capacity and not allow_relocation:
        raise FieldCapacityError(f"{name}: data exceeds the original file allocation")

    checked = review.read_field(result)
    expected = [bytes(layout.raw[span]) if span is not None else None for span in layout.spans]
    for index, text in texts.items():
        expected[index] = text
    actual = [bytes(checked.raw[span]) if span is not None else None for span in checked.spans]
    if checked.warning or checked.raw != combined or expected != actual or checked.references != layout.references:
        raise ValueError(f"{name}: the field glyph trailer failed verification")
    return result, trailer


def encode_field_job(number, name, jp, current, font, rows, natives, tutorials, advances, align_quotes):
    sizes = {}
    data, trailer = add_field(number, name, jp, current, font, rows, natives,
                              tutorials=tutorials, advances=advances, align_quotes=align_quotes,
                              sizing=sizes, allow_relocation=True)
    return data, trailer, sizes


def apply(project, number, disc, fields, font, edits, fix_names=False, *, display_window=None, align_quotes=False,
          cache=None, window_sizing=None):
    from build.cache import key, remember
    from build.parallel import cpu_bound
    from font.stage import advances, window_sections

    maps = {}
    window = disc.file("INIT", "WINDOW.BIN")[1]
    japanese_window = None
    dialogue_font = None
    natives = None
    extra_font = None
    width_table = window_sections(display_window if display_window is not None else window)[-1]
    font_key = key(cache.disc_version(number), font, width_table, align_quotes, cache.files((cache.codebook,))) if cache else None
    native_advances = None
    content_font = None
    if edits:
        locations = disc.directory(*disc.root["FIELD"])
        with image_path(project / "OriginalROM-JP", number).open("rb") as stream:
            original = Disc(stream)
            for name, edits_for_map in edits.items():
                lba, stock_size = locations[name]
                initial = fields.get(name)
                base = None

                def current_field():
                    nonlocal base
                    if base is None:
                        stock = disc.read(lba, stock_size) if initial is None else initial
                        base = restore_split_messages(name, stock)
                    return base

                version = None
                if cache:
                    # The save-help restoration only inserts a MES, never an ASK.
                    # Choice rows and their original indent bytes come from this
                    # disc's field data (or the prepared opening override).
                    choice_ids = remember(cache, "FIELD 선택지 참조", (number, name),
                                          key(cache.disc_version(number), initial),
                                          lambda: ask_text_ids(current_field()))
                    version = key(font_key, initial, edits_for_map)
                    if any(index in edits_for_map for index in choice_ids):
                        version = key(version, cache.tool("FIELD 선택지 여백"))

                def generate():
                    nonlocal japanese_window, dialogue_font, natives, extra_font, native_advances, content_font
                    jp = original.file("FIELD", name)[1]
                    current = current_field()
                    if dialogue_font is None:
                        japanese_window = original.file("INIT", "WINDOW.BIN")[1]
                        natives = field_native_codes(window, japanese_window, font)
                        dialogue_font = with_japanese_capitals(font, japanese_window)
                        native_advances = advances(display_window if display_window is not None else window)
                    if cache and content_font is None:
                        content_font = key(font, window, japanese_window, width_table, align_quotes)

                    def edit():
                        nonlocal extra_font
                        extra_edits = {k: value for k, value in edits_for_map.items() if isinstance(k, tuple)}
                        ordinary = {k: value for k, value in edits_for_map.items() if isinstance(k, int)}
                        tutorial_context = None
                        if extra_edits:
                            if extra_font is None:
                                from text.legacy_codebook import large_text_codes

                                extra_codes = large_text_codes(window, japanese_window, font)
                                metric = native_fonts(window)[0]
                                widths = dict(zip(dialogue_font[0], dialogue_font[2]))
                                bases = {0xFA: 231, 0xFB: 441, 0xFC: 672, 0xFD: 882, 0xFE: 1092}
                                for char, code in extra_codes.items():
                                    index = code[0] if len(code) == 1 else bases[code[0]] + code[1]
                                    widths[char] = (metric[index] & 31) + (metric[index] >> 5)
                                extra_font = extra_codes, widths
                            tutorial_context = extra_edits, *extra_font
                        return cpu_bound(encode_field_job, number, name, jp, current, dialogue_font,
                                         ordinary, natives, tutorial_context, native_advances, align_quotes)

                    if cache is None:
                        return edit()
                    content = key(content_font, name, jp, current, edits_for_map)
                    return cache.reuse_in_run("FIELD 대사", (number, name), content, edit)

                fields[name], trailer, sizes = remember(cache, "FIELD 대사", (number, name), version, generate)
                if window_sizing is not None:
                    window_sizing[number, name] = sizes
                revised_size = len(fields[name])
                if revised_size > data_allocation(stock_size):
                    # Register glyphs against the existing row. Disc assembly
                    # updates the row's address and length when allocating the DAT.
                    revised_size = stock_size
                if trailer is not None or revised_size != stock_size:
                    maps[lba, stock_size] = trailer, revised_size
    if maps or fix_names:
        variable_widths = 13 in font[2]
        version = key(cache.disc_version(number), maps, variable_widths, fix_names) if cache else None

        def generate_overlay():
            stock = disc.file("FIELD", runtime.FIELD_OVERLAY)[1]
            return runtime.patch_overlay(stock, maps, window, variable_widths=variable_widths, fix_names=fix_names)

        fields[runtime.FIELD_OVERLAY] = remember(cache, "FIELD 로더", number, version, generate_overlay)
    return fields
