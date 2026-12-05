from dataclasses import dataclass
from struct import iter_unpack, pack, unpack_from

from PIL import Image


TIM_MAGIC = b"\x10\0\0\0"


def rgb555(value):
    return tuple(((value >> shift) & 31) * 255 // 31 for shift in (0, 5, 10))


@dataclass(frozen=True)
class Texture:
    offset: int
    pixels: int
    end: int
    size: tuple[int, int]
    depth: int
    palette: tuple[int, ...] = ()
    screen: bool = False

    def png(self, raw):
        data = raw[self.pixels:self.end]
        if self.depth == 16:
            colors = []
            for (value,) in iter_unpack("<H", data):
                rgb = rgb555(value)
                alpha = 255 if self.screen else 0 if value == 0 else 128 if value & 0x8000 else 255
                colors.append(rgb + (alpha,))
            image = Image.new("RGBA", self.size)
            image.putdata(colors)
            return image
        if self.depth == 4:
            data = bytes(nibble for byte in data for nibble in (byte & 15, byte >> 4))
        image = Image.frombytes("P", self.size, data)
        count = 1 << self.depth
        image.putpalette(bytes(c for color in self.palette[:count] for c in rgb555(color)).ljust(768, b"\0"))
        image.info["transparency"] = bytes(0 if c == 0 else 255 for c in self.palette[:count])
        return image

    def edit(self, raw, image, regions):
        before = self.png(raw)
        if self.screen and image.mode == "RGB":
            image = image.convert("RGBA")
        width, height = self.size
        for x, y, w, h in regions:
            if min(x, y) < 0 or min(w, h) <= 0 or x + w > width or y + h > height:
                raise ValueError("the approved graphics region is outside the texture")
        if image.size != before.size:
            raise ValueError(f"expected an unchanged {before.mode} image size of {width}×{height}")
        if self.depth in (4, 8) and image.mode in ("RGB", "RGBA") and len(self.palette) == 1 << self.depth:
            image = self.match_palette(image, before)
        if image.mode != before.mode:
            raise ValueError(f"expected a {before.mode} image with the native palette")
        if self.depth != 16 and image.getpalette() != before.getpalette():
            raise ValueError("the indexed PNG palette changed")
        data = bytearray(raw)
        for i, (old, new) in enumerate(zip(before.getdata(), image.getdata(), strict=True)):
            if old == new:
                continue
            row, col = divmod(i, width)
            if not any(x <= col < x + w and y <= row < y + h for x, y, w, h in regions):
                raise ValueError(f"unexpected pixel change outside the approved region at {col},{row}")
            if self.depth == 16:
                at = self.pixels + i * 2
                value = sum(round(component * 31 / 255) << shift for component, shift in zip(new[:3], (0, 5, 10)))
                if self.screen:
                    if new[3] != 255:
                        raise ValueError("the disc-change screen must be opaque")
                    value |= unpack_from("<H", raw, at)[0] & 0x8000
                elif new[3] == 128:
                    value |= 0x8000
                elif new[3] == 0:
                    value = 0
                elif new[3] != 255 or not value:
                    raise ValueError("the TIM pixel needs a valid PS1 transparency value")
                data[at:at + 2] = pack("<H", value)
            elif self.depth == 8:
                data[self.pixels + i] = new
            else:
                if new > 15:
                    raise ValueError("the replacement pixel is outside the 16-color palette")
                at, shift = self.pixels + i // 2, (i % 2) * 4
                data[at] = (data[at] & ~(15 << shift)) | (new << shift)
        return bytes(data)

    def match_palette(self, image, before):
        colors = [(*rgb555(value), 255 if value else 0) for value in self.palette]
        mapped = before.copy()
        choices = {}
        pixels = []
        updated = image.convert("RGBA")
        original = before.convert("RGBA")
        for index, old, new in zip(before.getdata(), original.getdata(), updated.getdata(), strict=True):
            if old == new:
                pixels.append(index)
                continue
            if new not in choices:
                candidates = [i for i, color in enumerate(colors) if color[3] == new[3]]
                if not candidates:
                    raise ValueError("the TIM palette cannot represent the replacement transparency")
                choices[new] = min(candidates, key=lambda i: sum((a - b) ** 2 for a, b in zip(colors[i], new)))
            pixels.append(choices[new])
        mapped.putdata(pixels)
        return mapped


def tim_at(raw, at):
    if at < 0 or at + 20 > len(raw) or raw[at:at + 4] != TIM_MAGIC:
        raise ValueError("no TIM at the requested offset")
    flags, = unpack_from("<I", raw, at + 4)
    if flags not in (8, 9, 2):
        raise ValueError("unsupported TIM flags")
    depth = {8: 4, 9: 8, 2: 16}[flags]
    cursor = at + 8
    palette = ()
    if flags & 8:
        length, x, y, w, h = unpack_from("<I4H", raw, cursor)
        if (length != 12 + w * h * 2 or w * h < 1 << depth or
                x + w > 1024 or y + h > 512 or cursor + length + 12 > len(raw)):
            raise ValueError("invalid TIM palette")
        palette = tuple(value for (value,) in iter_unpack("<H", raw[cursor + 12:cursor + length]))
        cursor += length
    length, x, y, w, h = unpack_from("<I4H", raw, cursor)
    if not w or not h or length != 12 + w * h * 2 or x + w > 1024 or y + h > 512:
        raise ValueError("invalid TIM image header")
    if cursor + length > len(raw):
        raise ValueError("truncated TIM image")
    return Texture(at, cursor + 12, cursor + length, (w * 16 // depth, h), depth, palette)


def textures(raw, asset):
    if asset in {f"MOVIE/DISK{n}.LZS" for n in (1, 2, 3)} and len(raw) == 96000:
        return [Texture(0, 0, len(raw), (400, 120), 16, screen=True)]
    found = []
    cursor = 0
    while (at := raw.find(TIM_MAGIC, cursor)) >= 0:
        try:
            image = tim_at(raw, at)
        except ValueError:
            cursor = at + len(TIM_MAGIC)
        else:
            found.append(image)
            cursor = image.end
    return found
