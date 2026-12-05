"""Prepare 12px glyphs for a PS1 font extension, without changing the disc."""

import argparse
import csv
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont


CELL = 12
COLUMNS = 21
ROWS = 21
SYMBOLS = "…·、。「」『』〈〉【】–—“”‘’×÷±♥○△□✕→★☆♪％￥㎏"


def ks_hangul():
    chars = [
        bytes((lead, trail)).decode("euc_kr")
        for lead in range(0xB0, 0xC9)
        for trail in range(0xA1, 0xFF)
    ]
    if len(set(chars)) != 2350 or any(not "가" <= char <= "힣" for char in chars):
        raise ValueError("unexpected KS X 1001 Hangul repertoire")
    return chars


def draw_glyph(char, font, latin, fallback):
    face = latin if char.isascii() else fallback if char in "✕" else font
    raw = Image.new("L", (24, 24))
    ImageDraw.Draw(raw).text((2, 2), char, font=face, fill=255)
    box = raw.getbbox()
    if box is None:
        if char != " ":
            raise ValueError(f"empty glyph for U+{ord(char):04X}")
        return Image.new("L", (CELL, CELL)), 5

    width = max(3, min(11, round(face.getlength(char))))
    if "가" <= char <= "힣":
        width = 12
    shape = raw.crop(box)
    if shape.width > 11 or shape.height > 11:
        shape = shape.resize((min(11, shape.width), min(11, shape.height)), Image.Resampling.LANCZOS)
    y = min(max(box[1] - 3, 0), 11 - shape.height)
    mask = Image.new("L", (CELL, CELL))
    mask.paste(shape.point(lambda value: 255 if value >= 96 else 0), (0, y))
    if not mask.getbbox():
        raise ValueError(f"rasterization lost U+{ord(char):04X}")
    edge = mask.filter(ImageFilter.MaxFilter(3))
    tile = edge.point(lambda value: 1 if value else 0)
    tile.paste(2, (0, 0, CELL, CELL), mask)
    return tile, width


def build(font_path, output):
    if output.exists():
        raise ValueError("choose a new output folder")
    font = ImageFont.truetype(str(font_path), 11)
    latin = ImageFont.truetype(str(font_path.with_name("consola.ttf")), 11)
    fallback = ImageFont.truetype(str(font_path.with_name("seguisym.ttf")), 11)
    chars = ks_hangul() + [chr(code) for code in range(0x20, 0x7F)] + list(SYMBOLS)
    if len(set(chars)) != len(chars):
        raise ValueError("duplicate codepoints in the font source")

    pages = []
    index = []
    page_size = COLUMNS * ROWS
    dummy = draw_glyph("\uffff", font, latin, fallback)[0].tobytes()
    seen = {}
    for number, char in enumerate(chars):
        page, slot = divmod(number, page_size)
        x, y = slot % COLUMNS * CELL, slot // COLUMNS * CELL
        if slot == 0:
            pages.append(Image.new("L", (COLUMNS * CELL, ROWS * CELL)))
        tile, width = draw_glyph(char, font, latin, fallback)
        bitmap = tile.tobytes()
        if bitmap == dummy:
            raise ValueError(f"font substitute glyph for U+{ord(char):04X}")
        if bitmap in seen:
            raise ValueError(f"U+{ord(char):04X} has the same bitmap as U+{ord(seen[bitmap]):04X}")
        seen[bitmap] = char
        pages[page].paste(tile, (x, y))
        index.append((char, f"U+{ord(char):04X}", page, x, y, width))

    output.mkdir(parents=True, exist_ok=False)
    for page, pixels in enumerate(pages):
        pixels.point(lambda value: (0, 90, 255)[min(value, 2)]).save(output / f"font-{page}.png")
    with (output / "glyphs.csv").open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(("character", "unicode", "page", "x", "y", "advance"))
        writer.writerows(index)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("font", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    build(args.font, args.output)
