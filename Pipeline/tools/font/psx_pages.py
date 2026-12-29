import csv
from hashlib import sha256
from struct import iter_unpack, pack

from common.paths import EDITED, WORK
from font.rasterize import MAX_ADVANCE, SYMBOLS, ks_hangul


CELL = 12
COLUMNS = 21
ROWS = 18
GLYPHS_PER_BANK = COLUMNS * ROWS
IMAGE_WIDTH = COLUMNS * CELL
IMAGE_HEIGHT = ROWS * CELL
TEXTURE_WIDTH = 256
COLORS = (0, 0x318C, 0x7FFF, 0x7C1F)
BACKGROUND = 0x0C42


def dialogue_source(pipeline):
    canonical = pipeline / EDITED / "INIT" / "WINDOW.BIN" / "글리프"
    return canonical if canonical.is_dir() else pipeline.parent / WORK / "Font-Dialogue"


def read_glyph_source(font):
    with (font / "glyphs.csv").open(encoding="utf-8-sig") as stream:
        chars = list(csv.DictReader(stream))
    data = (font / "glyphs.2bpp").read_bytes()
    widths = (font / "widths.bin").read_bytes()
    characters = ks_hangul() + [chr(i) for i in range(0x20, 0x7F)] + list(SYMBOLS)
    count = len(characters)
    if (len(data) != count * 36 or len(widths) != count
            or not all(1 <= width <= MAX_ADVANCE for width in widths)
            or [row["character"] for row in chars] != characters
            or [row["unicode"] for row in chars] != [f"U+{ord(char):04X}" for char in characters]):
        raise ValueError("invalid glyph source or missing Hangul")

    return characters, data, widths


def pack_pages(font):
    characters, data, _ = read_glyph_source(font)
    count = len(characters)
    banks = []
    for first in range(0, count, GLYPHS_PER_BANK):
        plane = bytearray(TEXTURE_WIDTH * IMAGE_HEIGHT)
        for slot, index in enumerate(range(first, min(first + GLYPHS_PER_BANK, count))):
            values = [value >> shift & 3 for value in data[index * 36:index * 36 + 36] for shift in (0, 2, 4, 6)]
            u, v = (slot % COLUMNS) * CELL, (slot // COLUMNS) * CELL
            for row in range(CELL):
                offset = (v + row) * TEXTURE_WIDTH + u
                plane[offset:offset + CELL] = values[row * CELL:(row + 1) * CELL]
        banks.append(bytes(plane))

    textures = []
    for low in range(0, len(banks), 2):
        plane_a = banks[low]
        plane_b = banks[low + 1] if low + 1 < len(banks) else bytes(len(plane_a))
        merged = [a | (b << 2) for a, b in zip(plane_a, plane_b, strict=True)]
        texture = bytes(merged[i] | (merged[i + 1] << 4) for i in range(0, len(merged), 2))
        expanded = [n for byte in texture for n in (byte & 15, byte >> 4)]
        if (bytes(n & 3 for n in expanded) != plane_a or bytes(n >> 2 for n in expanded) != plane_b):
            raise ValueError("4bpp texture bitplane round trip failed")
        textures.append(texture)
    report = {
        "characters": count, "hangul": 2350, "logical_banks": len(banks), "physical_pages": len(textures),
        "slots_per_bank": GLYPHS_PER_BANK, "width_words": TEXTURE_WIDTH // 4, "height": IMAGE_HEIGHT,
        "source_sha256": sha256(data).hexdigest(),
    }
    return banks, textures, report


def palette():
    values = [COLORS[nibble >> shift & 3] for shift in (0, 2) for nibble in range(16)]
    return pack("<32H", *values)


def fingerprint(plane):
    # Readback returns two 16-bit framebuffer pixels per GPUREAD word.
    image = bytearray()
    for y in range(IMAGE_HEIGHT):
        row = plane[y * TEXTURE_WIDTH:y * TEXTURE_WIDTH + IMAGE_WIDTH]
        for index in row:
            image.extend(pack("<H", COLORS[index] if index else BACKGROUND))
    result = 0x811C9DC5
    for (word,) in iter_unpack("<I", image):
        result = ((result ^ word) * 0x01000193) & 0xFFFFFFFF
    return result
