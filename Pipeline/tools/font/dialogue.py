from struct import unpack_from

from PIL import Image

from font.brackets import FD_WIDTH_START, native_base_texture, native_texture
from font.stage import replace_window_sections, window_sections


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
