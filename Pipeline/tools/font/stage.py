import csv
import json
from gzip import compress
from hashlib import sha256
from struct import pack, unpack_from
from zlib import decompress, error

from PIL import Image

from common.disc import Disc, image_path, open_base
from font import rasterize, renderer


NATIVE_BANKS = (
    ("base", 1, 0, 0, 231), ("FA", 1, 0, 132, 210),
    ("FB", 1, 2, 0, 231), ("FC", 1, 2, 132, 210),
    ("FD", 2, 0, 0, 210), ("FE", 2, 2, 0, 210),
)
LEVELS = {0: 0, 85: 1, 90: 1, 255: 2}
DIALOGUE_SAMPLES = {
    # Visible lines from MD1STIN #30 and MD1_1 #38, including the approved native '참'.
    "15": "간", "79": "다", "77": "신", "FC18": "참", "FA42": "날", "FA85": "따",
    "A8": "라", "84": "와", "2D": "너", "FCB6": "희", "4B": "들", "6C": "이",
    "FABA": "름", "FB98": "엔", "21": "관", "FB73": "심", "30": "없", "FBC1": "임",
    "80": "무", "13": "가", "FA3F": "끝", "28": "나", "59": "면", "2A": "남",
    "A5": "하", "9B": "지", "73": "소",
}


def window_sections(data):
    sections = []
    offset = 0
    while data[offset + 6:offset + 8] == b"\x1f\x8b":
        zipped, size, kind = unpack_from("<3H", data, offset)
        start = offset + 6
        offset = start + zipped
        try:
            raw = decompress(data[start:offset], wbits=31)
        except error as exc:
            raise ValueError("WINDOW.BIN has invalid gzip data") from exc
        if len(raw) != size or offset > len(data):
            raise ValueError("WINDOW.BIN chunk size did not match")
        sections.append((kind, raw))
    if [kind for kind, _ in sections] != [0, 0, 0, 1] or any(data[offset:]):
        raise ValueError("WINDOW.BIN has an unexpected chunk layout")
    return [data for _, data in sections]


def replace_window_sections(window, updates):
    expected = window_sections(window)
    members = []
    offset = 0
    for index, raw in enumerate(expected):
        zipped, size, kind = unpack_from("<3H", window, offset)
        end = offset + 6 + zipped
        if index in updates:
            replacement = updates[index]
            if len(replacement) != size:
                raise ValueError("WINDOW.BIN replacement section size changed")
            member = compress(replacement, compresslevel=9, mtime=0)
            members.append(pack("<3H", len(member), size, kind) + member)
            expected[index] = replacement
        else:
            members.append(window[offset:end])
        offset = end
    packed = b"".join(members)
    if len(packed) > len(window):
        raise ValueError("the updated font exceeds the original WINDOW.BIN allocation")
    result = packed.ljust(len(window), b"\0")
    if window_sections(result) != expected:
        raise ValueError("the updated WINDOW.BIN members did not round-trip")
    return result


def native_fonts(window):
    chunks = window_sections(window)
    widths = chunks[-1]
    if len(widths) != sum(bank[-1] for bank in NATIVE_BANKS):
        raise ValueError("width table and native font slots disagree")
    atlases = []
    for name, index, shift, top, count in NATIVE_BANKS:
        data = chunks[index]
        if data[:8] != b"\x10\0\0\0\x08\0\0\0":
            raise ValueError("not an indexed WINDOW.BIN font texture")
        tex = 8 + unpack_from("<I", data, 8)[0]
        _, _, _, words, height = unpack_from("<I4H", data, tex)
        width = words * 4
        pixels = [n for value in data[tex + 12:] for n in (value & 15, value >> 4)]
        rows = (count + 20) // 21
        if len(pixels) != width * height or top + rows * 12 > height:
            raise ValueError("native texture data does not fit the font atlas")
        plane = Image.new("L", (width, height))
        plane.putdata([((n >> shift) & 3) * 85 for n in pixels])
        atlases.append((name, count, plane.crop((0, top, 21 * 12, top + rows * 12))))
    return widths, atlases


def pack_glyphs(output):
    with (output / "glyphs.csv").open(encoding="utf-8-sig") as stream:
        rows = list(csv.DictReader(stream))
    glyphs = bytearray()
    widths = bytearray()
    seen = set()
    opened = {}
    for row in rows:
        page = row["page"]
        if page not in opened:
            with Image.open(output / f"font-{page}.png") as image:
                opened[page] = image.copy()
        x, y = int(row["x"]), int(row["y"])
        values = bytes(LEVELS[p] for p in opened[page].crop((x, y, x + 12, y + 12)).tobytes())
        width = int(row["advance"])
        if len(values) != 144 or not 1 <= width <= rasterize.MAX_ADVANCE or values in seen:
            raise ValueError(f"invalid or duplicate bitmap: {row['unicode']}")
        seen.add(values)
        packed = bytes(sum(values[i + j] << (2 * j) for j in range(4)) for i in range(0, 144, 4))
        unpacked = bytes((byte >> shift) & 3 for byte in packed for shift in (0, 2, 4, 6))
        if unpacked != values:
            raise ValueError(f"2bpp glyph round trip failed: {row['unicode']}")
        glyphs.extend(packed)
        widths.append(width)
    (output / "glyphs.2bpp").write_bytes(glyphs)
    (output / "widths.bin").write_bytes(widths)
    return {"count": len(rows), "glyph_bytes": len(glyphs), "sha256": sha256(glyphs).hexdigest()}


