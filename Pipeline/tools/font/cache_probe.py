from hashlib import sha256
from struct import unpack_from

from common.disc import Disc, image_path, open_base
from font.psx_pages import CELL, IMAGE_HEIGHT, TEXTURE_WIDTH, fingerprint
from font.rasterize import ks_hangul
from font.stage import window_sections


SLOT = 0xD1
GLYPH = "힝"


def read_tiles(window, slots):
    texture = window_sections(window)[2]
    header = 8 + unpack_from("<I", texture, 8)[0]
    _, x, y, width_words, height = unpack_from("<I4H", texture, header)
    if (x, y, width_words, height) != (832, 388, 64, 120):
        raise ValueError("the current disc uses a different native font texture layout")
    width_bytes = width_words * 2
    data = texture[header + 12:]
    tiles = {}
    for slot in slots:
        if not 0 <= slot < 210:
            raise ValueError(f"invalid native font slot {slot:#04x}")
        u, v = (slot % 21) * CELL, (slot // 21) * CELL
        tile = b"".join(data[(v + row) * width_bytes + u // 2:(v + row) * width_bytes + (u + CELL) // 2]
                        for row in range(CELL))
        if len(tile) != 72 or not any(tile) or any(value & 0xCC for value in tile):
            raise ValueError(f"native glyph FE {slot:02X} does not have a blank upper plane")
        tiles[slot] = (x + u // 4, y + v, tile)
    return tiles


def read_tile(window):
    return read_tiles(window, (SLOT,))[SLOT]


def compose_tile(tile, packed):
    added = [value >> shift & 3 for value in packed for shift in (0, 2, 4, 6)]
    native = [value for byte in tile for value in (byte & 15, byte >> 4)]
    merged = [a | (b << 2) for a, b in zip(native, added, strict=True)]
    composite = bytes(merged[i] | (merged[i + 1] << 4) for i in range(0, len(merged), 2))
    if any((before & 0x33) != (after & 0x33) for before, after in zip(tile, composite, strict=True)):
        raise ValueError("new glyph changed a neighbouring glyph in the same texels")
    return composite


def prepare(project, glyphs):
    verified = []
    candidate = None
    for n in (1, 2, 3):
        source = image_path(project / "OriginalROM", n)
        with open_base(source, n) as stream:
            _, window = Disc(stream).file("INIT", "WINDOW.BIN")
        native = read_tile(window)
        if candidate is not None and native != candidate:
            raise ValueError("native scratch glyph differs between the three discs")
        candidate = native
        verified.append(n)

    old_x, old_y, tile = candidate
    index = ks_hangul().index(GLYPH)
    packed = (glyphs / "glyphs.2bpp").read_bytes()[index * 36:(index + 1) * 36]
    composite = compose_tile(tile, packed)

    return (old_x, old_y, tile, composite, packed), {
        "source_discs": verified,
        "legacy_slot": f"FD {SLOT:02X}",
        "blank_plane": f"FE {SLOT:02X}",
        "vram_words": [old_x, old_y, 3, 12],
        "new_glyph": GLYPH,
        "legacy_tile_sha256": sha256(tile).hexdigest(),
        "composite_sha256": sha256(composite).hexdigest(),
    }


def expected_screen(tile, merged):
    low = bytes(n & 3 for byte in tile for n in (byte & 15, byte >> 4))
    high = bytes(n >> 2 for byte in merged for n in (byte & 15, byte >> 4))
    image = bytearray(TEXTURE_WIDTH * IMAGE_HEIGHT)
    # The fourth column is the upper plane after restoration, so it remains blank.
    for column, bitmap in ((0, low), (1, high), (2, low), (4, low)):
        for row in range(CELL):
            start = row * TEXTURE_WIDTH + column * CELL
            image[start:start + CELL] = bitmap[row * CELL:(row + 1) * CELL]
    return fingerprint(image)
