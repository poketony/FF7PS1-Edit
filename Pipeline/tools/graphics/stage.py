import json
from contextlib import ExitStack
from hashlib import sha256
from struct import pack, unpack_from

from PIL import Image

from common import lzss
from common.disc import Disc, image_path, open_base
from graphics import field_background, honeybee
from graphics.textures import textures
from graphics import workspace


def asset_data(disc, asset):
    parts = asset.split("/")
    if (len(parts) != 2 or not all(parts) or (parts[0] == "FIELD" and asset != honeybee.ASSET)
            or asset == "INIT/WINDOW.BIN"):
        raise ValueError("select a texture asset such as MINI/CONDOR3.LZS")
    _, encoded = disc.file(*parts)
    if asset.endswith(".LZS") or asset == honeybee.ASSET:
        size, = unpack_from("<I", encoded)
        if size > len(encoded) - 4:
            raise ValueError(f"{asset}: incomplete LZSS payload")
        raw = bytes(lzss.decompress(encoded[4:4 + size]))
    else:
        raw = encoded
    return encoded, raw


def repackage(asset, encoded, original, revised):
    if revised == original:
        return encoded
    if len(revised) != len(original):
        raise ValueError(f"{asset}: uncompressed asset size changed")
    if not (asset.endswith(".LZS") or asset == honeybee.ASSET):
        return revised
    compressed = lzss.compress(revised)
    if 4 + len(compressed) > len(encoded):
        compressed = lzss.compress_compact(revised)
    packed = pack("<I", len(compressed)) + compressed
    if len(packed) > len(encoded):
        raise ValueError(f"{asset}: new LZSS size {len(packed)} exceeds allocation {len(encoded)}")
    if lzss.decompress(compressed) != revised:
        raise ValueError(f"{asset}: LZSS round trip did not match")
    return packed.ljust(len(encoded), b"\0")


def inspect(project, number, asset, output):
    if output.exists():
        raise ValueError(f"choose a new output folder: {output}")
    variants = {
        "base": image_path(project / "OriginalROM", number),
        "jp": image_path(project / "OriginalROM-JP", number, required=False),
    }
    report = {"disc": number, "asset": asset, "variants": {}}
    output.mkdir(parents=True, exist_ok=False)
    for variant, path in variants.items():
        if path is None:
            continue
        stream = open_base(path, number) if variant == "base" else path.open("rb")
        with stream:
            encoded, raw = asset_data(Disc(stream), asset)
        entries = []
        for texture in textures(raw, asset):
            filename = f"{variant}-{texture.offset:06x}.png"
            image = texture.png(raw)
            image.save(output / filename)
            if texture.edit(raw, image, [(0, 0, *texture.size)]) != raw:
                raise ValueError(f"{asset}: PNG round trip did not match")
            entries.append({
                "offset": texture.offset,
                "depth": texture.depth,
                "size": texture.size,
                "png": filename,
                "sha256": sha256(raw[texture.offset:texture.end]).hexdigest(),
            })
        report["variants"][variant] = {
            "rom": path.name,
            "sha256": sha256(encoded).hexdigest(),
            "textures": entries,
        }
    (output / "textures.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return report


def edits_for_disc(project, disc, number, manifest):
    if manifest.name == workspace.MANIFEST:
        return workspace.edit_asset(project, disc, number, manifest)
    edits = json.loads(manifest.read_text(encoding="utf-8-sig"))
    selected = [edit for edit in edits if number in edit["discs"]]
    if not selected:
        return []
    updated = {}
    backgrounds = {}
    references = {}
    with ExitStack() as files:
        for edit in selected:
            if edit["source_language"] != "ja":
                raise ValueError("only an approved Japanese text region can be changed")
            asset = edit["asset"]
            if edit.get("kind") == "field_background":
                if asset in backgrounds or asset in updated:
                    raise ValueError(f"{asset}: multiple graphics entries target the same background")
                backgrounds[asset] = field_background.edit_for_disc(
                    project, disc, number, edit, manifest.resolve().parent,
                )
                continue
            if asset in backgrounds:
                raise ValueError(f"{asset}: multiple graphics entries target the same background")
            reference_disc = edit.get("reference_disc", number)
            if reference_disc not in references:
                path = image_path(project / "OriginalROM-JP", reference_disc)
                references[reference_disc] = Disc(files.enter_context(path.open("rb")))
            reference = references[reference_disc]
            if asset not in updated:
                base, raw = asset_data(disc, asset)
                updated[asset] = (base, raw, raw)
            base, stock, raw = updated[asset]
            jp, jp_raw = asset_data(reference, asset)
            if sha256(base).hexdigest() != edit["base_sha256"] or sha256(jp).hexdigest() != edit["jp_sha256"]:
                raise ValueError(f"{asset}: revision or source artwork changed")
            if asset == honeybee.ASSET:
                if stock != raw or stock != jp_raw:
                    raise ValueError(f"{asset}: expected untouched Japanese artwork")
                raw = honeybee.apply(disc, reference, stock, edit, manifest.resolve().parent)
                updated[asset] = base, stock, raw
                continue
            offset = edit["offset"]
            candidates = {texture.offset: texture for texture in textures(raw, asset)}
            reference_textures = {texture.offset for texture in textures(jp_raw, asset)}
            if offset not in candidates or edit.get("jp_offset", offset) not in reference_textures:
                raise ValueError(f"{asset}: expected a matching Japanese reference texture")
            origin = manifest.resolve().parent
            png = (origin / edit["png"]).resolve()
            if not png.is_relative_to(origin):
                raise ValueError(f"{png}: replacement image must be beside the edit manifest")
            with Image.open(png) as image:
                if image.format != "PNG":
                    raise ValueError(f"{png}: expected a PNG file")
                raw = candidates[offset].edit(raw, image, edit["regions"])
            updated[asset] = base, stock, raw
    return [
        (*asset.split("/"), repackage(asset, base, stock, raw))
        for asset, (base, stock, raw) in updated.items()
    ] + [(*asset.split("/"), data) for asset, data in backgrounds.items()]
