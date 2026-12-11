from struct import error, pack, pack_into, unpack_from

from common import lzss
from common.disc import data_allocation
from common.field import FieldCapacityError
from font import field_runtime
from text import review


LINE = b"\xE7"
PAGE = b"\xE8"
QUOTE = b"\xDD"
CLOSE = b"\xDE"
FULL_SPACE = b"\x3F"
HALF_SPACE = b"\xE4"
FIXED_WIDTH = b"\xFE\xE9"


def display_control(code):
    """Field controls that draw visible text or an icon, rather than formatting it."""
    return (len(code) == 1 and 0xEA <= code[0] <= 0xF9
            or code in (b"\xfe\xde", b"\xfe\xdf", b"\xfe\xe1")
            or code.startswith(b"\xfe\xe2") and code[4:6] != b"\0\0")


def presentation_prefix(code):
    """Color, effects and waits don't move the horizontal print position."""
    return code[0] == 0xFE and len(code) >= 2 and 0xD2 <= code[1] <= 0xDD


def continuation_spaces(tokens, add_missing=False, glyphs=None):
    """Yield positions of plain continuation lines inside a line-initial quote."""
    codes = [raw for raw, _ in tokens]
    if FIXED_WIDTH in codes:
        return
    readings = {QUOTE: "「", CLOSE: "」", b"\xFD\xC8": "『", b"\xFD\xC9": "』"}
    readings.update(glyphs or {})
    closing = {"「": "」", "『": "』"}
    stack = []
    line_initial = True
    for index, (code, printed) in enumerate(tokens):
        char = readings.get(code)
        if code == PAGE:
            stack.clear()
            line_initial = True
        elif code == LINE:
            line_initial = True
            if not stack:
                continue
            start = index + 1
            if start >= len(tokens):
                continue
            body = start
            while body < len(codes) and presentation_prefix(codes[body]):
                body += 1
            prefixed = body != start
            start = body
            indent = body < len(codes) and codes[body] == HALF_SPACE
            body += indent
            if indent:
                while body < len(codes) and presentation_prefix(codes[body]):
                    body += 1
            elif not add_missing or prefixed:
                # An unindented formatted line can be a counter/status row.
                # Only normalize its indentation when the source supplies it.
                continue
            # A name, number, string variable or button still begins visible text
            # after the game expands it, even though its token is not a glyph.
            if (body < len(tokens) and (tokens[body][1] or display_control(codes[body]))
                    and codes[body] not in (FULL_SPACE, HALF_SPACE, QUOTE, CLOSE, b"\xDF")):
                yield start, indent
        elif char in closing:
            if stack or line_initial:
                stack.append(closing[char])
            line_initial = False
        elif stack and char == stack[-1]:
            stack.pop()
            line_initial = False
        elif printed or display_control(code):
            line_initial = False


def choice_prompt_positions(layout, index, tokens, references, positions, advances, geometry, added):
    """Return only in-bounds ASK prompt replacements, never selectable rows."""
    from text.field_layout import encoded_extent
    from text.ff7tools.field import Op

    rows = set()
    dimensions = []
    for ref in references:
        if ref["opcode"] not in ("ask", "mes"):
            return {}
        at = 28 + int(ref["script_offset"], 16)
        if (size := geometry.get(at)) is None:
            return {}
        dimensions.append(size)
        if ref["opcode"] == "ask":
            if layout.raw[at] != Op.ASK or layout.raw[at + 3] != index:
                return {}
            first, last = layout.raw[at + 4:at + 6]
            if first > last:
                return {}
            rows.update(range(first, last + 1))

    # ASK indices are relative to the visible page. Protect the union of all
    # referenced option rows on every page, even where the prompt paginates.
    safe = {}
    row = 0
    for at, (code, _) in enumerate(tokens):
        if code == PAGE:
            row = 0
        elif code == LINE:
            row += 1
        elif row not in rows and positions.get(at):
            safe[at] = True
    if not safe:
        return {}
    revised = [(FULL_SPACE, True) if at in safe else token for at, token in enumerate(tokens)]
    # Local glyph slots can have per-map runtime advances. The global WINDOW
    # table alone cannot prove those prompts fit, so leave them alone.
    if added and any(raw in added for raw, _ in revised):
        return {}
    extent = encoded_extent(revised, advances, added, False)
    return safe if extent is not None and all(extent[0] <= w and extent[1] <= h for w, h in dimensions) else {}


