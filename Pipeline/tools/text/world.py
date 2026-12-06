import json
import re
from collections import defaultdict
from gzip import compress
from hashlib import sha256
from struct import pack, pack_into, unpack_from
from unicodedata import normalize

from text.workspace import UNMAPPED, read_manifest
from zlib import decompressobj

from common import lzss
from common.disc import Disc, image_path, open_base
from font.stage import native_fonts
from text import field_edits, kernel, review, scene


ASSET = ("WORLD", "WORLD.BIN")
BASE = 0x1E5C0
TABLE_SIZE = 0x1000
COUNT = 62
REGION_COUNT = 20
PUSH = 0x110
WINDOW = 0x324
MESSAGE = 0x325
CHOICE = 0x326
DEFAULT_WINDOW = (None, None, None, 8, 149, 304, 73)
NEWLINE = b"\xE7"
PAGE = b"\xE8"
MARKUP = re.compile(r"(\{[^{}]+\}|\n|[〇△□✕])")


def module(data):
    if data[8:11] != b"\x1F\x8B\x08":
        raise ValueError("WORLD.BIN is missing the gzip member")
    reader = decompressobj(wbits=31)
    raw = reader.decompress(data[8:])
    if not reader.eof or len(raw) != unpack_from("<I", data)[0] or reader.unused_data.strip(b"\0"):
        raise ValueError("WORLD.BIN compression or padding differs")
    return raw


def encounter_formations(data):
    """Formation IDs from enabled tables in the Japanese International overlay."""
    start, count, stride = 0x1D9B8, 64, 32
    data = module(data)[start:start + count * stride]
    if len(data) != count * stride:
        raise ValueError("unexpected world encounter table size")
    formations = set()
    for at in range(0, len(data), stride):
        row = data[at:at + stride]
        if row[0] not in (0, 1) or row[30:] != bytes(2):
            raise ValueError("unexpected world encounter table layout")
        if row[0]:
            formations.update(value & 0x3FF for value in unpack_from("<14H", row, 2) if value >> 10)
    return formations


def strings(data):
    if len(data) < BASE + TABLE_SIZE or unpack_from("<H", data, BASE)[0] != COUNT:
        raise ValueError("unexpected Japanese International world text table")
    rows = []
    for relative in unpack_from(f"<{COUNT}H", data, BASE + 2):
        if not 2 + 2 * COUNT <= relative < TABLE_SIZE:
            raise ValueError("a world text pointer leaves the table")
        rows.append(review.read_string(data, BASE + relative, BASE + TABLE_SIZE))
    return rows


def fonts(window, jp_window, font):
    codes, reading = scene.battle_codes(window, jp_window, font)
    from text.legacy_codebook import large_text_codes
    verified = large_text_codes(window, jp_window, font)
    codes.update(verified)
    reading.update({raw: char for char, raw in verified.items()})
    if sha256(window).hexdigest() == field_edits.KOREAN_WINDOW_SHA256:
        # Original D-ROP dialogue uses these custom Hangul and punctuation tiles.
        extra = {"힘": b"\xFC\xBB", "【": b"\xFD\xCB", "】": b"\xFD\xCC", ")": b"\xFC\x05"}
        if reading.get(b"\xE3") == "함":
            extra["함"] = b"\xE3"
        codes.update(extra)
        reading.update({raw: char for char, raw in extra.items()})
    for raw in review.identical_glyphs(jp_window, window):
        try:
            reading.setdefault(raw, review.render([(raw, True)]))
        except (ValueError, IndexError):
            continue
    metrics, atlases = native_fonts(window)
    widths = {}
    base = 0
    for name, count, _ in atlases:
        prefix = b"" if name == "base" else bytes.fromhex(name)
        for index in range(count):
            value = metrics[base + index]
            widths[prefix + bytes([index])] = (value & 31) + (value >> 5)
        base += count
    return codes, reading, widths


def display(tokens, reading=None):
    if reading is None:
        return review.render(tokens)
    return "".join((reading.get(raw) or f"<{raw.hex().upper()}>") if glyph
                   else (review.render([(raw, False)]) or f"<{raw.hex().upper()}>") for raw, glyph in tokens)


def editable_text(japanese, korean):
    literal = review.CONTROL.sub("", japanese).strip()
    # Punctuation-only messages can restore glyphs, while the assembler
    # preserves their normalized contents and all original controls.
    return (bool(korean) and not UNMAPPED.search(korean) and bool(literal)
            and (review.JAPANESE.search(literal) is not None or not any(c.isalnum() for c in literal)))


