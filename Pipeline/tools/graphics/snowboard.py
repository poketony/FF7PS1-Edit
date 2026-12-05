import json
from hashlib import sha256
from pathlib import Path

from PIL import Image, ImageFilter

from common.disc import Disc, image_path, open_base
from graphics.condor import text_mask
from graphics.stage import asset_data, repackage
from graphics.textures import textures


ASSET = "MINI/TIM2.LZS"
SIGNS = (
    (0x2780, "course-a", (5, 33, 64, 16), "初級者用", "초급자용", (2, 3, 15), (8, 6, 5), 15),
    (0x37C0, "course-b", (5, 33, 64, 16), "中級者用", "중급자용", (12, 14, 15), (4, 11, 2), 15),
    (0x4800, "course-c", (5, 33, 64, 16), "上級者用", "상급자용", (13, 14, 15), (7, 6, 3), 15),
    (0x6880, "keep-out", (41, 37, 47, 18), "立入禁止", "출입 금지", (1, 2, 3, 4, 5, 6), (9, 11, 12), 10),
)
STAMPS = (
    (0, 0, 64, "変", ("괴물",)),
    (64, 0, 64, "神", ("신",)),
    (128, 0, 64, "驚", ("경이",)),
    (192, 0, 60, "がんばれ", ("힘내!",)),
    (256, 0, 80, "合格", ("합", "격")),
    (336, 0, 100, "前人未到", ("전인", "미답")),
    (0, 64, 64, "下", ("하",)),
    (64, 64, 64, "喝", ("분발!",)),
    (128, 64, 64, "上", ("상",)),
    (0, 128, 64, "絶", ("탁월",)),
    (64, 128, 64, "優", ("우수",)),
    (128, 128, 64, "並", ("보통",)),
    (256, 80, 80, "前人未到", ("전인", "미답")),
)


def centered_mask(width, height, message, size, typeface):
    mask = text_mask(width, height, message, size, typeface)
    left, top, right, bottom = mask.getbbox()
    glyph = mask.crop((left, top, right, bottom))
    centered = Image.new("L", (width, height))
    centered.paste(glyph, ((width - glyph.width) // 2, (height - glyph.height) // 2))
    return centered


def compose_sign(source, rectangle, message, backdrop, ink, size, typeface):
    left, top, width, height = rectangle
    mask = centered_mask(width, height, message, size, typeface)
    original = source.load()
    revised = source.copy()
    pixels = revised.load()
    for y in range(top, top + height):
        for x in range(left, left + width):
            old = original[x, y]
            if old not in backdrop:
                for delta in range(1, height + 1):
                    neighbors = [original[x, row] for row in (y - delta, y + delta)
                                 if top <= row < top + height and original[x, row] in backdrop]
                    if neighbors:
                        old = neighbors[0]
                        break
                else:
                    old = backdrop[0]
            alpha = mask.getpixel((x - left, y - top))
            pixels[x, y] = ink[min(2, (alpha - 32) // 74)] if alpha >= 32 else old
    return revised


def compose_stamps(source, typeface):
    revised = source.copy()
    pixels = revised.load()
    for left, top, edge, _, lines in STAMPS:
        mask = Image.new("L", (edge, edge))
        height_ratio = 0.68 if len(lines[0]) == 1 else 0.50
        if len(lines) > 1:
            height_ratio = 0.31
        line_height = int(edge * height_ratio)
        for row, line in enumerate(lines):
            width = int(edge * (0.82 if len(lines) == 1 else 0.60))
            size = min(line_height, (width - 2) // len(line))
            raster = centered_mask(width, line_height, line, size, typeface)
            mask.paste(raster, ((edge - width) // 2, (edge - line_height * len(lines)) // 2 + row * line_height))
        mask = mask.rotate(-32, Image.Resampling.BICUBIC)
        rim = mask.filter(ImageFilter.MaxFilter(3))
        center = (edge - 1) / 2
        for y in range(edge):
            for x in range(edge):
                if (x - center) ** 2 + (y - center) ** 2 > (center - 3.5) ** 2:
                    continue
                fill = mask.getpixel((x, y))
                border = rim.getpixel((x, y))
                pixels[left + x, top + y] = 14 if fill >= 140 else 13 if fill >= 45 else 2 if border >= 100 else 15
    return revised


def generate(project, output, typeface=Path("C:/Windows/Fonts/malgunbd.ttf")):
    if output.exists():
        raise ValueError(f"choose a new output folder: {output}")
    source = image_path(project / "OriginalROM", 1)
    reference = image_path(project / "OriginalROM-JP", 1)
    with open_base(source, 1) as source_stream, reference.open("rb") as reference_stream:
        encoded, raw = asset_data(Disc(source_stream), ASSET)
        jp, _ = asset_data(Disc(reference_stream), ASSET)
    if encoded != jp:
        raise ValueError(f"{ASSET}: recheck the untranslated Japanese textures")

    atlas = {texture.offset: texture for texture in textures(raw, ASSET)}
    revised = raw
    planned = []
    for offset, name, region, ja, ko, backdrop, ink, size in SIGNS:
        original = atlas[offset].png(raw)
        image = compose_sign(original, region, ko, backdrop, ink, size, typeface)
        planned.append((offset, name, original, image, [region], [{"ja": ja, "ko": ko}]))
    offset = 0x13EB0
    original = atlas[offset].png(raw)
    regions = [(x, y, size, size) for x, y, size, _, _ in STAMPS]
    labels = [{"ja": ja, "ko": "".join(ko)} for _, _, _, ja, ko in STAMPS]
    planned.append((offset, "result-stamps", original, compose_stamps(original, typeface), regions, labels))

    manifests = []
    for offset, name, original, image, regions, labels in planned:
        revised = atlas[offset].edit(revised, image, regions)
        manifests.append({
            "asset": ASSET, "discs": [1, 2, 3], "source_language": "ja", "offset": offset,
            "base_sha256": sha256(encoded).hexdigest(), "jp_sha256": sha256(jp).hexdigest(),
            "png": f"{name}-kr.png", "regions": regions, "labels": labels,
        })
    repackage(ASSET, encoded, raw, revised)

    originals = output / "Reference"
    originals.mkdir(parents=True, exist_ok=False)
    for _, name, original, image, _, _ in planned:
        original.save(originals / f"{name}-jp.png")
        image.save(output / f"{name}-kr.png")
    manifest = output / "edits.json"
    manifest.write_text(json.dumps(manifests, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return manifest