def grow_for_alignment(layout, edits, advances, added, protected):
    """Widen proven plain-MES windows only if the new indent would trigger wrap."""
    from text.field_layout import BODY_MARGIN, MAX_WINDOW, WRAP_MARGIN, encoded_extent, ordinary_geometry, window_usage

    if layout.warning:
        return {}
    increases = {}
    slack = BODY_MARGIN - WRAP_MARGIN
    for index, data in edits.items():
        refs = layout.references[index]
        if index in protected or any(r["opcode"] != "mes" for r in refs):
            continue
        prior = layout.strings[index]
        tokens = review.read_string(data + b"\xFF", 0, len(data) + 1)
        before = encoded_extent(prior, advances, added, False)
        after = encoded_extent(tokens, advances, added, False)
        if before is not None and after is not None and before[0] < after[0]:
            increases[index] = (before[0] - slack, after[0] - slack)

    if not increases:
        return {}
    sizes = {}
    window_usage(layout, horizontal=sizes)
    result = {}
    for address, calls in sizes.items():
        ids = {index for _, index in calls}
        if ids & protected or not ids & increases.keys():
            continue
        if (geometry := ordinary_geometry(layout, address)) is None:
            continue
        width, _ = geometry
        fitting = [after for idx in ids & increases.keys() for before, after in [increases[idx]]
                   if before <= width < after <= MAX_WINDOW[0]]
        if fitting:
            result[address + 6] = max(fitting)
    return result


def align_strings(layout, name, added=None, original=None, *, advances=None, protected=()):
    revised = bytearray(layout.raw)
    edits = {}
    inserted = False
    corrections = 0
    choice_geometry = None
    for index, (span, tokens) in enumerate(zip(layout.spans, layout.strings, strict=True)):
        refs = layout.references.get(index, ())
        if not tokens or not refs or any(ref["opcode"] not in ("mes", "ask") for ref in refs):
            continue
        ask = any(ref["opcode"] == "ask" for ref in refs)
        if ask and (advances is None or layout.warning):
            continue
        positions = dict(continuation_spaces(tokens, add_missing=not ask, glyphs=added))
        if ask and positions:
            if choice_geometry is None:
                from text.field_layout import ordinary_geometry, window_usage

                groups, reasons = window_usage(layout, include_choices=True)
                choice_geometry = {at: size for address, uses in groups.items()
                                   if (size := ordinary_geometry(layout, address)) is not None
                                   for at, _ in uses if at not in reasons}
            positions = choice_prompt_positions(layout, index, tokens, refs, positions,
                                                advances, choice_geometry, added)
        if not positions:
            continue
        replacement = bytearray()
        for position, (code, _) in enumerate(tokens):
            if position in positions:
                replacement.extend(FULL_SPACE)
                corrections += 1
                if positions[position]:
                    continue
                inserted = True
            replacement.extend(code)
        edits[index] = bytes(replacement)
        if len(replacement) == span.stop - span.start:
            revised[span] = replacement
    if inserted:
        start = layout.table + 2 + len(layout.spans) * 2
        occupied = {at for span in layout.spans if span is not None
                    for at in range(span.start, span.stop + 1)}
        free = bytearray(at not in occupied and layout.raw[at] in (0, 255)
                         for at in range(len(layout.raw)))
        free[:start] = bytes(start)
        free[layout.end:] = bytes(len(free) - layout.end)
        # Relocated translations can leave original strings behind. Reclaim
        # only exact, now-unreferenced copies of the source disc's strings.
        original = original() if callable(original) else original
        if original is not None and original.table == layout.table:
            for span in original.spans:
                if (span is not None and start <= span.start <= span.stop < layout.end
                        and not any(at in occupied for at in range(span.start, span.stop + 1))
                        and layout.raw[span.start:span.stop + 1] == original.raw[span.start:span.stop + 1]):
                    free[span.start:span.stop + 1] = bytes([1]) * (span.stop + 1 - span.start)
        for index, replacement in edits.items():
            span = layout.spans[index]
            if len(replacement) <= span.stop - span.start:
                revised[span] = replacement.ljust(span.stop - span.start, b"\xFF")
                continue
            size = len(replacement) + 1
            end = span.start + size
            shared = any(i != index and other is not None and other.start < end and span.start <= other.stop
                         for i, other in enumerate(layout.spans))
            if end <= layout.end and not shared and all(free[span.stop + 1:end]):
                target = span.start
            else:
                target = free.find(bytes([1]) * size, start, layout.end)
                if target < 0 or index == 0 or target - layout.table > 0xFFFF:
                    raise ValueError(f"{name}: no verified string-pool space for continuation indentation")
                pack_into("<H", revised, layout.table + 2 + index * 2, target - layout.table)
            revised[target:target + size] = replacement + b"\xFF"
            free[target:target + size] = bytes(size)
    if advances is not None and edits:
        for at, width in grow_for_alignment(layout, edits, advances, added, set(protected)).items():
            pack_into("<H", revised, at, width)
    return revised, corrections


