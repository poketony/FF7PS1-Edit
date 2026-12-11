import gzip
import json
import re
from collections import defaultdict
from contextlib import ExitStack
from dataclasses import replace
from hashlib import sha256
from pathlib import Path
from shutil import copyfile
from struct import error, pack, unpack_from

from PIL import Image

from common import lzss
from common.disc import Disc, directory_records, image_path
from common.paths import EDITED
from font.stage import native_fonts
from graphics import field_background as backgrounds
from graphics.textures import Texture, textures


GALLERY = "그래픽"
MANIFEST = "그래픽.json"
BASE = "기존 한글판"
JAPANESE = "일판"
EDITS = "수정할 PNG"
IMAGE_ERRORS = (ValueError, IndexError, KeyError, AssertionError, error)
WORLD_SLOT_SHA256 = "044d8e02aa80636c595b5d83417aa8e36f4ef83775c2f8a3928616cf674678ca"
PLACEHOLDERS = ("placeholder", "world-placeholder")


def digest(data):
    return sha256(data).hexdigest()


def assets(disc):
    root = unpack_from("<I4xI", disc.read(16, 2048), 158)
    files = {}
    for _, name, record in directory_records(disc.read(*root)):
        if record[25] & 2:
            if name == "SOUND":
                continue
            for child, extent in disc.directory(*disc.root[name]).items():
                if Path(child).suffix not in (".MOV", ".STR", ".SND", ".HTM", ".CNF"):
                    files[f"{name}/{child}"] = extent
        elif name.startswith("SLPS_"):
            files[f"ROOT/{name}"] = disc.root[name]
    return files


def source(disc, asset, extent):
    encoded = disc.read(*extent)
    layout = None
    if backgrounds.ASSET.fullmatch(asset):
        try:
            layout = bytes(backgrounds.tilemap(disc, asset))
        except ValueError as exc:
            layout = str(exc)
    return encoded, layout


def unpack_asset(encoded, asset):
    suffix = Path(asset).suffix
    if suffix in (".LZS", ".TIZ", ".TXZ", ".BSX", ".BCX", ".DAT", ".MIM"):
        size, = unpack_from("<I", encoded)
        if 0 < size <= len(encoded) - 4 and not any(encoded[4 + size:]):
            return "lzss", bytes(lzss.decompress(encoded[4:4 + size]))
        if suffix in (".LZS", ".TIZ", ".TXZ", ".MIM"):
            raise ValueError("LZSS 크기 또는 끝의 패딩이 맞지 않음")
    if encoded[8:11] == b"\x1f\x8b\x08":
        try:
            return "gzip", gzip.decompress(encoded[8:])
        except (OSError, EOFError) as exc:
            raise ValueError("GZIP 멤버를 읽을 수 없음") from exc
    return "raw", encoded


def asset_textures(asset, raw):
    screens = {**{f"MOVIE/CHANGE{i}.LZS": (400, 300) for i in range(9)}, "MOVIE/OVER.LZS": (576, 416)}
    if asset in screens:
        size = screens[asset]
        if len(raw) != size[0] * size[1] * 2:
            raise ValueError("디스크 교환·게임 오버 이미지 크기가 맞지 않음")
        return [Texture(0, 0, len(raw), size, 16, screen=True)]
    return textures(raw, asset)


def world_vram(raw):
    block, misc = unpack_from("<2I", raw, 8)
    block += 4
    if not 0 < block < len(raw) - 8:
        raise ValueError("월드맵 VRAM 블록의 위치가 올바르지 않음")
    count = raw[block + 4]
    images = {}

    def add_image(label, w, h, x, y, start):
        end = start + w * h * 2
        if not w or not h or x + w > 1024 or y + h > 512 or end > len(raw):
            raise ValueError("월드맵 VRAM 이미지 범위가 올바르지 않음")
        name = f"{label}-{x:03d}-{y:03d}.png"
        images[name] = Texture(0, start, end, (w, h), 16, screen=True).png(raw)

    for index in range(count):
        w, h, x, y, relative = unpack_from("<4HI", raw, block + 8 + 12 * index)
        add_image(f"VRAM-{index:02d}", w, h, x, y, block + relative)

    offset = misc + 4 + 0x800
    while offset + 12 <= len(raw):
        length, x, y, w, h = unpack_from("<I4H", raw, offset)
        if not length:
            break
        if length != 12 + w * h * 2 or length % 4:
            raise ValueError("월드맵의 추가 VRAM 블록을 해석할 수 없음")
        add_image(f"추가-{offset:06x}", w, h, x, y, offset + 12)
        offset += length
    return images


