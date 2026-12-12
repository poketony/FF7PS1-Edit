import gzip
import json
import re
from bisect import bisect_right
from collections import defaultdict
from dataclasses import dataclass
from hashlib import sha256
from io import BytesIO
from struct import error, pack, pack_into, unpack_from

from PIL import Image

from common import lzss
from common.disc import Disc, data_allocation, image_path, open_base
from graphics.honeybee import rgb
from text.ff7tools.field import MapData, Section


ASSET = re.compile(r"FIELD/[A-Z0-9_]+\.MIM")
CLEAR = (0, 0, 0, 0)
EDIT_LAYER_NOTE = "편집용 레이어 PNG입니다. 알파 128은 반투명 표시이며 PS1의 가산·감산 등 화면 합성은 재현하지 않습니다."


class UnloadedTile(ValueError):
    pass


@dataclass(frozen=True)
class Tile:
    x: int
    y: int
    u: int
    v: int
    palette: int
    page: int
    size: int
    layer: int
    z: int
    flags: int = 0
    state: int = 0

    @property
    def depth(self):
        return (self.page >> 7) & 3


def tilemap(disc, asset):
    if not ASSET.fullmatch(asset):
        raise ValueError("choose a FIELD/*.MIM asset")
    name = asset.split("/")[1].replace(".MIM", ".DAT")
    data = disc.file("FIELD", name)[1]
    try:
        return MapData(BytesIO(data)).sections[Section.TILEMAP]
    except (AssertionError, IndexError, error) as exc:
        raise ValueError(f"{name}: no valid PS1 tile map in the matching DAT") from exc


