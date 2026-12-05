import json
from hashlib import sha256
from pathlib import Path

from PIL import ImageDraw, ImageFont

from common.disc import Disc, image_path, open_base
from graphics.stage import asset_data, repackage
from graphics.textures import textures


MESSAGES = (
    ((263, 37, 83, 48), "디스크", 27),
    ((263, 85, 137, 35), "교체해 주세요", 20),
)


def generate(project, output, typeface=Path("C:/Windows/Fonts/malgunbd.ttf")):
    if output.exists():
        raise ValueError(f"choose a new output folder: {output}")
    base_path = image_path(project / "OriginalROM", 1)
    reference_path = image_path(project / "OriginalROM-JP", 1)
    planned = []
    with open_base(base_path, 1) as base_stream, reference_path.open("rb") as ref_stream:
        base, reference = Disc(base_stream), Disc(ref_stream)
        for number in (1, 2, 3):
            asset = f"MOVIE/DISK{number}.LZS"
            encoded, raw = asset_data(base, asset)
            reference_encoded, reference_raw = asset_data(reference, asset)
            if raw != reference_raw:
                raise ValueError(f"{asset}: recheck the Japanese regions against the current Korean base")
            texture, = textures(raw, asset)
            original = texture.png(raw)
            image = original.copy()
            draw = ImageDraw.Draw(image)
            for (x, y, w, h), line, size in MESSAGES:
                font = ImageFont.truetype(str(typeface), size)
                left, top, right, bottom = draw.textbbox((0, 0), line, font=font)
                if right - left > w or bottom - top > h:
                    raise ValueError(f"{asset}: the Korean prompt does not fit")
                draw.rectangle((x, y, x + w - 1, y + h - 1), fill=(0, 0, 0, 255))
                draw.text(
                    (x + (w - right + left) // 2 - left, y + (h - bottom + top) // 2 - top),
                    line, font=font, fill=(244, 244, 244, 255),
                )
            regions = [region for region, _, _ in MESSAGES]
            revised = texture.edit(raw, image, regions)
            repackage(asset, encoded, raw, revised)
            edit = {
                "asset": asset, "discs": [1, 2, 3], "reference_disc": 1,
                "source_language": "ja", "offset": 0, "regions": regions,
                "base_sha256": sha256(encoded).hexdigest(),
                "jp_sha256": sha256(reference_encoded).hexdigest(),
                "png": f"disc-{number}-kr.png",
            }
            planned.append((image, edit))
    output.mkdir(parents=True, exist_ok=False)
    for image, edit in planned:
        image.save(output / edit["png"])
    manifest = output / "edits.json"
    manifest.write_text(
        json.dumps([edit for _, edit in planned], ensure_ascii=False, indent=2) + "\n", encoding="utf-8",
    )
    return manifest