def map_advances(raw, added, advances):
    """Apply the native bearings/advances uploaded by KFG3/KFG4 for this map."""
    if advances is None or not added:
        return advances
    stride = 4 + field_runtime.GLYPH_BYTES
    start = len(raw) - 8 - len(added) * stride
    magic = raw[start:start + 4]
    if magic not in (field_runtime.MAGIC, field_runtime.WIDTH_MAGIC):
        raise ValueError("field glyph metrics are missing their validated trailer")
    revised = dict(advances)
    for at in range(start + 8, len(raw), stride):
        code = bytes((0xFE, field_runtime.SLOTS[raw[at]]))
        width = raw[at + 1] if magic == field_runtime.WIDTH_MAGIC else 12
        revised[code] = (width & 31) + (width >> 5)
    return revised


def align_field(name, stored, stock, glyphs, edited, *, allow_relocation=False, advances=None, protected=()):
    try:
        layout = review.read_field(stored)
    except (ValueError, IndexError, error):
        if edited:
            raise
        # The disc also labels non-field data and dummy files .DAT.
        return None
    added = field_runtime.read_field_glyphs(layout.raw, glyphs)
    advances = map_advances(layout.raw, added, advances)
    original = (lambda: review.read_field(stock)) if edited else None
    revised, corrections = align_strings(layout, name, added, original, advances=advances, protected=protected)
    if not corrections:
        return None
    length, = unpack_from("<I", stored)
    packed = lzss.patch_literals_and_references(stored[4:4 + length], revised)
    if packed is None:
        packed = lzss.compress(revised)
        if len(packed) + 4 > len(stored):
            packed = lzss.compress_compact(revised)
    result = (pack("<I", len(packed)) + packed).ljust(len(stored), b"\0")
    if (not allow_relocation and len(result) > data_allocation(len(stored))
            and len(stored) <= data_allocation(len(stock))):
        raise FieldCapacityError(f"{name}: aligned dialogue exceeds its CD sectors")
    checked = review.read_field(result)
    if (checked.raw != revised or len(checked.raw) != len(layout.raw)
            or checked.references != layout.references):
        raise ValueError(f"{name}: the aligned dialogue changed the layout or script")
    return result


def align_fields(disc, fields, font=None, *, cache=None, number=None, display_window=None,
                 field_plan=None):
    from build.cache import key, remember
    from build.parallel import cpu_bound
    from font.stage import advances as window_advances

    glyphs = None
    advances = window_advances(display_window) if display_window is not None else None
    content_font = key(font, advances) if cache else None
    font_key = key(cache.disc_version(number), content_font) if cache else None
    for name, (lba, size) in disc.directory(*disc.root["FIELD"]).items():
        if not name.endswith(".DAT"):
            continue
        stored = fields.get(name)
        rows = (field_plan or {}).get(name, {})
        protected = tuple(sorted(index for index, edit in rows.items()
                                 if isinstance(edit, (tuple, list)) and len(edit) >= 14 and (isinstance(edit[4], (list, tuple)) or edit[13] is not None)))
        version = key(font_key, stored, protected) if cache else None

        def align():
            nonlocal glyphs
            if glyphs is None:
                glyphs = field_runtime.glyph_characters(font) if font else {}
            stock = disc.read(lba, size)
            def apply():
                # The disc assembler relocates oversized FIELD DATs and updates
                # the loader table; do not reject growth before that stage.
                return cpu_bound(align_field, name, stock if stored is None else stored, stock,
                                 glyphs, stored is not None, allow_relocation=True, advances=advances,
                                 protected=protected)

            if cache is None:
                return apply()
            content = key(content_font, name, stock, stored, protected)
            return cache.reuse_in_run("FIELD 문단 정렬", (number, name), content, apply)

        result = remember(cache, "FIELD 문단 정렬", (number, name), version, align)
        if result is not None:
            fields[name] = result