def view_size(tokens, widths):
    wide = used = 0
    high = rows = 1
    for raw, glyph in tokens:
        if glyph:
            used += widths[raw]
        elif raw in (NEWLINE, PAGE):
            wide = max(wide, used)
            used = 0
            if raw == PAGE:
                rows = 1
            else:
                rows += 1
                high = max(high, rows)
        elif 0xEA <= raw[0] <= 0xF4:
            used += 6 * 13  # A name entered by the player can occupy all six slots.
        elif 0xF6 <= raw[0] <= 0xF9:
            used += 16
    return max(wide, used) + 16, high * 16 + 9


def script_region(data, name):
    if name.endswith(".EV"):
        return data, 0, len(data)
    size = unpack_from("<I", data)[0]
    if size > len(data) - 4 or data[4 + size:].strip(b"\0"):
        raise ValueError(f"{name}: invalid TXZ compression header")
    raw = bytes(lzss.decompress(data[4:4 + size]))
    start, end = unpack_from("<II", raw, 0x14)
    if not 0 <= start < end <= len(raw) - 4 or start % 2 or end % 2:
        raise ValueError(f"{name}: invalid TXZ script offsets")
    return raw, start + 4, end + 4


def script_calls(data, start, end):
    at = start + 0x400  # The first 256 entries are event and entry-point pairs.
    steps = []
    result = defaultdict(list)
    window = None
    has_window_opcode = False
    while at < end:
        op = unpack_from("<H", data, at)[0]
        if not op:
            break
        size = 4 if 0x100 < op < 0x200 or op in (0x200, 0x201) else 2
        if at + size > end:
            raise ValueError("truncated world script instruction")
        if op == WINDOW:
            has_window_opcode = True
            moves = steps[-4:]
            window = None
            if len(moves) == 4 and all(prev == PUSH for _, prev, _ in moves):
                x, y, width, height = (value for _, _, value in moves)
                window = (at, moves[2][0] + 2, moves[3][0] + 2, x, y, width, height)
        elif op in (MESSAGE, CHOICE):
            args = steps[-1:] if op == MESSAGE else steps[-4:-1]
            if len(args) == (1 if op == MESSAGE else 3) and all(prev == PUSH for _, prev, _ in args):
                index = args[0][2]
                if index >= COUNT:
                    raise ValueError("world script refers to an invalid text ID")
                result[index].append((at - start, op, window))
                window = None
        value = unpack_from("<H", data, at + 2)[0] if size == 4 else None
        steps.append((at, op, value))
        at += size
    if not has_window_opcode:
        for index, calls in result.items():
            result[index] = [(offset, op, DEFAULT_WINDOW) for offset, op, _ in calls]
    return result


def script_names(disc):
    return [name for name in disc.directory(*disc.root["WORLD"]) if name.endswith((".EV", ".TXZ"))]


def script_payloads(disc):
    return {name: disc.file("WORLD", name)[1] for name in script_names(disc)}


def reviewed_scripts(disc):
    return parse_scripts(script_payloads(disc))


def parse_scripts(payloads):
    prepared = {}
    for name, payload in payloads.items():
        raw, start, end = script_region(payload, name)
        calls = script_calls(raw, start, end)
        prepared[name] = (payload, raw, start, end, calls)
    return prepared


def encode(text, source, codes, label, choice=False):
    control = [(rendered, raw) for raw, glyph in source if not glyph and raw != NEWLINE
               for rendered in (review.render([(raw, False)]),)]
    parts = MARKUP.split(text)
    markup = [value for value in parts[1::2] if value != "\n"]
    # A page break is written as {NEW}; keep the original control sequence and choice rows.
    if markup != [rendered for rendered, _ in control] or (choice and text.count("\n") != sum(raw == NEWLINE for raw, _ in source)):
        raise ValueError(f"{label}: the character names, colors, page breaks or choice rows differ from the Japanese original")
    mapped = iter(raw for _, raw in control)
    result = []
    for i, value in enumerate(parts):
        if i % 2:
            result.append(NEWLINE if value == "\n" else next(mapped))
        else:
            try:
                result.extend(codes[char] for char in value)
            except KeyError as exc:
                raise ValueError(f"{label}: no native world glyph for U+{ord(exc.args[0]):04X}") from exc
    return b"".join(result)


