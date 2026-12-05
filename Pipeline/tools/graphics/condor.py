import json
from hashlib import sha256
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

from common.disc import Disc, image_path, open_base
from graphics.stage import asset_data, repackage
from graphics.textures import rgb555, textures


HELP = (
    ((15, 14, 90, 16), "보고 메시지", 13),
    ((38, 33, 27, 10), "버튼", 10),
    ((44, 44, 118, 11), "보고한 유닛에 지시", 10),
    ((38, 55, 27, 10), "버튼", 10),
    ((45, 66, 132, 11), "지시 없이 유닛에 맡기기", 10),
    ((16, 80, 81, 14), "배치 메뉴", 13),
    ((38, 98, 27, 10), "버튼", 10),
    ((45, 110, 86, 10), "병사를 고용해 배치", 9),
    ((38, 120, 27, 10), "버튼", 10),
    ((44, 131, 87, 10), "배치 메뉴 닫기", 10),
    ((40, 148, 85, 10), "SELECT 버튼", 10),
    ((45, 159, 78, 10), "게임으로 돌아가기", 9),
    ((40, 171, 80, 10), "START 버튼", 10),
    ((45, 183, 124, 11), "게임 일시 정지", 10),
    ((216, 17, 70, 11), "모양일 때", 11),
    ((215, 33, 27, 10), "버튼", 10),
    ((220, 43, 74, 10), "배치 메뉴 열기", 10),
    ((215, 55, 27, 10), "버튼", 10),
    ((220, 65, 67, 10), "동작 없음", 10),
    ((192, 80, 77, 14), "아군 유닛", 13),
    ((215, 98, 27, 10), "버튼", 10),
    ((220, 109, 62, 11), "행동 지시", 10),
    ((215, 120, 27, 10), "버튼", 10),
    ((220, 130, 66, 10), "동작 없음", 10),
    ((221, 146, 26, 11), "버튼", 10),
    ((283, 146, 27, 11), "버튼", 10),
    ((220, 160, 87, 11), "게임 속도 높이기", 10),
    ((221, 175, 26, 13), "버튼", 10),
    ((283, 175, 27, 13), "버튼", 10),
    ((220, 191, 87, 10), "게임 속도 낮추기", 10),
)

REPORTS = (
    ((0, 0, 105, 12), "전투를 시작합니다.", 11),
    ((0, 16, 141, 12), "적의 공격을 저지했습니다.", 11),
    ((0, 32, 117, 12), "적이 침입했습니다.", 11),
)


def text_mask(width, height, message, size, typeface):
    mask = Image.new("L", (width, height))
    draw = ImageDraw.Draw(mask)
    font = ImageFont.truetype(str(typeface), size)
    left, top, right, bottom = draw.textbbox((0, 0), message, font=font)
    if right - left > width - 2 or bottom - top > height:
        raise ValueError(f"the Korean graphic does not fit: {message}")
    draw.text((1 - left, (height - (bottom - top)) // 2 - top), message, font=font, fill=255)
    return mask


def compose_help(source, palette, typeface):
    out = source.copy()
    rgb = [rgb555(value) for value in palette]
    brightness = [max(color) for color in rgb]
    gray = [i for i, color in enumerate(rgb) if palette[i] and len(set(color)) == 1]
    ramp = [min(gray, key=lambda i: abs(brightness[i] - value)) for value in range(256)]
    original = source.load()
    pixels = out.load()
    width, height = source.size
    for (left, top, w, h), message, size in HELP:
        mask = text_mask(w, h, message, size, typeface)
        for dy in range(h):
            for dx in range(w):
                x, y = left + dx, top + dy
                ink = mask.getpixel((dx, dy))
                color = original[x, y]
                if brightness[color] >= 74:
                    near = [
                        original[a, b]
                        for b in range(max(0, y - 3), min(height, y + 4))
                        for a in range(max(0, x - 3), min(width, x + 4))
                        if brightness[original[a, b]] < 74
                    ]
                    if near:
                        near.sort(key=brightness.__getitem__)
                        color = near[len(near) // 2]
                    else:
                        color = ramp[32]
                if ink:
                    background = brightness[color]
                    color = ramp[background + (255 - background) * ink // 255]
                pixels[x, y] = color
    return out


def compose_reports(source, palette, typeface):
    if rgb555(palette[1]) != (255, 255, 255) or not palette[15] or palette[0]:
        raise ValueError("unexpected battle report palette")
    out = source.copy()
    for (left, top, w, h), message, size in REPORTS:
        mask = text_mask(w, h, message, size, typeface).point(lambda value: 255 if value >= 100 else 0)
        box = (left, top, left + w, top + h)
        out.paste(0, box)
        out.paste(15, box, mask.filter(ImageFilter.MaxFilter(3)))
        out.paste(1, box, mask)
    return out


def generate(project, output, typeface=Path("C:/Windows/Fonts/malgunbd.ttf")):
    if output.exists():
        raise ValueError(f"choose a new output folder: {output}")
    planned = []
    path = image_path(project / "OriginalROM", 1)
    reference_path = image_path(project / "OriginalROM-JP", 1)
    with open_base(path, 1) as base_stream, reference_path.open("rb") as ref_stream:
        base, reference = Disc(base_stream), Disc(ref_stream)
        for asset, offset, name, instructions, compose in (
            ("MINI/CONDOR4.LZS", 0, "condor-help", HELP, compose_help),
            ("MINI/CONDOR3.LZS", 0x2D124, "condor-reports", REPORTS, compose_reports),
        ):
            encoded, raw = asset_data(base, asset)
            ref_encoded, ref_raw = asset_data(reference, asset)
            texture = next((t for t in textures(raw, asset) if t.offset == offset), None)
            ref = next((t for t in textures(ref_raw, asset) if t.offset == offset), None)
            if not texture or not ref or raw[texture.offset:texture.end] != ref_raw[ref.offset:ref.end]:
                raise ValueError(f"{asset}: recheck the untranslated Japanese texture")
            original = texture.png(raw)
            image = compose(original, texture.palette, typeface)
            regions = [region for region, _, _ in instructions]
            replacement = texture.edit(raw, image, regions)
            repackage(asset, encoded, raw, replacement)
            edit = {
                "asset": asset, "discs": [1, 2, 3], "reference_disc": 1,
                "source_language": "ja", "offset": offset, "regions": regions,
                "base_sha256": sha256(encoded).hexdigest(), "jp_sha256": sha256(ref_encoded).hexdigest(),
                "png": f"{name}-kr.png",
            }
            planned.append((original, image, edit, name))

    originals = output / "Reference"
    originals.mkdir(parents=True, exist_ok=False)
    for original, image, edit, name in planned:
        original.save(originals / f"{name}-jp.png")
        image.save(output / edit["png"])
    path = output / "edits.json"
    path.write_text(json.dumps([edit for _, _, edit, _ in planned], ensure_ascii=False, indent=2) + "\n",
                    encoding="utf-8")
    return path
