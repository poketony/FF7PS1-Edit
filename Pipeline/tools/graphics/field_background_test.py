from hashlib import sha256
from io import BytesIO
from pathlib import Path
from struct import pack
import unittest
from unittest.mock import patch

from PIL import Image

from common.disc import Disc, image_path
from common.paths import EDITED
from graphics.field_background import Background, Tile, edit_for_disc, read_mim, read_tiles, tilemap
from graphics.stage import edits_for_disc
from graphics.workspace import images


def block(x, y, width, height, data):
    assert len(data) == width * height * 2
    return pack("<I4H", 12 + len(data), x, y, width, height) + data


def mim(*images):
    # Indices 0, 1, and 2: transparent, STP red, and STP green.
    return block(0, 480, 256, 1, pack("<3H", 0, 0x801F, 0x83E0) + bytes(506)) + b"".join(images)


class FieldBackgroundTest(unittest.TestCase):
    def test_high_tpage_and_unaligned_block_x_select_exact_texels(self):
        # x=385 is one VRAM word into TPage x=384. In 4bpp, u=4 addresses that word.
        # v=128 on TPage y=256 addresses the first row of the block at y=384.
        first = block(704, 0, 1, 1, b"\xff\xff")
        second = block(385, 384, 4, 16, b"\x21\x00" + bytes(126))
        raw = mim(first, second)
        tile = Tile(0, 0, 4, 128, 0, 0x16, 16, 0, 0)
        bg = Background(raw, [tile])
        image, _, targets = bg.render(next(iter(bg.groups)), raw, with_map=True)
        self.assertEqual(bg.unloaded_tiles, 0)
        self.assertEqual(targets[:2], [(0, 0, 0, 12 + 512 + len(first) + 12, 15),
                                       (0, 1, 0, 12 + 512 + len(first) + 12, 240)])
        self.assertEqual(image.getpixel((0, 0)), (255, 0, 0, 255))
        self.assertEqual(image.getpixel((1, 0)), (0, 255, 0, 255))

    def test_physical_address_and_later_upload_for_indexed_and_direct_tiles(self):
        for depth in (1, 2):
            with self.subTest(depth=depth):
                # Both blocks share TPage y=0. Offset x/y must select the later upload.
                first = block(65, 32, 8, 16, bytes(8 * 16 * 2))
                row = b"\x01\x00" if depth == 1 else pack("<H", 0x801F)
                second = block(65, 32, 8, 16, row + bytes(8 * 16 * 2 - 2))
                raw = mim(first, second)
                tile = Tile(0, 0, 2 if depth == 1 else 1, 32, 0, 1 | depth << 7,
                            8, 0, 0, 128)
                bg = Background(raw, [tile])
                image, _, targets = bg.render(next(iter(bg.groups)), raw, with_map=True)
                self.assertEqual(targets[0][3:], (12 + 512 + len(first) + 12,
                                                  255 if depth == 1 else 65535))
                self.assertEqual(image.getpixel((0, 0)), (255, 0, 0, 128))

    def test_partial_later_upload_is_not_treated_as_earlier_block(self):
        first = block(384, 256, 4, 16, bytes(128))
        second = block(384, 264, 4, 8, bytes(64))
        tile = Tile(0, 0, 0, 0, 0, 0x16, 16, 0, 0)
        with self.assertRaisesRegex(ValueError, "only partially fits"):
            Background(mim(first, second), [tile])

    def test_edit_round_trip_keeps_stp_label_not_abr_blending_and_checks_reference(self):
        raw = mim(block(384, 384, 4, 16, b"\x01\x00" + bytes(126)))
        for mode in range(4):
            with self.subTest(mode=mode):
                tile = Tile(0, 0, 0, 128, 0, 0x16 | mode << 5, 16, 0, 0, 128)
                bg = Background(raw, [tile])
                group = next(iter(bg.groups))
                reference = bg.render(group, raw)[0]
                self.assertEqual(reference.getpixel((0, 0)), (255, 0, 0, 128))
                changed = reference.copy()
                changed.putpixel((0, 0), (0, 255, 0, 128))

                def png(image):
                    buffer = BytesIO()
                    image.save(buffer, format="PNG")
                    return buffer.getvalue()

                files = {"base.png": png(reference), "edit.png": png(changed)}
                original_open = Image.open
                entry = {"layer": group, "source_png": "base.png", "png": "edit.png",
                         "regions": [(0, 0, 1, 1)]}
                with patch("graphics.field_background.Image.open",
                           side_effect=lambda path: original_open(BytesIO(files[path.name]))):
                    self.assertEqual(bg.apply([entry], Path.cwd()), raw[:536] + b"\x02" + raw[537:])
                    files["base.png"] = files["edit.png"]
                    with self.assertRaisesRegex(ValueError, "다시 내보낸"):
                        bg.apply([entry], Path.cwd())

    def test_equal_depth_is_lifo_but_distinct_depths_keep_their_order(self):
        raw = mim(block(384, 0, 2, 1, b"\x01\x02\x02\x00"))
        page = 6 | (1 << 7)
        front = Tile(0, 0, 0, 0, 0, page, 1, 1, 1)
        same_depth = Tile(0, 0, 1, 0, 0, page, 1, 1, 1)
        farther = Tile(0, 0, 2, 0, 0, page, 1, 1, 2)
        bg = Background(raw, (front, same_depth, farther))
        group = next(iter(bg.groups))
        self.assertEqual(bg.groups[group], [farther, same_depth, front])
        image, _, targets = bg.render(group, raw, with_map=True)
        self.assertEqual(image.getpixel((0, 0)), (255, 0, 0, 255))
        self.assertEqual(targets[0][3:], (12 + 512 + 12, 255))


