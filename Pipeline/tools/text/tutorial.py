"""Native tutorial text in FIELD extra blocks, using the existing map glyph loader.

Format reference: https://github.com/cebix/ff7tools/blob/master/ff7/tutorial.py
The JP executable's 8001C4C4 / 8001C598 commands hand each 0x10 string to
SysMenuRequestAddWindow and wait for that window to close before the next op.
"""
from collections import defaultdict
from hashlib import sha256
from struct import pack, pack_into, unpack_from
import re

from text import kernel, review
from text.ff7tools import ff7text
from unicodedata import normalize

TEXT, END, WINDOW = 0x10, 0x11, 0x12
MAX_WIDTH = 352  # Menu is 384px wide: 16px border and an 8px margin on both sides.


def commands(data):
    result, at = [], 0
    while at < len(data):
        start, op = at, data[at]
        at += 1
        if op == TEXT:
            end = data.index(255, at)
            arg, at = bytes(data[at:end]), end + 1
        elif op in (0, WINDOW):
            count = 2 if op == 0 else 4
            arg, at = bytes(data[at:at + count]), at + count
            if len(arg) != count:
                raise ValueError("truncated tutorial operand")
        elif op == END or 2 <= op <= 13:
            arg = b""
        else:
            raise ValueError(f"unknown tutorial opcode {op:02X} at {start:04X}")
        result.append((op, arg))
        if op == END:
            # Retail MDS7_W2 has one opaque 0x60 alignment byte after END.
            if len(data) - at > 3:
                raise ValueError("unexpected data after tutorial end")
            return result
    raise ValueError("missing tutorial end")


def extra_blocks(raw):
    pointers = unpack_from("<7I", raw)
    _, actors, _, _, count = unpack_from("<HBBHH", raw, 28)
    table = 28 + 32 + actors * 8
    offsets = [28 + value for value in unpack_from(f"<{count}I", raw, table)]
    end = 28 + pointers[1] - pointers[0]
    if offsets != sorted(offsets) or not offsets or offsets[-1] > end:
        raise ValueError("invalid FIELD extra offsets")
    return table, offsets, end, [bytes(raw[a:b]) for a, b in zip(offsets, offsets[1:] + [end])]


def load_entry(entry):
    name, block, index, discs, text = (entry.get(k) for k in ("field", "tutorial_block", "tutorial_index", "discs", "text"))
    if (not isinstance(name, str) or not re.fullmatch(r"[A-Z0-9_]+\.DAT", name)
            or type(block) is not int or block < 0 or type(index) is not int or index < 0
            or not isinstance(discs, list) or not discs or any(type(d) is not int or d not in (1, 2, 3) for d in discs)
            or not isinstance(text, str) or not text.strip() or "\n" in text or "\r" in text
            or any(not isinstance(entry.get(k), str) for k in ("japanese_hex", "source_block_sha256", "patched_block_sha256"))):
        raise ValueError("invalid tutorial editor row")
    bytes.fromhex(entry["japanese_hex"])
    if any(not re.fullmatch("[0-9a-f]{64}", entry[k]) for k in ("source_block_sha256", "patched_block_sha256")):
        raise ValueError("invalid tutorial block hash")
    return name, ("tutorial", block, index), entry


def split_text(text, widths):
    result = []
    while text:
        width, stop = 0, 0
        for char in text:
            if width + widths[char] > MAX_WIDTH:
                break
            width += widths[char]
            stop += 1
        if not stop:
            raise ValueError("a tutorial glyph exceeds the explanation window")
        if stop < len(text):
            space = text.rfind(" ", 0, stop)
            if space > 0:
                stop = space + 1
        result.append(text[:stop])
        text = text[stop:]
    return result


