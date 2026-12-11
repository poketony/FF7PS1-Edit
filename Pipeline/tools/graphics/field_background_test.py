from io import BytesIO
from pathlib import Path
from struct import pack
import unittest
from unittest.mock import patch

from PIL import Image

from graphics.field_background import Background, Tile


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


if __name__ == "__main__":
    unittest.main()
