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
            indent = codes[start] == HALF_SPACE
            body = start + indent
            if not indent and not add_missing:
                continue
            if (body < len(tokens) and tokens[body][1]
                    and codes[body] not in (FULL_SPACE, HALF_SPACE, QUOTE, CLOSE, b"\xDF")):
                yield start, indent
        elif char in closing:
            if stack or line_initial:
                stack.append(closing[char])
            line_initial = False
        elif stack and char == stack[-1]:
            stack.pop()
            line_initial = False
        elif printed or 0xEA <= code[0] <= 0xF9:
            line_initial = False


def align_strings(layout, name, added=None, original=None):
    revised = bytearray(layout.raw)
    edits = {}
    inserted = False
    corrections = 0
    for index, (span, tokens) in enumerate(zip(layout.spans, layout.strings, strict=True)):
        refs = layout.references.get(index, ())
        if not tokens or not refs or any(ref["opcode"] != "mes" for ref in refs):
            continue
        positions = dict(continuation_spaces(tokens, add_missing=True, glyphs=added))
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
    return revised, corrections


def align_field(name, stored, stock, glyphs, edited):
    try:
        layout = review.read_field(stored)
    except (ValueError, IndexError, error):
        if edited:
            raise
        # The disc also labels non-field data and dummy files .DAT.
        return None
    added = field_runtime.read_field_glyphs(layout.raw, glyphs)
    original = (lambda: review.read_field(stock)) if edited else None
    revised, corrections = align_strings(layout, name, added, original)
    if not corrections:
        return None
    length, = unpack_from("<I", stored)
    packed = lzss.patch_literals_and_references(stored[4:4 + length], revised)
    if packed is None:
        packed = lzss.compress(revised)
        if len(packed) + 4 > len(stored):
            packed = lzss.compress_compact(revised)
        if len(packed) + 4 > data_allocation(len(stored)):
            raise FieldCapacityError(f"{name}: aligned dialogue exceeds its CD sectors")
    result = (pack("<I", len(packed)) + packed).ljust(len(stored), b"\0")
    checked = review.read_field(result)
    if (checked.raw != revised or len(checked.raw) != len(layout.raw)
            or checked.references != layout.references):
        raise ValueError(f"{name}: the aligned dialogue changed the layout or script")
    return result


def align_fields(disc, fields, font=None, *, cache=None, number=None):
    from build.cache import key, remember

    glyphs = None
    content_font = key(font) if cache else None
    font_key = key(cache.disc_version(number), content_font) if cache else None
    for name, (lba, size) in disc.directory(*disc.root["FIELD"]).items():
        if not name.endswith(".DAT"):
            continue
        stored = fields.get(name)
        version = key(font_key, stored) if cache else None

        def align():
            nonlocal glyphs
            if glyphs is None:
                glyphs = field_runtime.glyph_characters(font) if font else {}
            stock = disc.read(lba, size)
            def apply():
                return align_field(name, stock if stored is None else stored, stock, glyphs, stored is not None)

            if cache is None:
                return apply()
            content = key(content_font, name, stock, stored)
            return cache.reuse_in_run("FIELD 문단 정렬", (number, name), content, apply)

        result = remember(cache, "FIELD 문단 정렬", (number, name), version, align)
        if result is not None:
            fields[name] = result
