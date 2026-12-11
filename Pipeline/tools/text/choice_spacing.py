"""Adjust leading spaces on the rows selected by an ASK opcode."""
from text import review


def preserve_choice_indents(original, revised, choice_rows):
    """Keep the native space widths at the start of cursor-selectable rows."""
    space = {b"\x3f", b"\xe4"}

    def row_starts(tokens):
        yield (0, 0), 0
        page = row = 0
        for index, (raw, _) in enumerate(tokens):
            if raw == b"\xe8":
                page += 1
                row = 0
            elif raw == b"\xe7":
                row += 1
            else:
                continue
            yield (page, row), index + 1

    before = dict(row_starts(original))
    after = review.read_string(revised + b"\xff", 0, len(revised) + 1)
    output = [raw for raw, _ in after]
    for position, start in row_starts(after):
        if position[1] not in choice_rows or position not in before:
            continue
        for offset, (old, new) in enumerate(zip(original[before[position]:], after[start:])):
            if old[0] not in space or new[0] not in space:
                break
            output[start + offset] = old[0]
    return b"".join(output)