def replace_extras(japanese, current, raw, entries, codes, widths):
    original = review.read_field(japanese)
    _, _, _, jp_blocks = extra_blocks(original.raw)
    _, _, _, ko_blocks = extra_blocks(current.raw)
    table, offsets, end, blocks = extra_blocks(raw)
    grouped = defaultdict(dict)
    for key, entry in entries.items():
        grouped[key[1]][key[2]] = entry
    replacements = {}
    for block, rows in grouped.items():
        jp, ko = jp_blocks[block], ko_blocks[block]
        if any(row["source_block_sha256"] != sha256(jp).hexdigest()
               or row["patched_block_sha256"] != sha256(ko).hexdigest() for row in rows.values()):
            raise ValueError(f"tutorial {block}: original extra block changed")
        if blocks[block] != ko:
            raise ValueError(f"tutorial {block}: another edit changed this extra block")
        ops = commands(jp)
        source_texts = [arg for op, arg in ops if op == TEXT]
        if set(rows) != set(range(len(source_texts))):
            raise ValueError(f"tutorial {block}: a complete original explanation is required")
        converted, index, expected = [], 0, []
        for op, arg in ops:
            if op != TEXT:
                converted.append((op, arg))
                continue
            entry = rows[index]
            if bytes.fromhex(entry["japanese_hex"]) != arg:
                raise ValueError(f"tutorial {block}/{index}: Japanese text changed")
            text = entry["text"]
            source_words = review.LATIN.findall(normalize("NFKC", ff7text.decodeKernel(arg, japanese=True)))
            remaining = iter(review.LATIN.findall(text))
            if any(not any(word == candidate for candidate in remaining) for word in source_words):
                raise ValueError(f"tutorial {block}/{index}: original English changed")
            chunks = split_text(text, widths)
            assert "".join(chunks) == text
            for chunk in chunks:
                value = b"".join(codes[c] for c in chunk)
                if len(list(kernel.tokens(value))) > 64:
                    raise ValueError("tutorial text exceeds the native 64-glyph renderer")
                converted.append((TEXT, value))
                expected.append(value)
            index += 1
        # Each WINDOW command stays attached to the same simulated button sequence.
        # Move its box left only if the translated one-line explanation needs it.
        start = None
        for i, (op, arg) in enumerate(converted + [(WINDOW, bytes(4))]):
            if op != WINDOW:
                continue
            if start is not None:
                texts = [value for kind, value in converted[start + 1:i] if kind == TEXT]
                advances = {code: widths[char] for char, code in codes.items() if char in widths}
                width = max((sum(advances[token] for token, glyph in kernel.tokens(value)) for value in texts), default=0)
                x, y = unpack_from("<HH", converted[start][1])
                if not 0 <= y <= 200:
                    raise ValueError("tutorial explanation leaves the menu vertically")
                converted[start] = (WINDOW, pack("<HH", min(x, 376 - width - 16), y))
            start = i
        if ([v for v in converted if v[0] not in (TEXT, WINDOW)]
                != [v for v in ops if v[0] not in (TEXT, WINDOW)]):
            raise ValueError("a tutorial simulated input changed")
        tail_at = sum(1 + len(arg) + (op == TEXT) for op, arg in ops)
        result = b"".join(bytes((op,)) + arg + (b"\xff" if op == TEXT else b"") for op, arg in converted)
        result += jp[tail_at:]
        if [arg for op, arg in commands(result) if op == TEXT] != expected:
            raise ValueError("tutorial texts did not round-trip")
        replacements[block] = result
    rebuilt = bytearray(raw[:offsets[0]])
    for i, block in enumerate(blocks):
        pack_into("<I", rebuilt, table + i * 4, len(rebuilt) - 28)
        rebuilt.extend(replacements.get(i, block))
    rebuilt.extend(bytes((end - len(rebuilt)) % 4))
    growth = len(rebuilt) - end
    rebuilt.extend(raw[end:])
    for i in range(1, 7):
        before = unpack_from("<I", raw, i * 4)[0]
        pack_into("<I", rebuilt, i * 4, before + growth)
    return rebuilt