def packed_dialogue_repertoire(font):
    chars, data, widths = font
    matched = {}
    for index, char in enumerate(chars):
        if "가" <= char <= "힣":
            at = index * 36
            tile = bytes((value >> shift) & 3 for value in data[at:at + 36] for shift in (0, 2, 4, 6))
            matched[tile] = char, widths[index]
    return matched


def dialogue_slots(window, repertoire):
    widths, banks = native_fonts(window)
    matched = {}
    first = 0
    for bank, count, image in banks:
        for slot in range(count):
            x, y = (slot % 21) * 12, (slot // 21) * 12
            pixels = image.crop((x, y, x + 12, y + 12)).tobytes()
            tile = bytes(LEVELS.get(pixel, 3) for pixel in pixels)
            glyph = repertoire.get(tile)
            if glyph and widths[first + slot] == glyph[1]:
                prefix = "" if bank == "base" else bank
                matched[f"{prefix}{slot:02X}"] = glyph[0]
        first += count
    return matched


def verified_dialogue_slots(matched):
    return all(matched.get(code) == char for code, char in DIALOGUE_SAMPLES.items())


def match_dialogue(window, repertoire):
    matched = dialogue_slots(window, repertoire)
    if not verified_dialogue_slots(matched):
        raise ValueError("the supplied 12-pixel font does not match the Korean dialogue tiles")
    return {
        "window_sha256": sha256(window).hexdigest(),
        "verified_dialogue_samples": len(DIALOGUE_SAMPLES),
        "matched_slots": len(matched),
        "matched_hangul": len(set(matched.values())),
        "slot_to_hangul": matched,
    }


def restore_punctuation(output, window):
    from font.brackets import pack_tile, repair_font, unpack_tile

    pages = {}
    with (output / "glyphs.csv").open(encoding="utf-8-sig") as stream:
        rows = list(csv.DictReader(stream))
    data = bytearray()
    for row in rows:
        path = output / f"font-{row['page']}.png"
        if path not in pages:
            with Image.open(path) as page:
                pages[path] = page.copy()
        x, y = int(row["x"]), int(row["y"])
        values = bytes(LEVELS[p] for p in pages[path].crop((x, y, x + 12, y + 12)).tobytes())
        data.extend(pack_tile(values))
    _, corrected, widths = repair_font(([row["character"] for row in rows], bytes(data),
                                        bytes(int(row["advance"]) for row in rows)), window)
    changed = set()
    for i, row in enumerate(rows):
        row["advance"] = widths[i]
        start = i * 36
        if data[start:start + 36] == corrected[start:start + 36]:
            continue
        tile = Image.new("L", (12, 12))
        tile.putdata([0 if not p else 85 if p == 1 else 255 for p in unpack_tile(corrected[start:start + 36])])
        path = output / f"font-{row['page']}.png"
        pages[path].paste(tile, (int(row["x"]), int(row["y"])))
        changed.add(path)
    for path in changed:
        pages[path].save(path)
    with (output / "glyphs.csv").open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)


def generate(project, reference_font, output):
    repertoire = rasterize.build(reference_font, output)
    report = {"native": {}, "runtime_patched": False}
    report["renderer"] = {"base": {}, "jp": {}}
    matches = {}
    for number in (1, 2, 3):
        for name, folder in (("base", "OriginalROM"), ("jp", "OriginalROM-JP")):
            path = image_path(project / folder, number, required=(name == "base"))
            if path is None:
                continue
            stream = open_base(path, number) if name == "base" else path.open("rb")
            with stream:
                disc = Disc(stream)
                report["renderer"][name][number] = renderer.inspect(disc, number)
                if name == "base":
                    matches[number] = match_dialogue(disc.file("INIT", "WINDOW.BIN")[1], repertoire)
    for name, folder in (("base", "OriginalROM"), ("jp", "OriginalROM-JP")):
        path = image_path(project / folder, 1, required=(name == "base"))
        if path is None:
            continue
        stream = open_base(path, 1) if name == "base" else path.open("rb")
        with stream:
            _, window = Disc(stream).file("INIT", "WINDOW.BIN")
        widths, atlases = native_fonts(window)
        if name == "jp":
            restore_punctuation(output, window)
        report["native"][name] = {
            "window_sha256": sha256(window).hexdigest(),
            "width_count": len(widths),
            "banks": {bank: count for bank, count, _ in atlases},
        }
        (output / f"{name}-widths.bin").write_bytes(widths)
        for bank, _, image in atlases:
            image.save(output / f"{name}-{bank}.png")
    report["prepared"] = pack_glyphs(output)
    (output / "font.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    evidence = {"font_sha256": sha256(reference_font.read_bytes()).hexdigest(), "strike_px": 12, "discs": matches}
    (output / "dialogue-font.json").write_text(json.dumps(evidence, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return report


def glyph_advance(metric):
    """12px glyphs store the left bearing in the high three bits."""
    return (metric & 31) + (metric >> 5)


def advances(window):
    return bank_advances(window_sections(window)[-1])


def bank_advances(widths):
    result = {}
    start = 0
    for label, _, _, _, count in NATIVE_BANKS:
        prefix = b"" if label == "base" else bytes.fromhex(label)
        for index, value in enumerate(widths[start:start + count]):
            result[prefix + bytes((index,))] = glyph_advance(value)
        start += count
    return result