def read_tiles(data):
    if len(data) < 16:
        raise ValueError("missing PS1 field tile map header")
    base, pages, front, effects = unpack_from("<4I", data)
    if not 16 <= base <= pages <= front <= effects <= len(data):
        raise ValueError("invalid PS1 field tile map offsets")
    current_end, at = 0, 16
    page_ends, layer_ends = [], []
    while at < base:
        command, = unpack_from("<H", data, at)
        at += 2
        if command == 0x7FFF:
            layer_ends.append(current_end)
        elif at + 4 <= base:
            if command == 0x7FFE:
                if at < 22:
                    raise ValueError("texture page command has no preceding tile range")
                page_ends.append(sum(unpack_from("<2H", data, at - 6)))
            else:
                current_end = sum(unpack_from("<2H", data, at))
            at += 4
        else:
            raise ValueError("truncated background tile command")
    descriptors = [unpack_from("<H", data, at)[0] for at in range(pages, front - 1, 2)]
    if ((not descriptors and (base != pages or len(data) - effects >= 10))
            or page_ends != sorted(page_ends) or layer_ends != sorted(layer_ends)):
        raise ValueError("invalid field texture page or layer ranges")
    if (pages - base) % 8 or (effects - front) % 14 or (len(data) - effects) % 10 > 3:
        raise ValueError("truncated background tile records")

    def descriptor(tile_index):
        return descriptors[min(bisect_right(page_ends, tile_index), len(descriptors) - 1)]

    def read_tile(at, page, size, layer, z, flags=0, state=0):
        x, y, u, v, clut = unpack_from("<hhBBH", data, at)
        if abs(x) < 1024 and abs(y) < 1024:
            return Tile(x, y, u, v, (clut >> 6) & 15, page, size, layer, z, flags, state)
        return None

    total = (pages - base) // 8 + (effects - front) // 14
    tiles = [read_tile(at, descriptor(i), 16, 0, 4095)
             for i, at in enumerate(range(base, pages, 8))]
    for at in range(front, effects, 14):
        page, z, flags, state = unpack_from("<HHBB", data, at + 8)
        tiles.append(read_tile(at, page, 16, 1, z, flags, state))
    for i in range((len(data) - effects) // 10):
        at = effects + i * 10
        flags, state = unpack_from("<BB", data, at + 8)
        layer = 3 if len(layer_ends) > 3 and total + i >= layer_ends[2] else 2
        tiles.append(read_tile(at, descriptor(total + i), 32, layer, 4096, flags, state))
    return [tile for tile in tiles if tile is not None]


def read_mim(encoded):
    size, = unpack_from("<I", encoded)
    if not 0 < size <= len(encoded) - 4:
        raise ValueError("missing MIM LZSS payload")
    return bytes(lzss.decompress(encoded[4:4 + size]))


class Background:
    def __init__(self, raw, tiles):
        self.raw = raw
        end, _, _, width, count = unpack_from("<I4H", raw)
        if width != 256 or end != 12 + count * 512 or end + 12 > len(raw):
            raise ValueError("invalid MIM palette block")
        self.palettes = [unpack_from("<256H", raw, 12 + row * 512) for row in range(count)]
        self.pages = []
        for _ in range(2):
            if end + 12 > len(raw):
                break
            length, x, y, width, height = unpack_from("<I4H", raw, end)
            if not width or not height or length != 12 + width * height * 2 or end + length > len(raw):
                raise ValueError("invalid MIM image block")
            self.pages.append((end + 12, x * 2, y, width * 2, height))
            end += length
        self.groups = defaultdict(list)
        self.unloaded_tiles = 0
        # addPrim prepends each sprite to its ordering-table depth bucket.
        # Keep the depth order, but draw later records first within a bucket.
        for tile in sorted(reversed(tuple(tiles)), key=lambda tile: (tile.layer, -tile.z)):
            group = f"layer-{tile.layer}-param-{tile.flags & 127:03d}-state-{tile.state:03d}"
            try:
                self.tile_storage(tile)
            except UnloadedTile:
                self.unloaded_tiles += 1
            else:
                self.groups[group].append(tile)
        if not self.groups:
            raise ValueError("the map has no drawable background tiles")
        self.colors = {}

    def tile_storage(self, tile):
        depth = tile.depth
        if depth == 3 or (depth < 2 and tile.palette >= len(self.palettes)):
            raise ValueError("tile has an invalid pixel format or missing MIM palette")
        page_x = (tile.page & 15) * 64 * 2  # GPU TPage X is in 16-bit words; offsets here are bytes.
        y0 = ((tile.page >> 4) & 1) * 256 + tile.v
        y1 = y0 + tile.size
        bits = 4 << depth
        x0 = page_x + tile.u * bits // 8
        x1 = page_x + ((tile.u + tile.size) * bits + 7) // 8
        # The second image is uploaded last; it owns overlapping pixels.
        for start, block_x, block_y, pitch, height in reversed(self.pages):
            right, bottom = block_x + pitch, block_y + height
            if block_x <= x0 and x1 <= right and block_y <= y0 and y1 <= bottom:
                return start + (y0 - block_y) * pitch + page_x - block_x, pitch
            if x0 < right and block_x < x1 and y0 < bottom and block_y < y1:
                raise ValueError("tile only partially fits its MIM block")
        raise UnloadedTile("tile references VRAM outside the MIM blocks")

    def tile_pixels(self, tile):
        start, pitch = self.tile_storage(tile)
        depth = tile.depth
        for dy in range(tile.size):
            row = start + dy * pitch
            for dx in range(tile.size):
                u = tile.u + dx
                if depth == 0:
                    yield dx, dy, row + u // 2, 15 << (4 * (u & 1))
                else:
                    yield dx, dy, row + u * depth, 255 if depth == 1 else 65535

    def color(self, tile, value):
        depth = tile.depth
        word = value if depth == 2 else self.palettes[tile.palette][value]
        key = (word, bool(tile.flags & 128))
        if key not in self.colors:
            alpha = 0 if not word else 128 if key[1] and word & 0x8000 else 255
            self.colors[key] = (*rgb(word), alpha) if alpha else CLEAR
        return self.colors[key]

    def pixel_value(self, raw, address, mask):
        if mask == 65535:
            return unpack_from("<H", raw, address)[0]
        return (raw[address] & mask) >> (4 if mask == 240 else 0)

    def render(self, group, raw, with_map=False):
        """Render an editable texture layer; alpha 128 marks STP, not ABR compositing."""
        tiles = self.groups[group]
        left, top = min(t.x for t in tiles), min(t.y for t in tiles)
        right, bottom = max(t.x + t.size for t in tiles), max(t.y + t.size for t in tiles)
        width, height = right - left, bottom - top
        pixels = [CLEAR] * (width * height)
        targets = [None] * len(pixels) if with_map else None
        for tile_number, tile in enumerate(tiles):
            for dx, dy, at, mask in self.tile_pixels(tile):
                index = (tile.y - top + dy) * width + tile.x - left + dx
                color = self.color(tile, self.pixel_value(raw, at, mask))
                if color[3] or pixels[index] == CLEAR:
                    pixels[index] = color
                    if with_map:
                        targets[index] = (tile_number, dx, dy, at, mask)
        image = Image.new("RGBA", (width, height))
        image.putdata(pixels)
        return image, (left, top), targets

    def encode(self, tile, color):
        if tile.depth == 2:
            if color[3] not in (0, 128, 255):
                raise ValueError("use alpha 0, 128 or 255 for PS1 background pixels")
            if not color[3]:
                return 0
            word = sum(round(color[i] * 31 / 255) << (5 * i) for i in range(3))
            if color[3] == 128 or word == 0:
                word |= 0x8000
            if self.color(tile, word)[3] != color[3]:
                raise ValueError("this tile cannot encode the requested transparency")
            return word
        options = [(i, self.color(tile, i)) for i in range(16 if tile.depth == 0 else 256)]
        options = [(i, native) for i, native in options if native[3] == color[3]]
        if not options:
            raise ValueError("the native palette cannot encode the requested transparency")
        return min(options, key=lambda pair: sum((a - b) ** 2 for a, b in zip(color, pair[1])))[0]

    def apply(self, input_layers, folder):
        revised = bytearray(self.raw)
        explicit = set()
        changed = set()
        expected = {}
        colors = {}
        for item in input_layers:
            group = item["layer"]
            if group in expected:
                raise ValueError("a background layer was entered twice")
            source, _, targets = self.render(group, self.raw, with_map=True)
            width, height = source.size
            if "source_png" in item:
                reference = (folder / item["source_png"]).resolve()
                if not reference.is_relative_to(folder):
                    raise ValueError("keep the reference PNG beside the manifest")
                with Image.open(reference) as image:
                    if (image.size != source.size
                            or image.convert("RGBA").tobytes() != source.tobytes()):
                        raise ValueError(f"{group}: 원본 레이어를 새 폴더에 다시 내보낸 뒤 편집을 적용하세요")
            regions = item["regions"]
            if not regions or any(not (0 <= x < x + w <= width and 0 <= y < y + h <= height)
                                  for x, y, w, h in regions):
                raise ValueError("an approved field-graphics region is outside the layer")
            path = (folder / item["png"]).resolve()
            if not path.is_relative_to(folder):
                raise ValueError("keep the edited PNG beside the manifest")
            with Image.open(path) as image:
                if image.format != "PNG" or image.size != source.size:
                    raise ValueError("keep the layer PNG dimensions")
                edited_pixels = list(image.convert("RGBA").getdata())
            result = list(source.getdata())
            for index, after in enumerate(edited_pixels):
                if result[index] == after or result[index][3] == after[3] == 0:
                    continue
                y, x = divmod(index, width)
                pixel = targets[index]
                if pixel is None or not any(a <= x < a + w and b <= y < b + h for a, b, w, h in regions):
                    raise ValueError(f"{group}: unapproved or unmapped pixel at {x},{y}")
                tile_number, dx, dy, at, mask = pixel
                tile = self.groups[group][tile_number]
                key = (tile.depth, tile.palette, bool(tile.flags & 128), after)
                if key not in colors:
                    colors[key] = self.encode(tile, after)
                value = colors[key]
                explicit.add((group, tile_number, dx, dy))
                if mask == 65535:
                    revised[at:at + 2] = value.to_bytes(2, "little")
                    changed.update((at, at + 1))
                else:
                    revised[at] = (revised[at] & ~mask) | (value << (4 if mask == 240 else 0))
                    changed.add(at)
                result[index] = self.color(tile, value)
            expected[group] = result
        for group, tiles in self.groups.items():
            for tile_number, tile in enumerate(tiles):
                for dx, dy, at, mask in self.tile_pixels(tile):
                    if at not in changed and (mask != 65535 or at + 1 not in changed):
                        continue
                    if self.pixel_value(self.raw, at, mask) != self.pixel_value(revised, at, mask):
                        if (group, tile_number, dx, dy) not in explicit:
                            raise ValueError(f"{group}: the edit would also change a shared tile at {tile.x + dx},{tile.y + dy}")
        for group, pixels in expected.items():
            if list(self.render(group, revised)[0].getdata()) != pixels:
                raise ValueError(f"{group}: edits overlap or reveal an unapproved tile underneath")
        return bytes(revised)


def inspect(project, number, asset, output):
    with open_base(image_path(project / "OriginalROM", number), number) as stream:
        disc = Disc(stream)
        layout = tilemap(disc, asset)
        _, encoded = disc.file(*asset.split("/"))
    folder = output.resolve()
    folder.mkdir(parents=True, exist_ok=False)
    raw = read_mim(encoded)
    field = Background(raw, read_tiles(layout))
    entries = []
    for group in field.groups:
        image, origin, _ = field.render(group, raw)
        path = f"{group}.png"
        image.save(folder / path)
        entries.append({"layer": group, "png": path, "origin": origin, "size": image.size})
    manifest = {
        "asset": asset, "discs": [number], "source_language": "ja", "kind": "field_background",
        "base_sha256": sha256(encoded).hexdigest(), "tilemap_sha256": sha256(layout).hexdigest(),
    }
    reference = image_path(project / "OriginalROM-JP", number, required=False)
    if reference:
        with reference.open("rb") as stream:
            disc = Disc(stream)
            jp_layout = tilemap(disc, asset)
            _, jp_encoded = disc.file(*asset.split("/"))
        manifest["jp_sha256"] = sha256(jp_encoded).hexdigest()
        manifest["jp_tilemap_sha256"] = sha256(jp_layout).hexdigest()
        jp_raw = read_mim(jp_encoded)
        if jp_raw != raw or jp_layout != layout:
            jp_field = Background(jp_raw, read_tiles(jp_layout))
            (folder / "JP").mkdir()
            for group in jp_field.groups:
                jp_field.render(group, jp_raw)[0].save(folder / "JP" / f"{group}.png")
    report = {"layers": entries, "unloaded_tiles": field.unloaded_tiles, "note": EDIT_LAYER_NOTE}
    (folder / "layers.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    manifest["layers"] = []
    (folder / "edits.json").write_text(json.dumps([manifest], indent=2) + "\n", encoding="utf-8")
    return entries


def edit_for_disc(project, disc, number, entry, folder):
    asset = entry["asset"]
    layout = tilemap(disc, asset)
    name = asset.split("/")[1]
    lba, encoded = disc.file("FIELD", name)
    if any(other != name and start == lba for other, (start, _) in disc.directory(*disc.root["FIELD"]).items()):
        raise ValueError(f"{asset}: multiple field files share this extent")
    if sha256(encoded).hexdigest() != entry["base_sha256"] or sha256(layout).hexdigest() != entry["tilemap_sha256"]:
        raise ValueError(f"{asset}: the Korean background or tile placements changed")
    if "jp_sha256" in entry:
        reference = image_path(project / "OriginalROM-JP", number)
        with reference.open("rb") as stream:
            jp = Disc(stream)
            if (sha256(jp.file("FIELD", name)[1]).hexdigest() != entry["jp_sha256"]
                    or sha256(tilemap(jp, asset)).hexdigest() != entry["jp_tilemap_sha256"]):
                raise ValueError(f"{asset}: the Japanese background or tile placements changed")
    raw = read_mim(encoded)
    edited = Background(raw, read_tiles(layout)).apply(entry["layers"], folder)
    if edited == raw:
        return encoded
    length, = unpack_from("<I", encoded)
    packed = lzss.patch_literals_and_references(encoded[4:4 + length], edited)
    if packed is None:
        packed = lzss.compress(edited)
        if len(packed) + 4 > len(encoded):
            compact = lzss.compress_compact(edited)
            if len(compact) < len(packed):
                packed = compact
    if len(packed) + 4 > data_allocation(len(encoded)):
        raise ValueError(f"{asset}: the edited image requires more sectors than its original extent")
    result = (pack("<I", len(packed)) + packed).ljust(len(encoded), b"\0")
    if read_mim(result) != edited:
        raise ValueError(f"{asset}: the edited MIM failed its LZSS round trip")
    return result


def update_mim_lengths(overlay, changes):
    from font.field_runtime import FIELD_COUNT, FIELD_FILES, pack_overlay

    raw = bytearray(gzip.decompress(overlay[8:]))
    if len(raw) < FIELD_FILES + FIELD_COUNT * 24:
        raise ValueError("the field overlay has no complete MIM file table")
    for lba, before, after in changes:
        offsets = [FIELD_FILES + row * 24 + 8 for row in range(1, FIELD_COUNT)]
        entries = [at for at in offsets if unpack_from("<2I", raw, at) == (lba, before)]
        if len(entries) != 1 or not before < after <= data_allocation(before):
            raise ValueError(f"could not safely resize the MIM entry at LBA {lba}")
        pack_into("<I", raw, entries[0] + 4, after)
    result = overlay[:8] + pack_overlay(raw, capacity=len(overlay) - 8)
    if len(result) > len(overlay):
        raise ValueError("the updated field overlay exceeds its original allocation")
    return result.ljust(len(overlay), b"\0")