def mim_vram(raw):
    offset, _, _, width, count = unpack_from("<I4H", raw)
    if width != 256 or not count or offset != 12 + count * 512 or offset >= len(raw):
        raise ValueError("필드 VRAM 팔레트 헤더를 확인할 수 없음")
    palette = unpack_from("<256H", raw, 12)
    result = {}
    for index in range(2):
        if offset + 12 > len(raw):
            break
        length, _, _, words, height = unpack_from("<I4H", raw, offset)
        if length != 12 + words * height * 2 or offset + length > len(raw):
            raise ValueError("필드 VRAM 이미지 블록의 크기가 맞지 않음")
        for depth in (4, 8, 16):
            size = (words * 16 // depth, height)
            tex = Texture(0, offset + 12, offset + length, size, depth, palette if depth < 16 else (), screen=True)
            result[f"VRAM-{index + 1}-{depth}bpp.png"] = tex.png(raw)
        offset += length
    return result


def images(asset, encoded, layout):
    if layout is not None:
        if re.fullmatch(r"FIELD/WM(?:[0-9]|[1-5][0-9]|6[0-3])\.MIM", asset) and digest(encoded) == WORLD_SLOT_SHA256:
            return "world-placeholder", {}, 0
        if encoded[:len(Path(asset).stem)].lower() == Path(asset).stem.lower().encode("ascii"):
            return "placeholder", {}, 0
        raw = backgrounds.read_mim(encoded)
        if not any(raw):
            return "empty", {}, 0
        if isinstance(layout, str):
            return "mim-vram", mim_vram(raw), 0
        try:
            tiles = backgrounds.read_tiles(layout)
            if not tiles:
                return "empty", {}, 0
            field = backgrounds.Background(raw, tiles)
        except (ValueError, error):
            return "mim-vram", mim_vram(raw), 0
        return "mim", {f"{group}.png": field.render(group, raw)[0] for group in field.groups}, field.unloaded_tiles
    if asset == "INIT/WINDOW.BIN":
        _, font = native_fonts(encoded)
        return "font", {f"{name}.png": atlas for name, _, atlas in font}, 0
    codec, raw = unpack_asset(encoded, asset)
    if asset.endswith(".TXZ"):
        return "vram", world_vram(raw), 0
    result = {}
    for texture in asset_textures(asset, raw):
        prefix = f"{texture.offset:06x}"
        result[f"{prefix}.png"] = texture.png(raw)
        if texture.palette:
            count = 1 << texture.depth
            for row in range(1, len(texture.palette) // count):
                preview = replace(texture, palette=texture.palette[row * count:(row + 1) * count])
                result[f"{prefix}-팔레트{row + 1}.png"] = preview.png(raw)
    return codec, result, 0


def write_json(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def write_images(folder, values, other_folder=None, other_values=None):
    folder.mkdir(parents=True, exist_ok=True)
    for label, image in values.items():
        path = folder / label
        if path.exists():
            continue
        same = other_values.get(label) if other_values else None
        if same is image:
            copyfile(other_folder / label, path)
        else:
            image.save(path, compress_level=3)


def curated_assets(edited):
    result = {}
    for path in sorted(edited.rglob("edits.json")):
        for entry in json.loads(path.read_text(encoding="utf-8-sig")):
            location = result.setdefault(entry["asset"], set())
            location.add(path.parent.relative_to(edited).as_posix())
    if (edited / "INIT/WINDOW.BIN").is_dir():
        result["INIT/WINDOW.BIN"] = {"INIT/WINDOW.BIN"}
    return {asset: sorted(paths) for asset, paths in result.items()}


def export_group(output, asset, discs, variants, existing, selected=None):
    name = "디스크 공통" if discs == [1, 2, 3] else "Disc " + "·".join(map(str, discs))
    target = output / asset / name
    path = target / MANIFEST
    if path.is_file():
        previous = json.loads(path.read_text(encoding="utf-8"))
        if all(info["files"] or info.get("format") in PLACEHOLDERS for info in previous["variants"].values()):
            for info in previous["variants"].values():
                if info.get("format") == "mim":
                    info["message"] = backgrounds.EDIT_LAYER_NOTE
            if selected is not None:
                for info in previous["variants"].values():
                    info["files"] = [name for name in info["files"] if name in selected]
                previous["editable"] = [name for name in previous["editable"] if name in selected]
                write_json(path, previous)
            return previous
    report, pictures = {}, {}
    for label, data in variants.items():
        info = {"files": []}
        report[label] = info
        if data is None:
            info["message"] = "이 디스크에 파일 없음"
        elif isinstance(data, str):
            info["message"] = data
        else:
            encoded, layout = data
            info["sha256"] = digest(encoded)
            if isinstance(layout, bytes):
                info["tilemap_sha256"] = digest(layout)
            try:
                if label == JAPANESE and data == variants[BASE] and BASE in pictures:
                    mode, values, unloaded = report[BASE]["format"], pictures[BASE], report[BASE]["unloaded"]
                else:
                    mode, values, unloaded = images(asset, encoded, layout)
                if selected is not None:
                    values = {name: image for name, image in values.items() if name in selected}
                info.update(format=mode, files=list(values), unloaded=unloaded)
                if mode == "vram":
                    info["message"] = "VRAM 참고 이미지. 게임의 색상 팔레트와 화면 배치는 별도 해석이 필요함"
                elif mode == "mim":
                    info["message"] = backgrounds.EDIT_LAYER_NOTE
                elif mode == "mim-vram":
                    info["message"] = "배경의 화면 배치는 미해석. MIM에서 읽은 VRAM 이미지로 대조할 수 있음"
                pictures[label] = values
            except IMAGE_ERRORS as exc:
                info["message"] = str(exc) or type(exc).__name__

    base, jp = report[BASE], report[JAPANESE]
    any_images = bool(base["files"] or jp["files"])
    issue = any("message" in info for info in report.values())
    needs_decoder = Path(asset).suffix in (".MIM", ".TIM", ".TIZ", ".TXZ") and not any_images and base.get("format") != "empty"
    if not any_images and not issue and not needs_decoder and base.get("format") not in PLACEHOLDERS:
        return None
    if base.get("format") in PLACEHOLDERS:
        base["message"] = ("월드맵 공통 슬롯. 이미지는 WORLD의 TXZ에서 확인" if base["format"] == "world-placeholder"
                           else "이름만 들어 있는 자리표시자. 저장된 배경 이미지 없음")
        if jp.get("format") == base["format"]:
            jp["message"] = base["message"]
    elif needs_decoder and not issue:
        base["message"] = "그래픽 전용 형식의 전체 컬러 배치를 해석하지 못함"

    mode = base.get("format")
    editable = (asset.split("/")[0] != "ROOT" and not existing
                and mode in ("mim", "raw", "lzss") and base["files"] and jp["files"])
    edit_files = [filename for filename in base["files"] if "-팔레트" not in filename] if editable else []
    for side in (BASE, JAPANESE):
        if pictures.get(side):
            write_images(target / side, pictures[side], target / BASE,
                         pictures.get(BASE) if side == JAPANESE else None)
    if edit_files:
        (target / EDITS).mkdir(exist_ok=True)
    if not target.is_dir():
        target.mkdir(parents=True)
    first = pictures.get(BASE, {})
    other = pictures.get(JAPANESE, {})
    changed = (set(first) != set(other) or any(
        image.size != other[key].size or image.convert("RGBA").tobytes() != other[key].convert("RGBA").tobytes()
        for key, image in first.items() if key in other
    )) if any_images else False
    row = {"asset": asset, "discs": discs, "folder": target.relative_to(output).as_posix(),
           "variants": report, "changed": changed, "editable": edit_files, "existing": existing}
    write_json(path, row)
    return row


def export(project, output, only=()):
    output.mkdir(parents=True, exist_ok=True)
    wanted = set(only)
    existing = curated_assets(project / "Pipeline" / EDITED)
    selection = json.loads(Path(__file__).with_name("selection.json").read_text(encoding="utf-8"))["assets"]
    targets = wanted or (set(selection) | set(existing))
    rows, scanned = [], set()
    with ExitStack() as stack:
        discs = {label: {} for label in (BASE, JAPANESE)}
        filenames = set()
        for label, directory in ((BASE, "OriginalROM"), (JAPANESE, "OriginalROM-JP")):
            for n in (1, 2, 3):
                handle = stack.enter_context(image_path(project / directory, n).open("rb"))
                disc = Disc(handle)
                files = assets(disc)
                discs[label][n] = disc, files
                filenames.update(files)
        if missing := targets - filenames:
            raise ValueError(f"디스크에서 찾지 못한 파일: {', '.join(sorted(missing))}")
        for i, asset in enumerate(sorted(targets), 1):
            groups = defaultdict(list)
            for n in (1, 2, 3):
                pair = {}
                for label, side in discs.items():
                    disc, files = side[n]
                    try:
                        pair[label] = source(disc, asset, files[asset]) if asset in files else None
                    except IMAGE_ERRORS as exc:
                        pair[label] = str(exc) or type(exc).__name__
                if any(value is not None for value in pair.values()):
                    groups[tuple(pair.values())].append(n)
            for pair, numbers in groups.items():
                row = export_group(output, asset, numbers, dict(zip(discs, pair)), existing.get(asset, []), selection.get(asset))
                if row is not None:
                    rows.append(row)
            scanned.add(asset)
            if i % 100 == 0:
                print(f"그래픽 조사 {i}/{len(targets)} · 목록 {len(rows)}", flush=True)
    if wanted:
        old = output / "목록.json"
        if old.exists():
            rows.extend(row for row in json.loads(old.read_text(encoding="utf-8"))["assets"] if row["asset"] not in wanted)
            scanned.update(json.loads(old.read_text(encoding="utf-8"))["scanned"])
    listing = {"assets": sorted(rows, key=lambda row: (row["asset"], row["discs"])), "scanned": sorted(scanned)}
    write_json(output / "목록.json", listing)
    template = Path(__file__).with_suffix(".html").read_text(encoding="utf-8")
    (output / "그래픽 목록.html").write_text(template.replace("@@LISTING@@", json.dumps(listing, ensure_ascii=False).replace("<", "\\u003c")), encoding="utf-8")
    print(f"디스크 파일 {len(scanned)}개 조사, 그래픽·확인 항목 {len(rows)}개", flush=True)
    return listing


def changed_manifests(edit_root):
    return [folder.parent / MANIFEST for folder in sorted((edit_root / GALLERY).rglob(EDITS))
            if folder.is_dir() and any(folder.glob("*.png"))]


def edit_asset(project, disc, number, manifest):
    entry = json.loads(manifest.read_text(encoding="utf-8"))
    if number not in entry["discs"]:
        return []
    folder = manifest.resolve().parent
    pngs = sorted((folder / EDITS).glob("*.png"))
    if not pngs:
        return []
    asset = entry["asset"]
    if not entry["editable"] or entry["existing"] or any(p.name not in entry["editable"] for p in pngs):
        raise ValueError(f"{asset}: 목록에서 이 자산의 수정 가능한 PNG 파일을 확인하세요")
    directory, name = asset.split("/")
    _, encoded = disc.file(directory, name)
    base, jp = (entry["variants"][side] for side in (BASE, JAPANESE))
    if digest(encoded) != base["sha256"]:
        raise ValueError(f"{asset}: 기존 한글판의 원본 이미지가 달라졌습니다")
    with image_path(project / "OriginalROM-JP", number).open("rb") as stream:
        reference = Disc(stream)
        if digest(reference.file(directory, name)[1]) != jp["sha256"]:
            raise ValueError(f"{asset}: 일판의 원본 이미지가 달라졌습니다")
    try:
        if base["format"] == "mim":
            layers = []
            for path in pngs:
                source_path = folder / BASE / path.name
                with Image.open(source_path) as source_png:
                    layers.append({"layer": path.stem, "png": path.relative_to(folder).as_posix(),
                                   "source_png": source_path.relative_to(folder).as_posix(),
                                   "regions": [(0, 0, *source_png.size)]})
            replacement = backgrounds.edit_for_disc(project, disc, number, {
                "asset": asset, "base_sha256": base["sha256"], "tilemap_sha256": base["tilemap_sha256"],
                "jp_sha256": jp["sha256"], "jp_tilemap_sha256": jp["tilemap_sha256"], "layers": layers,
            }, folder)
        else:
            codec, raw = unpack_asset(encoded, asset)
            pictures = asset_textures(asset, raw)
            by_name = {f"{texture.offset:06x}.png": texture for texture in pictures}
            updated = raw
            for path in pngs:
                texture = by_name[path.name]
                with Image.open(path) as image:
                    if image.format != "PNG":
                        raise ValueError(f"{path.name}: PNG 형식으로 저장하세요")
                    updated = texture.edit(updated, image, [(0, 0, *texture.size)])
            replacement = repack(encoded, raw, updated, codec)
    except (ValueError, KeyError, OSError) as exc:
        raise ValueError(f"{asset} (디스크 {number}): {exc}") from exc
    return [(directory, name, replacement)] if replacement != encoded else []


def repack(encoded, original, revised, codec):
    if revised == original:
        return encoded
    if codec == "raw":
        return revised
    size, = unpack_from("<I", encoded)
    compressed = lzss.patch_literals_and_references(encoded[4:4 + size], revised)
    if compressed is None:
        compressed = lzss.compress(revised)
    if 4 + len(compressed) > len(encoded):
        compressed = lzss.compress_compact(revised)
    if 4 + len(compressed) > len(encoded) or lzss.decompress(compressed) != revised:
        raise ValueError("수정 이미지가 기존 압축 용량에 들어가지 않거나 압축 검증에 실패했습니다")
    return (pack("<I", len(compressed)) + compressed).ljust(len(encoded), b"\0")