class FieldBackgroundDiscTest(unittest.TestCase):
    project = Path(__file__).resolve().parents[3]

    def disc_path(self, folder, number):
        path = image_path(self.project / folder, number, required=False)
        if path is None:
            self.skipTest(f"{folder} Disc {number} is unavailable")
        return path

    def test_colne6_preview_and_import_edit_the_visible_tile(self):
        asset = "FIELD/COLNE_6.MIM"
        layer = "layer-1-param-000-state-000"
        xy = (243, 208)  # Field (83, 80), where two opaque tiles share depth 1.
        with self.disc_path("OriginalROM-JP", 2).open("rb") as stream:
            disc = Disc(stream)
            encoded = disc.file(*asset.split("/"))[1]
            layout = tilemap(disc, asset)
            model = Background(read_mim(encoded), read_tiles(layout))
            _, (x, y), targets = model.render(layer, model.raw, with_map=True)
            self.assertEqual((x + xy[0], y + xy[1]), (83, 80))

            mode, previews, unloaded = images(asset, encoded, layout)
            source = previews[f"{layer}.png"]
            self.assertEqual((mode, unloaded), ("mim", 0))
            self.assertEqual(source.getpixel(xy), (206, 123, 66, 255))
            self.assertEqual(targets[xy[1] * source.width + xy[0]][3:], (34843, 255))
            changed = source.copy()
            changed.putpixel(xy, (8, 24, 0, 255))
            entry = {"asset": asset, "base_sha256": sha256(encoded).hexdigest(),
                     "tilemap_sha256": sha256(layout).hexdigest(),
                     "layers": [{"layer": layer, "png": "edit.png", "source_png": "base.png",
                                 "regions": [(*xy, 1, 1)]}]}
            files = {}
            for name, image in (("base.png", source), ("edit.png", changed)):
                data = BytesIO()
                image.save(data, format="PNG")
                files[name] = data.getvalue()
            open_image = Image.open
            with patch("graphics.field_background.Image.open",
                       side_effect=lambda path: open_image(BytesIO(files[path.name]))):
                revised = edit_for_disc(self.project, disc, 2, entry, self.project)

            self.assertEqual(read_mim(revised),
                             model.raw[:34843] + b"\x01" + model.raw[34844:])
            self.assertEqual(images(asset, revised, layout)[1][f"{layer}.png"].getpixel(xy),
                             (8, 24, 0, 255))

    def test_las4_3_preview_still_loads_all_623_tiles(self):
        asset = "FIELD/LAS4_3.MIM"
        with self.disc_path("OriginalROM-JP", 2).open("rb") as stream:
            disc = Disc(stream)
            encoded = disc.file(*asset.split("/"))[1]
            layout = tilemap(disc, asset)
        model = Background(read_mim(encoded), read_tiles(layout))
        mode, previews, unloaded = images(asset, encoded, layout)
        self.assertEqual((mode, len(previews), unloaded), ("mim", 2, 0))
        self.assertEqual(sum(map(len, model.groups.values())), 623)

    def test_mrkt3_approved_graphics_remain_visible(self):
        asset = "FIELD/MRKT3.MIM"
        folder = self.project / "Pipeline" / EDITED / asset
        manifest = folder / "edits.json"
        if not manifest.is_file():
            self.skipTest("The approved MRKT3 edit is unavailable")
        with self.disc_path("OriginalROM", 2).open("rb") as stream:
            disc = Disc(stream)
            encoded = disc.file(*asset.split("/"))[1]
            layout = tilemap(disc, asset)
            ((directory, name, revised),) = edits_for_disc(self.project, disc, 2, manifest)
            self.assertEqual(f"{directory}/{name}", asset)
        raw, patch_raw = read_mim(encoded), read_mim(revised)
        changed_storage = sum(a != b for a, b in zip(raw, patch_raw, strict=True))
        base, patched = (images(asset, data, layout)[1] for data in (encoded, revised))
        self.assertEqual(base.keys(), patched.keys())
        changed_visible = sum(before != after for name in base
                              for before, after in zip(base[name].getdata(),
                                                       patched[name].getdata(), strict=True))
        self.assertGreater(changed_storage, 0)
        self.assertEqual(changed_visible, changed_storage)


if __name__ == "__main__":
    unittest.main()
