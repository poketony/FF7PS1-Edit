from hashlib import sha256
from io import BytesIO
from struct import unpack_from

from PIL import Image

from text.ff7tools.field import MapData, Section


ASSET = "FIELD/MRKT3.MIM"


def tilemap_hash(disc):
    _, data = disc.file("FIELD", "MRKT3.DAT")
    tilemap = MapData(BytesIO(data)).sections[Section.TILEMAP]
    return sha256(tilemap).hexdigest()


def rgb(value):
    # Use the same 5-bit expansion as the background preview.
    components = [(value >> shift) & 31 for shift in (0, 5, 10)]
    return tuple((value << 3) | (value >> 2) for value in components)


def png_pixels(folder, filename, size, expected_hash=None):
    path = (folder / filename).resolve()
    if not path.is_relative_to(folder):
        raise ValueError(f"{path}: keep the sign PNG beside its manifest")
    if expected_hash is not None and sha256(path.read_bytes()).hexdigest() != expected_hash:
        raise ValueError(f"{path}: the original sign PNG changed")
    with Image.open(path) as image:
        if image.format != "PNG" or image.size != size:
            raise ValueError(f"{path}: expected a {size[0]}×{size[1]} PNG")
        image = image.convert("RGBA")
        if image.getchannel("A").getextrema() != (255, 255):
            raise ValueError(f"{path}: use opaque colors for the sign")
        return list(image.convert("RGB").getdata())


def apply(disc, reference, original, edit, folder):
    if any(tilemap_hash(source) != edit["tilemap_sha256"] for source in (disc, reference)):
        raise ValueError(f"{ASSET}: the original sign placements changed")
    palette_end, _, _, palette_width, palette_height = unpack_from("<I4H", original)
    page_size, _, _, page_width, page_height = unpack_from("<I4H", original, palette_end)
    if (palette_width != 256 or palette_end != 12 + palette_width * palette_height * 2
            or page_size != 12 + page_width * page_height * 2 or palette_end + page_size > len(original)):
        raise ValueError(f"{ASSET}: invalid background palette or image page")
    updated = bytearray(original)
    assigned = set()
    for sign in edit["signs"]:
        palette_id = sign["palette"]
        if not 0 <= palette_id < palette_height:
            raise ValueError(f"{ASSET}: unknown sign palette")
        words = unpack_from("<256H", original, 12 + palette_id * 512)
        colors = [rgb(word) for word in words]
        opaque = [index for index, word in enumerate(words) if word != 0]
        size = tuple(sign["size"])
        source = png_pixels(folder, sign["source_png"], size, sign["source_sha256"])
        replacement = png_pixels(folder, sign["png"], size)
        offsets = {}
        for pixel, address, count in sign["mapped_runs"]:
            if (pixel < 0 or count <= 0 or pixel + count > len(source)
                    or not palette_end + 12 <= address < address + count <= palette_end + page_size):
                raise ValueError(f"{ASSET}: invalid sign pixel mapping")
            for n in range(count):
                if pixel + n in offsets or address + n in assigned:
                    raise ValueError(f"{ASSET}: overlapping sign pixels")
                offsets[pixel + n] = address + n
                assigned.add(address + n)
        matched = {}
        for pixel, (before, after) in enumerate(zip(source, replacement, strict=True)):
            at = offsets.get(pixel)
            if at is not None and (not words[original[at]] or colors[original[at]] != before):
                raise ValueError(f"{ASSET}: sign pixel does not match the Japanese background")
            if before == after:
                continue
            if at is None:
                x, y = pixel % size[0], pixel // size[0]
                raise ValueError(f"{sign['png']}: pixel {x},{y} is outside the editable area")
            if after not in matched:
                matched[after] = min(opaque, key=lambda i: sum((a - b) ** 2 for a, b in zip(colors[i], after)))
            updated[at] = matched[after]
    return bytes(updated)
