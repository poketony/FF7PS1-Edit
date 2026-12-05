import json
import re
from collections import Counter, defaultdict
from difflib import SequenceMatcher
from hashlib import sha256
from struct import pack_into, unpack_from
from unicodedata import normalize

from text.workspace import metadata_path, read_manifest

from common.disc import Disc, data_allocation, image_path
from common.field import FieldCapacityError, pack_field
from font import field_runtime as runtime
from font.rasterize import SYMBOLS
from font.stage import dialogue_slots, native_fonts, packed_dialogue_repertoire, verified_dialogue_slots
from text import review
from text.ff7tools.ff7text import normalCharsJP


KOREAN_WINDOW_SHA256 = "4ba4c4bbbe5192cfeaea9fbf6beb9a81f7aba2056a0cc1bc8bb2061781477a84"
NATIVE_GLYPH_OVERRIDES = {
    " ": b"\xE4", ",": b"\x3D", ".": b"\x3E", "해": b"\x01", "헤": b"\x46", "핸": b"\xFC\x91",
}
SHARED_PUNCTUATION = {b"\xCE": "ㆍ"}


INDIRECT_STATUS_MESSAGES = {("TIN_2.DAT", 2), ("TIN_3.DAT", 2),
                            ("TIN_4.DAT", 2), ("TIN_4.DAT", 5)}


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
    if sha256(window).hexdigest() == KOREAN_WINDOW_SHA256:
        codes.update(NATIVE_GLYPH_OVERRIDES)
        reading.update({raw: char for char, raw in NATIVE_GLYPH_OVERRIDES.items()})
        # The Japanese executable draws these bytes as ordinary glyphs. Keep
        # existing run boundaries and expose the matched tiles for exact edits.
        reading.update({bytes.fromhex(key): matched[key] for key in ("E0", "E1", "E2", "E3") if key in matched})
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
    for character in "・ー．":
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
    grouped = defaultdict(lambda: defaultdict(dict))
    items = read_manifest(path)
    if not isinstance(items, list):
        raise ValueError("the field edit manifest must contain a list of edits")
    if not items:
        meta = metadata_path(path)
        if meta is not None and meta.is_file() and isinstance(json.loads(path.read_text(encoding="utf-8-sig")), dict):
            return grouped
        raise ValueError("the field edit manifest must contain a list of edits")
    for entry in items:
        if not isinstance(entry, dict) or not isinstance(entry.get("field"), str):
            raise ValueError("each field edit must name a FIELD .DAT file")
        name = entry["field"].upper()
        number = entry["string_id"]
        discs = entry["discs"]
        if (not re.fullmatch(r"[A-Z0-9_]+\.DAT", name) or type(number) is not int
                or not 0 <= number <= 255 or not isinstance(discs, list) or not discs
                or any(type(disc) is not int or disc not in (1, 2, 3) for disc in discs)):
            raise ValueError("invalid field name, string number or disc list")
        if not isinstance(entry.get("japanese_hex"), str) or not isinstance(entry.get("patched_hex"), str):
            raise ValueError(f"{name} #{number}: provide both complete source strings in hexadecimal")
        japanese = bytes.fromhex(entry["japanese_hex"])
        patched = bytes.fromhex(entry["patched_hex"])
        label = f"{name} #{number}"
        modes = {"replace", "replace_runs", "rewrite_runs"} & entry.keys()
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
            if (not (0 < old_width <= new_width <= 304 and 0 < old_height <= new_height <= 216)
                    or (old_width, old_height) == (new_width, new_height)):
                raise ValueError(f"{label}: the restored window must fit inside the screen")
            window_width = [old_width, new_width, old_height, new_height]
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
                    not isinstance(value, str) or "\r" in value or "\n" in value for value in values)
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
            grouped[disc][name][number] = (
                japanese, patched, substitutions, runs, window_width, rewrite, latin, japanese_layout, duplicate_of,
                japanese_parentheses, allow_empty_runs,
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


def replace_runs(tokens, changes, codes, label, reading, spans=None):
    spans = list(review.glyph_runs(tokens)) if spans is None else spans
    if max(changes) >= len(spans):
        raise ValueError(f"{label}: the edited dialogue run does not exist")
    result = [raw for raw, _ in tokens]
    for index in sorted(changes, reverse=True):
        span = spans[index]
        previous = result[span]
        text = changes[index]
        encoded = [codes[char] for char in text]
        if reading:
            old = [reading.get(raw) for raw in previous]
            for before, after, count in SequenceMatcher(None, old, text, autojunk=False).get_matching_blocks():
                encoded[after:after + count] = previous[before:before + count]
        result[span] = encoded
    return b"".join(result)


def editable_with_japanese_parentheses(token):
    return review.editable_glyph(token) or token == (b"\xe0", True)


def rewrite_template(source, target, reading, japanese_layout=False, japanese_parentheses=False, allow_empty_runs=False):
    def glyph_spans(tokens, editable):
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
                raise ValueError("Japanese line breaks cannot change other dialogue controls")
    if japanese_layout or all(glyph and raw in (b"\x3f", b"\xe4") for raw, glyph in target):
        editable = editable_with_japanese_parentheses if japanese_parentheses else review.editable_glyph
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


def compact_strings(layout, edits, name):
    start = layout.table + 2 + 2 * len(layout.spans)
    if any(span is None for span in layout.spans) or layout.spans[0].start != start:
        raise ValueError(f"{name}: cannot compact a field with an incomplete string table")
    unused = bytearray(layout.raw[start:layout.end])
    for span in layout.spans:
        begin, end = span.start - start, span.stop + 1 - start
        unused[begin:end] = bytes(end - begin)
    if unused.strip(b"\0\xff"):
        raise ValueError(f"{name}: cannot compact a field with non-padding data between strings")

    table = bytearray(layout.raw[layout.table:start])
    offsets = {}
    for index, span in enumerate(layout.spans):
        value = edits.get(index, bytes(layout.raw[span]))
        if value not in offsets:
            offsets[value] = len(table)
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


def add_field(number, name, jp, current, font, edits, natives=None):
    source, source_refs, source_error = review.field_data(jp)
    layout = review.read_field(current)
    target = layout.strings
    if source_error or layout.warning:
        raise ValueError(f"Disc {number} {name}: could not validate the field script")
    native, reading = natives or ({}, {})
    map_names = set()
    window_edits = {}
    for i, (japanese, patched, _, runs, window_width, rewrite, latin, japanese_layout, duplicate_of, _, _) in edits.items():
        label = f"Disc {number} {name} #{i}"
        if i >= min(len(source), len(target)) or source[i] is None or target[i] is None:
            raise ValueError(f"{label}: unavailable dialogue string")
        if bytes(layout.raw[layout.spans[i]]) != patched:
            raise ValueError(f"{label}: the current Korean text does not match")
        if review.join_bytes(source[i]) != japanese.hex(" ").upper():
            raise ValueError(f"{label}: the Japanese original does not match")
        if duplicate_of is not None and (
            duplicate_of >= min(len(source), len(target)) or source[duplicate_of] is None
            or target[duplicate_of] != target[i] or source[duplicate_of] == source[i]
        ):
            raise ValueError(f"{label}: the patched duplicate must have a different Japanese original")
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
        if rewrite is not None and review.LATIN.findall("\n".join(rewrite)) != (latin or []):
            raise ValueError(f"{label}: the rewrite changed the protected Latin fragments")
        events = Counter((ref["opcode"], ref["window"]) for ref in source_refs.get(i, []))
        current_events = Counter((ref["opcode"], ref["window"]) for ref in layout.references.get(i, []))
        indirect = (name, i) in INDIRECT_STATUS_MESSAGES and not events and not current_events
        if not indirect and (not events or events != current_events):
            raise ValueError(f"{label}: the original and patched script references do not match")
        if (runs or rewrite) and len(source) != len(target):
            from text.workspace import _reference_keys
            if (_reference_keys(review.read_field(jp)).get(i)
                    != _reference_keys(layout).get(i)):
                raise ValueError(f"{label}: differing message counts require identical actor/script calls")
        if events and all(opcode == "mpnam" for opcode, _ in events):
            map_names.add(i)
        if window_width is not None:
            old_width, new_width, *heights = window_width
            for ref in layout.references[i]:
                attached = review.adjacent_window(layout, ref)
                if attached is None:
                    raise ValueError(f"{label}: the message has no matching adjacent window size opcode")
                at, (left, _, width, height) = attached
                # FieldDialogSetSize shifts wide windows left to keep their right edge at x=312.
                if width != old_width or not 0 <= left < 320 or new_width > 304:
                    raise ValueError(f"{label}: the original window width differs or the enlargement leaves the screen")
                window_edits[at + 6] = new_width
                if heights:
                    old_height, new_height = heights
                    if height != old_height:
                        raise ValueError(f"{label}: the original window height differs")
                    window_edits[at + 8] = new_height

    map_codes = map_name_codes(native, reading)
    requested = []
    for i, (_, _, substitutions, runs, _, rewrite, _, _, _, _, _) in edits.items():
        available = map_codes if i in map_names else native
        requested.extend(new for _, new in substitutions)
        requested.extend(char for text in (rewrite if rewrite is not None else runs.values())
                         for char in text if char not in available)
    codes, payload = runtime.glyph_records(layout.raw, font, "".join(requested)) if requested else ({}, b"")
    run_codes = codes | native
    map_run_codes = codes | map_codes
    texts = {}
    for i, (_, _, substitutions, runs, _, rewrite, _, japanese_layout, duplicate_of, parentheses, empty_runs) in edits.items():
        label = f"Disc {number} {name} #{i}"
        selected_codes = map_run_codes if i in map_names else run_codes
        if rewrite is not None:
            # A verified overwrite has no usable Korean text controls at this index.
            existing = [] if duplicate_of is not None else target[i]
            template, spans, matches = rewrite_template(source[i], existing, reading, japanese_layout, parentheses, empty_runs)
            if len(rewrite) != len(spans):
                raise ValueError(f"{label}: expected {len(spans)} replacement glyph runs")
            result = replace_runs(template, dict(enumerate(rewrite)), selected_codes, label, matches, spans)
        elif runs:
            result = replace_runs(target[i], runs, selected_codes, label, reading)
        else:
            result = replace_glyphs(target[i], substitutions, codes, label, reading)
        if result != bytes(layout.raw[layout.spans[i]]):
            texts[i] = result
    if not texts and not window_edits:
        return current, None

    def pack_map(combined):
        for address, new_width in window_edits.items():
            pack_into("<H", combined, address, new_width)
        trailer = None
        if payload:
            at = (len(combined) + 3) & ~3
            trailer = runtime.MAP_HEADER_RAM + at
            combined = combined.ljust(at, b"\0") + payload
        if runtime.MAP_HEADER_RAM + len(combined) > runtime.MAP_TEXTURE_RAM:
            raise FieldCapacityError(f"Disc {number} {name}: the expanded field overlaps the texture buffer")
        return pack_field(current, combined, name, capacity=data_allocation(len(current))), combined, trailer

    try:
        result, combined, trailer = pack_map(replace_strings(layout, texts, name))
    except FieldCapacityError:
        result, combined, trailer = pack_map(compact_strings(layout, texts, name))
    checked = review.read_field(result)
    expected = [bytes(layout.raw[span]) if span is not None else None for span in layout.spans]
    for index, text in texts.items():
        expected[index] = text
    actual = [bytes(checked.raw[span]) if span is not None else None for span in checked.spans]
    if checked.raw != combined or expected != actual or checked.references != layout.references:
        raise ValueError(f"{name}: the field glyph trailer failed verification")
    return result, trailer


def apply(project, number, disc, fields, font, edits, fix_names=False):
    reference = image_path(project / "OriginalROM-JP", number)
    maps = {}
    window = disc.file("INIT", "WINDOW.BIN")[1]
    with reference.open("rb") as stream:
        original = Disc(stream)
        _, japanese_window = original.file("INIT", "WINDOW.BIN")
        natives = native_codes(window, japanese_window, font)
        dialogue_font = with_japanese_capitals(font, japanese_window)
        for name, edits_for_map in edits.items():
            lba, stock = disc.file("FIELD", name)
            jp = original.file("FIELD", name)[1]
            fields[name], trailer = add_field(
                number, name, jp, restore_split_messages(name, fields.get(name, stock)),
                dialogue_font, edits_for_map, natives,
            )
            if trailer is not None or len(fields[name]) != len(stock):
                maps[lba, len(stock)] = trailer, len(fields[name])
    if maps or fix_names:
        fields[runtime.FIELD_OVERLAY] = runtime.patch_overlay(
            disc.file("FIELD", runtime.FIELD_OVERLAY)[1], maps, window, variable_widths=13 in font[2],
            fix_names=fix_names,
        )
    return fields
