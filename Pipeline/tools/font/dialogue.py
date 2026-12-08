from hashlib import sha256
from struct import unpack_from

from PIL import Image

from font.brackets import FD_WIDTH_START, native_base_texture, native_texture, native_tile, native_tile_offsets
from font.stage import replace_window_sections, window_sections


# SHOP loads portraits over FD 81 at (841, 460). The FE D1 upper plane
# at (892, 496) is outside the portraits. Other consumers keep FD 81.
SHOP_EOT_SOURCE = b"\xFD\x81"
SHOP_EOT_ALIAS = b"\xFE\xD1"
SHOP_EOT_PIXELS = "bcc920f8bec87fe95425717783d32917ca78adfed5898c8d3a20d3a49555ee3b"


def shop_eot_tile(texture):
    glyph = native_tile(texture, SHOP_EOT_SOURCE[1])
    if sha256(glyph).hexdigest() != SHOP_EOT_PIXELS:
        raise ValueError("the stock 12px glyph for 엇 changed")
    offsets = native_tile_offsets(texture, SHOP_EOT_ALIAS[1])
    stock = bytes(texture[at] for at in offsets)
    merged = bytes((value & 0x33) | (low << 2) | (high << 6)
                   for value, low, high in zip(stock, glyph[::2], glyph[1::2], strict=True))
    if any(value & 0xCC for value in stock) and stock != merged:
        raise ValueError("the shop's spare 엇 tile is no longer available")
    return merged


def install_shop_eot(window):
    sections = window_sections(window)
    texture, metrics = sections[2], sections[-1]
    if (metrics[FD_WIDTH_START + SHOP_EOT_SOURCE[1]]
            != metrics[FD_WIDTH_START + 210 + SHOP_EOT_ALIAS[1]]
            or metrics[FD_WIDTH_START + SHOP_EOT_SOURCE[1]] != 12):
        raise ValueError("the original and spare 엇 tiles have different advances")
    revised = bytearray(texture)
    for at, value in zip(native_tile_offsets(texture, SHOP_EOT_ALIAS[1]), shop_eot_tile(texture), strict=True):
        revised[at] = value
    return replace_window_sections(window, {2: bytes(revised)}) if revised != texture else window


def read_comma(path):
    with Image.open(path) as image:
        if image.format != "PNG" or image.size != (12, 12):
            raise ValueError(f"{path.name}: expected a 12×12 PNG")
        pixels = image.convert("RGBA").getdata()
        palette = {(tone, tone, tone, 255): tone // 85 for tone in (85, 170, 255)}
        try:
            tile = bytes(0 if pixel[3] == 0 else palette[pixel] for pixel in pixels)
        except KeyError as exc:
            raise ValueError(f"{path.name}: use transparency and opaque gray values 85, 170 or 255") from exc
    if not any(tile):
        raise ValueError(f"{path.name}: the comma tile is blank")
    return tile


def edit_window(window, comma=None):
    opening_quote, full_space = 0xDD, 0x3F
    sections = window_sections(window)
    metrics = bytearray(sections[3])
    if metrics[opening_quote] != 0x48 or metrics[full_space] != 8:
        raise ValueError("the original Korean quote or continuation metrics differ")
    # Preserve the quote's two-pixel left bearing. Match its total advance to the continuation indent.
    metrics[opening_quote] = 0x46
    metrics[FD_WIDTH_START + 0xC8] = 8
    updates = {1: native_base_texture(sections[1], metrics),
               2: native_texture(sections[2], metrics), 3: bytes(metrics)}
    if comma is not None:
        if len(comma) != 144 or any(value > 3 for value in comma):
            raise ValueError("the comma must be a 12×12 two-bit tile")
        texture = bytearray(updates[1])
        header = 8 + unpack_from("<I", texture, 8)[0]
        layout = unpack_from("<I4H", texture, header)
        if layout != (16140, 896, 256, 64, 252):
            raise ValueError("the original Korean dialogue texture layout differs")
        words = layout[3]
        slot = 0x3D
        x, y = (slot % 21) * 12, (slot // 21) * 12
        for row in range(12):
            for column in range(0, 12, 2):
                at = header + 12 + (y + row) * words * 2 + (x + column) // 2
                low, high = comma[row * 12 + column:row * 12 + column + 2]
                # The FB plane occupies the other two bits of each pixel.
                texture[at] = (texture[at] & 0xCC) | low | (high << 4)
        updates[1] = bytes(texture)
    return replace_window_sections(window, updates)