def load_manifest(path):
    items = read_manifest(path)
    if not isinstance(items, list):
        raise ValueError("the world text manifest must be a list")
    result = defaultdict(dict)
    for item in items:
        if not isinstance(item, dict):
            raise ValueError("each world edit must be an object")
        index, discs, text = (item.get(key) for key in ("index", "discs", "text"))
        if (type(index) is not int or not 0 <= index < COUNT or not isinstance(discs, list) or not discs
                or any(type(disc) is not int or disc not in (1, 2, 3) for disc in discs) or not isinstance(text, str)):
            raise ValueError("invalid world text edit")
        if not text:
            continue
        if not text.strip() or not all(isinstance(item.get(key), str) for key in ("japanese_hex", "patched_hex")):
            raise ValueError(f"world text #{index}: provide visible text and both source strings")
        old = tuple(bytes.fromhex(item[key]) for key in ("japanese_hex", "patched_hex"))
        for disc in discs:
            if index in result[disc]:
                raise ValueError(f"Disc {disc} world text #{index}: repeated edit")
            result[disc][index] = (*old, normalize("NFC", text))
    if not result:
        raise ValueError("the world manifest has no completed edits")
    return result


def resize_scripts(scripts, sizes):
    resized = []
    seen = set()
    for name, (stock, raw, start, end, calls) in scripts.items():
        changes = {}
        for index, (width, height) in sizes.items():
            for offset, _, location in calls.get(index, ()):
                seen.add(index)
                if location is None:
                    raise ValueError(f"{name} text #{index} at {offset:#x}: missing a literal window definition")
                _, w_at, h_at, _, _, w_before, h_before = location
                if w_at is None and (width > w_before or height > h_before):
                    raise ValueError(f"{name} text #{index}: the text exceeds the default world window")
                if width > w_before:
                    changes[w_at] = max(width, changes.get(w_at, 0))
                if height > h_before:
                    changes[h_at] = max(height, changes.get(h_at, 0))
        if not changes:
            continue
        edited = bytearray(raw)
        for at, value in changes.items():
            pack_into("<H", edited, at, value)
        updated = script_calls(edited, start, end)
        if {i: [(offset, op) for offset, op, _ in uses] for i, uses in updated.items()} != {
            i: [(offset, op) for offset, op, _ in uses] for i, uses in calls.items()
        }:
            raise ValueError(f"{name}: a world script reference changed during resizing")
        if name.endswith(".EV"):
            payload = edited
        else:
            size = unpack_from("<I", stock)[0]
            compressed = lzss.patch_literals_and_references(stock[4:4 + size], edited)
            if compressed is None:
                compressed = lzss.compress(edited)
            if len(compressed) + 4 > len(stock):
                compressed = lzss.compress_compact(edited)
            payload = pack("<I", len(compressed)) + compressed
        if len(payload) > len(stock):
            raise ValueError(f"{name}: resized world windows do not fit the CD file")
        payload = bytes(payload).ljust(len(stock), b"\0")
        if script_region(payload, name)[0] != edited:
            raise ValueError(f"{name}: resized world script did not round-trip")
        resized.append(("WORLD", name, payload))
    if sizes.keys() - seen:
        raise ValueError(f"missing world script calls for text IDs {sorted(sizes.keys() - seen)}")
    return resized


def edit_assets(project, number, disc, font, plan, align_quotes=False, *, cache=None):
    stock = disc.file(*ASSET)[1]
    window = disc.file("INIT", "WINDOW.BIN")[1]
    with image_path(project / "OriginalROM-JP", number).open("rb") as stream:
        original = Disc(stream)
        source = original.file(*ASSET)[1]
        jp_window = original.file("INIT", "WINDOW.BIN")[1]
    payloads = script_payloads(disc)

    def edit():
        return edit_world(number, stock, source, window, jp_window, payloads, font, plan, align_quotes)

    if cache is None:
        return edit()
    from build.cache import key

    content = key(stock, source, window, jp_window, payloads, font, plan, align_quotes)
    return cache.reuse_in_run("WORLD", number, content, edit)


