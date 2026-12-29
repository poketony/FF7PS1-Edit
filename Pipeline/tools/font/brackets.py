from struct import unpack_from

from font.stage import NATIVE_BANKS, glyph_advance, native_fonts, replace_window_sections, window_sections


CELL = 12
TILE_BYTES = 36
LEFT = "【"
RIGHT = "】"
NATIVE_LEFT = 0xCB
NATIVE_RIGHT = 0xCC
FD_WIDTH_START = sum(bank[-1] for bank in NATIVE_BANKS[:4])
FC_WIDTH_START = sum(bank[-1] for bank in NATIVE_BANKS[:3])
BASE_LAYOUT = (16140, 896, 256, 64, 252)
FD_LAYOUT = (7692, 832, 388, 64, 120)
PAIRS = ("()", "[]", "{}", "<>", "「」", "『』", "〈〉", "【】", "“”", "‘’")


def unpack_tile(packed):
    if len(packed) != TILE_BYTES:
        raise ValueError("expected a 12×12 two-bit bracket tile")
    return bytes(value >> shift & 3 for value in packed for shift in (0, 2, 4, 6))


def pack_tile(pixels):
    return bytes(sum(pixels[at + i] << (i * 2) for i in range(4))
                 for at in range(0, len(pixels), 4))


def align_opening(left, right, advance):
    """Mirror the closing bracket's inner margin by shifting the opening tile."""
    active_left = [at % CELL for at, pixel in enumerate(left) if pixel]
    active_right = [at % CELL for at, pixel in enumerate(right) if pixel]
    if not active_left or not active_right:
        raise ValueError("missing bracket glyph pixels")
    shift = advance - min(active_right) - 1 - max(active_left)
    if min(active_left) + shift < 0 or max(active_left) + shift >= CELL:
        raise ValueError("the aligned opening bracket exceeds its tile")
    result = bytearray(CELL * CELL)
    for at, pixel in enumerate(left):
        if pixel:
            result[at + shift] = pixel
    return bytes(result)


