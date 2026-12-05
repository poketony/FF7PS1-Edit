import csv
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


CELL = 12
MAX_ADVANCE = CELL + 1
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


def with_shadow(stroke):
    pixels = stroke.load()
    tile = Image.new("L", stroke.size)
    tile.putdata([
        2 if pixels[x, y] else 1 if (
            (x and pixels[x - 1, y]) or (y and pixels[x, y - 1]) or (x and y and pixels[x - 1, y - 1])
        ) else 0
        for y in range(CELL) for x in range(CELL)
    ])
    return tile


def draw_hangul(char, font):
    bitmap, (left, top) = font.getmask2(char, mode="1", anchor="la")
    strike = Image.frombytes("L", bitmap.size, bytes(bitmap))
    mask = Image.new("L", (CELL, CELL))
    box = strike.getbbox()
    if not box:
        raise ValueError(f"rasterization lost U+{ord(char):04X}")
    # Wide syllables such as 하 retain the left edge and use one extra pixel of advance.
    wide = box[0] + left == 0
    mask.paste(strike, (left if wide else left - 1, top - 1))
    return with_shadow(mask), MAX_ADVANCE if wide else CELL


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
    shape = raw.crop(box)
    if shape.width > 11 or shape.height > 11:
        shape = shape.resize((min(11, shape.width), min(11, shape.height)), Image.Resampling.LANCZOS)
    y = min(max(box[1] - 3, 0), 11 - shape.height)
    mask = Image.new("L", (CELL, CELL))
    mask.paste(shape.point(lambda value: 255 if value >= 96 else 0), (0, y))
    if not mask.getbbox():
        raise ValueError(f"rasterization lost U+{ord(char):04X}")
    return with_shadow(mask), width


def build(font_path, output):
    if output.exists():
        raise ValueError("choose a new output folder")
    hangul_font = ImageFont.truetype(str(font_path), CELL)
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
        if "가" <= char <= "힣":
            tile, width = draw_hangul(char, hangul_font)
        else:
            tile, width = draw_glyph(char, font, latin, fallback)
        bitmap = tile.tobytes()
        if bitmap == dummy:
            raise ValueError(f"font substitute glyph for U+{ord(char):04X}")
        if bitmap in seen:
            raise ValueError(f"U+{ord(char):04X} has the same bitmap as U+{ord(seen[bitmap][0]):04X}")
        seen[bitmap] = char, width
        pages[page].paste(tile, (x, y))
        index.append((char, f"U+{ord(char):04X}", page, x, y, width))

    output.mkdir(parents=True, exist_ok=False)
    for page, pixels in enumerate(pages):
        pixels.point(lambda value: (0, 85, 255)[min(value, 2)]).save(output / f"font-{page}.png")
    with (output / "glyphs.csv").open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(("character", "unicode", "page", "x", "y", "advance"))
        writer.writerows(index)
    return {bitmap: glyph for bitmap, glyph in seen.items() if "가" <= glyph[0] <= "힣"}