def edit_world(number, stock, source, window, jp_window, payloads, font, plan, align_quotes):
    raw = module(stock)
    old = strings(raw)
    japanese = strings(module(source))
    codes, _, widths = fonts(window, jp_window, font)
    scripts = parse_scripts(payloads)
    expected = [b"".join(value for value, _ in row) for row in old]
    sizes = {}
    for index, (jp_bytes, ko_bytes, value) in plan.items():
        label = f"Disc {number} world text #{index}"
        source = japanese[index]
        literal = review.CONTROL.sub("", display(source) or "")
        if jp_bytes != b"".join(raw for raw, _ in source) or ko_bytes != expected[index]:
            raise ValueError(f"{label}: the Japanese or Korean source string differs")
        if not review.JAPANESE.search(literal):
            if normalize("NFKC", review.CONTROL.sub("", value)) != normalize("NFKC", literal):
                raise ValueError(f"{label}: non-Japanese text permits glyph restoration only")
        uses = [call for *_, calls in scripts.values() for call in calls.get(index, ())]
        value = encode(value, source, codes, label, choice=any(op == CHOICE for _, op, _ in uses))
        expected[index] = value
        size = view_size(review.read_string(value + b"\xFF", 0, len(value) + 1), widths)
        if size[0] > 304 or size[1] > 216:
            raise ValueError(f"{label}: text extent {size} exceeds the world map screen")
        if index >= REGION_COUNT and uses:
            sizes[index] = size
    if align_quotes:
        from text import line_layout

        widths[b"\xDD"] = widths[b"\x3F"]
        for index in range(REGION_COUNT, COUNT):
            uses = [call for *_, calls in scripts.values() for call in calls.get(index, ())]
            if any(op == CHOICE for _, op, _ in uses):
                continue
            value = expected[index] + b"\xFF"
            tokens = review.read_string(value, 0, len(value))
            aligned = [item[0] for item in tokens]
            for start, indent in reversed(list(line_layout.continuation_spaces(tokens, add_missing=True))):
                aligned[start:start + indent] = [line_layout.FULL_SPACE]
            result = b"".join(aligned)
            if result != expected[index]:
                size = view_size(review.read_string(result + b"\xFF", 0, len(result) + 1), widths)
                if size[0] > 304 or size[1] > 216:
                    raise ValueError(f"Disc {number} world text #{index}: aligned text exceeds the screen")
                expected[index] = result
                if uses:
                    sizes[index] = size
    table = bytearray(2 + 2 * COUNT)
    pack_into("<H", table, 0, COUNT)
    for index, value in enumerate(expected):
        pack_into("<H", table, 2 + index * 2, len(table))
        table.extend(value + b"\xFF")
    if len(table) > TABLE_SIZE:
        raise ValueError("world text exceeds its original table allocation")
    rebuilt = raw[:BASE] + table.ljust(TABLE_SIZE, b"\0") + raw[BASE + TABLE_SIZE:]
    packed = stock[:8] + compress(rebuilt, compresslevel=9, mtime=0)
    if len(packed) > len(stock):
        raise ValueError("the world module exceeds its original CD file allocation")
    packed = packed.ljust(len(stock), b"\0")
    if module(packed) != rebuilt or [b"".join(v for v, _ in row) for row in strings(rebuilt)] != expected:
        raise ValueError("the edited world text did not round-trip")
    return [(*ASSET, packed), *resize_scripts(scripts, sizes)]


def export(project, output, font):
    if output.exists():
        raise ValueError(f"choose a new output folder: {output}")
    variants = {}
    for number in (1, 2, 3):
        source = image_path(project / "OriginalROM-JP", number)
        target = image_path(project / "OriginalROM", number)
        with source.open("rb") as jp_file, open_base(target, number) as ko_file:
            jp, ko = Disc(jp_file), Disc(ko_file)
            scripts = reviewed_scripts(ko)
            hashes = tuple((name, sha256(k[0]).hexdigest()) for name, k in scripts.items())
            assets = tuple(d.file(*asset)[1] for d in (jp, ko) for asset in (ASSET, ("INIT", "WINDOW.BIN")))
        discs, _ = variants.setdefault((*assets, hashes), ([], scripts))
        discs.append(number)
    records = []
    for (jp, jp_window, ko, ko_window, _), (discs, scripts) in variants.items():
        from text.legacy_codebook import large_reading
        reading = large_reading(ko_window, jp_window, font,
                                project / "Pipeline" / "원본자료" / "한글패치-인코딩" / "ff7K(PS).tbl")
        for index, (source, target) in enumerate(zip(strings(module(jp)), strings(module(ko)), strict=True)):
            original, current = display(source), display(target, reading)
            windows = []
            for name, (*_, calls) in scripts.items():
                for offset, opcode, location in calls.get(index, ()):
                    windows.append({"file": name, "offset": hex(offset), "type": "choice" if opcode == CHOICE else "message",
                                    "window": location[-4:] if location else None})
            literal = review.CONTROL.sub("", original or "")
            if kernel.western(literal):
                status = "protected_latin"
            elif not review.JAPANESE.search(literal):
                status = "glyph_restoration" if editable_text(original, current) else "no_japanese_text"
            elif index >= REGION_COUNT and not windows:
                status = "no_script_reference"
            elif not current:
                status = "missing_korean"
            else:
                status = "editable"
            records.append({"index": index, "discs": discs, "japanese": original, "korean": current,
                            "japanese_hex": review.join_bytes(source), "patched_hex": review.join_bytes(target),
                            "status": status, "windows": windows})
    output.mkdir(parents=True, exist_ok=False)
    transcript = output / "world-lines.jsonl"
    transcript.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in records), encoding="utf-8")
    draft = [{**row, "text": ""} for row in records
             if row["status"] == "missing_korean" or editable_text(row["japanese"], row["korean"])]
    (output / "world-edits.json").write_text(json.dumps(draft, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return transcript