def packed_symbol(pixels, metric):
    levels = shifted(bytes(value // 85 for value in pixels), metric >> 5)
    return pack_tile(levels), glyph_advance(metric)


def field_opening_tile(font):
    chars, source, widths = font
    left, right = chars.index(LEFT), chars.index(RIGHT)
    if widths[left] != widths[right]:
        raise ValueError("the field brackets have different advances")
    before = source[left * TILE_BYTES:(left + 1) * TILE_BYTES]
    close = source[right * TILE_BYTES:(right + 1) * TILE_BYTES]
    return pack_tile(align_opening(unpack_tile(before), unpack_tile(close), widths[left]))


def native_tile_offsets(texture, slot, top=0, layout=FD_LAYOUT):
    header = 8 + unpack_from("<I", texture, 8)[0]
    if unpack_from("<I4H", texture, header) != layout:
        raise ValueError("the native Korean bracket atlas differs")
    x, y = (slot % 21) * CELL, top + (slot // 21) * CELL
    return [header + 12 + (y + row) * 128 + (x + col) // 2
            for row in range(CELL) for col in range(0, CELL, 2)]


def native_tile(texture, slot, top=0, plane=0, layout=FD_LAYOUT):
    return bytes(texture[at] >> (shift + plane) & 3
                 for at in native_tile_offsets(texture, slot, top, layout) for shift in (0, 4))


def put_native_tile(texture, slot, pixels, layout=FD_LAYOUT):
    result = bytearray(texture)
    for i, at in enumerate(native_tile_offsets(texture, slot, layout=layout)):
        low, high = pixels[i * 2:i * 2 + 2]
        # The other logical font bank occupies the two remaining bits.
        result[at] = (texture[at] & 0xCC) | low | (high << 4)
    return bytes(result)


def native_base_texture(texture, widths):
    left = native_tile(texture, 0xDF, layout=BASE_LAYOUT)
    right = native_tile(texture, 0x05, top=132, plane=2, layout=BASE_LAYOUT)
    advance = (widths[0xDF] & 31) - (widths[FC_WIDTH_START + 0x05] >> 5)
    return put_native_tile(texture, 0xDF, align_opening(left, right, advance), BASE_LAYOUT)


def native_texture(texture, widths):
    if bytes(widths[FD_WIDTH_START + NATIVE_LEFT:FD_WIDTH_START + NATIVE_RIGHT + 1]) != b"\x06\x06":
        raise ValueError("the native Korean bracket advances differ")
    left = native_tile(texture, NATIVE_LEFT)
    right = native_tile(texture, NATIVE_RIGHT)
    aligned = align_opening(left, right, 6)
    return put_native_tile(texture, NATIVE_LEFT, aligned)


def align_native_window(window):
    sections = window_sections(window)
    widths = bytearray(sections[3])
    widths[0xDD] = 0x46
    # Both kinds of line-initial quotation use the eight-pixel continuation indent.
    widths[FD_WIDTH_START + 0xC8] = 8
    return replace_window_sections(window, {
        1: native_base_texture(sections[1], widths),
        2: native_texture(sections[2], widths), 3: bytes(widths),
    })


def shifted(pixels, distance):
    active = [i % CELL for i, value in enumerate(pixels) if value]
    if active and not (0 <= min(active) + distance <= max(active) + distance < CELL):
        raise ValueError("punctuation bearing would clip its glyph")
    result = bytearray(CELL * CELL)
    for i, value in enumerate(pixels):
        if value:
            result[i + distance] = value
    return bytes(result)


def repair_font(font, japanese_window):
    """Use the native strike and bake renderer bearings into extra field tiles."""
    from font.rasterize import with_shadow
    from PIL import Image

    chars, source, source_widths = font
    source, widths = bytearray(source), bytearray(source_widths)
    jp_widths, banks = native_fonts(japanese_window)
    atlas = banks[0][2]
    # These are the original Japanese base-bank slots, not the relocated Korean slots.
    slots = {"(": 0xDF, ")": 0xE0, "「": 0xDD, "」": 0xDE,
             "『": 0xB0, "』": 0xB1, "【": 0xD7, "】": 0xD8}
    restored = {}
    for pair in ("()", "「」", "『』", "【】"):
        tiles, metrics = [], []
        for char in pair:
            slot = slots[char]
            x, y = slot % 21 * CELL, slot // 21 * CELL
            tiles.append(bytes(0 if not pixel else 1 if pixel == 85 else 2
                               for pixel in atlas.crop((x, y, x + CELL, y + CELL)).tobytes()))
            metrics.append(0x46 if char == "「" else 8 if char == "『" else jp_widths[slot])
        tiles[0] = align_opening(tiles[0], tiles[1], (metrics[0] & 31) - (metrics[1] >> 5))
        for char, values, metric in zip(pair, tiles, metrics, strict=True):
            restored[char] = shifted(values, metric >> 5), glyph_advance(metric)

    # The grayscale fallback lost most of 〉. Reflect the intact primary stroke,
    # then generate the shadow on the same lower/right side for both glyphs.
    start = chars.index("〈") * TILE_BYTES
    original = unpack_tile(source[start:start + TILE_BYTES])
    points = [(i % CELL, i // CELL) for i, value in enumerate(original) if value >= 2]
    lo, hi = min(x for x, _ in points), max(x for x, _ in points)
    for char in "〈〉":
        mask = Image.new("L", (CELL, CELL))
        for x, y in points:
            mask.putpixel((x - lo if char == "〈" else hi - x + 1, y), 255)
        restored[char] = with_shadow(mask).tobytes(), hi - lo + 3

    for pair in PAIRS:
        if pair[0] in restored:
            continue
        i, j = (chars.index(char) for char in pair)
        left = unpack_tile(source[i * TILE_BYTES:(i + 1) * TILE_BYTES])
        right = unpack_tile(source[j * TILE_BYTES:(j + 1) * TILE_BYTES])
        restored[pair[0]] = align_opening(left, right, widths[i]), widths[i]
    for char, (values, advance) in restored.items():
        i = chars.index(char)
        source[i * TILE_BYTES:(i + 1) * TILE_BYTES] = pack_tile(values)
        widths[i] = advance
    return chars, bytes(source), bytes(widths)
