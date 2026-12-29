"""Read-only PNG editor regressions; no real PNG, ROM or release writes."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from struct import unpack_from
from unittest.mock import patch

from PIL import Image

from font import small_latin, small_png, small_resource
from font.small_resource_test import source
from font.stage import window_sections


def rejects(call, message):
    try:
        call()
    except ValueError:
        return
    raise AssertionError(message)


def image_bytes(image, **kwargs):
    stream = BytesIO()
    image.save(stream, format="PNG", **kwargs)
    stream.seek(0)
    return stream


def png_formats():
    pixels = bytes((0, 1, 15)[(x + 2 * y) % 3] for y in range(8) for x in range(8))
    assert small_png.read_png(BytesIO(small_png.png_bytes(pixels))) == pixels
    # A top-left shadow is intentionally impossible to infer from white ink.
    assert pixels[1] == 1 and pixels[8] == 15
    shadow = bytes((15,)) + bytes(63)
    assert small_png.read_png(BytesIO(small_png.png_bytes(shadow))) == shadow
    assert small_resource.with_shadow(small_resource.foreground(shadow)) != shadow
    rgba = Image.new("RGBA", (8, 8))
    rgba.putdata([small_png.COLORS[small_png.VALUES.index(value)] for value in pixels])
    assert small_png.read_png(image_bytes(rgba)) == pixels
    indexed = Image.new("P", (8, 8))
    indexed.putpalette([120, 50, 30, 255, 255, 255, 0, 0, 0] + [0] * (768 - 9))
    indexed.putdata([small_png.VALUES.index(value) for value in pixels])
    assert small_png.read_png(image_bytes(indexed, transparency=0)) == pixels
    blank = Image.new("RGBA", (8, 8), (67, 123, 90, 0))
    assert small_png.read_png(image_bytes(blank)) == bytes(64)
    for size in ((7, 8), (8, 9), (16, 16)):
        rejects(lambda: small_png.read_png(image_bytes(Image.new("RGBA", size))),
                f"wrong PNG dimensions accepted: {size}")
    for color in ((255, 255, 255, 128), (0, 0, 0, 254), (80, 80, 80, 255), (255, 0, 0, 255)):
        rejects(lambda: small_png.read_png(image_bytes(Image.new("RGBA", (8, 8), color))),
                f"unsupported PNG color accepted: {color}")
    for invalid in (bytes(63), bytes(65), bytes((2,)) + bytes(63)):
        rejects(lambda: small_png.png_bytes(invalid), "invalid pixel seed was encoded")
    not_png = BytesIO()
    Image.new("RGB", (8, 8)).save(not_png, format="BMP")
    not_png.seek(0)
    rejects(lambda: small_png.read_png(not_png), "BMP accepted as editing PNG")
    return {"rgba_and_indexed_roundtrip": True, "arbitrary_shadow_roundtrip": True,
            "invalid_inputs_rejected": 11}


def tile_offsets(section, slot):
    header = 8 + unpack_from("<I", section, 8)[0]
    return tuple(header + 12 + (128 + slot // 16 * 8 + row) * 128 + 64 + slot % 16 * 4
                 for row in range(8))


def window_edits(project, original_window):
    atlas, _ = small_latin.atlas(original_window)
    entries = [{"characters": [label], "baseline": small_latin.tile(atlas, slots[0]).hex(),
                "native_tiles": slots} for label, slots in (("J", [0x2D]), ("싸", [0x44]), ("무", [0x80, 0x81]))]
    manifest = {"version": 1, "glyphs": entries}
    j = bytes((15, 1, 0, 15, 0, 1, 15, 0)) * 8
    mu = bytes((0, 15, 1, 0, 1, 0, 15, 1)) * 8
    edits = {"J": j, "싸": bytes(64), "무": mu}
    with patch.object(small_png, "_manifest", return_value=manifest), patch.object(small_png, "changes", return_value=edits):
        altered = small_png.apply_window(project, original_window)
        assert small_png.apply_window(project, altered) == altered
    before, after = window_sections(original_window), window_sections(altered)
    assert before[1:] == after[1:], "12px font/width sections changed"
    actual, palette = small_latin.atlas(altered)
    assert palette == small_latin.atlas(original_window)[1], "small palette changed"
    for label, slots in (("J", (0x2D,)), ("싸", (0x44,)), ("무", (0x80, 0x81))):
        for slot in slots:
            assert small_latin.tile(actual, slot) == edits[label], (label, slot)
    allowed = {index for slot in (0x2D, 0x44, 0x80, 0x81)
               for first in tile_offsets(before[0], slot) for index in range(first, first + 4)}
    assert len(before[0]) == len(after[0])
    assert all(a == b or i in allowed for i, (a, b) in enumerate(zip(before[0], after[0], strict=True))), \
        "bytes outside edited native glyphs changed"
    for slot in (*range(16), 0x31, 0x32):
        assert small_latin.tile(actual, slot) == small_latin.tile(atlas, slot)
    # Returning PNG pixels to the saved baseline must restore an older built WINDOW.
    with patch.object(small_png, "_manifest", return_value=manifest), patch.object(small_png, "changes", return_value={}):
        reverted = small_png.apply_window(project, altered)
    assert window_sections(reverted) == before, "PNG revert left older built glyph pixels behind"
    for forbidden in (0x00, 0x0F, 0x31, 0x32, 0x100):
        bad = {"glyphs": [{"characters": ["J"], "baseline": j.hex(), "native_tiles": [forbidden]}]}
        with patch.object(small_png, "_manifest", return_value=bad), patch.object(small_png, "changes", return_value={}):
            rejects(lambda: small_png.apply_window(project, original_window), "UI/accent/outside tile overwrite accepted")
    bad = {"glyphs": [{"characters": [label], "baseline": pixel.hex(), "native_tiles": [0x80]}
                      for label, pixel in (("a", j), ("b", mu))]}
    with patch.object(small_png, "_manifest", return_value=bad), patch.object(small_png, "changes", return_value={}):
        rejects(lambda: small_png.apply_window(project, original_window), "conflicting shared tiles accepted")
    with patch.object(small_png, "_manifest", return_value=None), patch.object(small_png, "changes", return_value={}):
        assert small_png.apply_window(project, original_window) == original_window
    return {"native_j_and_blank_fight": True, "duplicate_mu_tiles": [128, 129],
            "png_revert_restores_previous_build": True, "native_only_changed_bytes": True,
            "ui_accents_palettes_and_12px_preserved": True}


def sheet_formats():
    baseline = bytes(64)
    glyphs = (bytes((0, 1, 15)[(x + 2 * y) % 3] for y in range(8) for x in range(8)),
              bytes((15,)) + bytes(63), bytes(64))
    source_manifest = {"version": 1, "glyphs": [
        {"file": f"legacy/{index}.png", "characters": [label], "baseline": baseline.hex(),
         "native_tiles": slots}
        for index, (label, slots) in enumerate((("J", [0x2D]), ("싸", [0x44]), ("무", [0x80, 0x81])))]}
    original_manifest = json.dumps(source_manifest, ensure_ascii=False, sort_keys=True)
    manifest, png = small_png.sheet_workspace(source_manifest, glyphs)
    assert json.dumps(source_manifest, ensure_ascii=False, sort_keys=True) == original_manifest
    assert manifest["version"] == 2 and len(manifest["glyphs"]) == len(glyphs)
    assert [entry["baseline"] for entry in manifest["glyphs"]] == [baseline.hex()] * len(glyphs)
    assert [entry["characters"] for entry in manifest["glyphs"]] == [["J"], ["싸"], ["무"]]
    assert [entry["native_tiles"] for entry in manifest["glyphs"]] == [[0x2D], [0x44], [0x80, 0x81]]
    assert small_png.read_sheet(BytesIO(png), manifest) == glyphs
    with Image.open(BytesIO(png)) as opened:
        image = opened.copy()
        assert image.mode == "P" and list(image.size) == manifest["size"]
        palette = image.getpalette()
        colors = tuple(tuple(palette[i:i + 3]) for i in range(0, 48, 3))
        assert len(set(colors)) == 16
        assert (colors[0], colors[1], colors[15]) == ((255, 0, 255), (255, 255, 255), (0, 0, 0))
    for mode in ("RGB", "RGBA"):
        assert small_png.read_sheet(image_bytes(image.convert(mode)), manifest) == glyphs
    entry = manifest["glyphs"][0]
    x, y = entry["x"], entry["y"]
    outside = image.convert("RGBA")
    outside.putpixel((0, 0), (17, 23, 45, 128))
    assert y > 0
    outside.putpixel((x, y - 1), (77, 88, 99, 23))
    assert small_png.read_sheet(image_bytes(outside), manifest) == glyphs
    for color in ((255, 255, 255, 128), (0, 0, 0, 254), (80, 80, 80, 255), (255, 0, 0, 255)):
        wrong = image.convert("RGBA")
        wrong.putpixel((x, y), color)
        rejects(lambda: small_png.read_sheet(image_bytes(wrong), manifest),
                f"invalid sheet glyph color/alpha accepted: {color}")
    for size in ((image.width - 1, image.height), (image.width, image.height + 1)):
        rejects(lambda: small_png.read_sheet(image_bytes(Image.new("RGB", size)), manifest),
                f"wrong sheet size accepted: {size}")
    wrong_index = image.copy()
    wrong_index.putpixel((x, y), 2)
    rejects(lambda: small_png.read_sheet(image_bytes(wrong_index), manifest),
            "a label-palette color inside an editable glyph was accepted")
    return {"palette_distinct_colors": 16, "indexed_rgb_rgba_roundtrips": 3,
            "migration_preserves_edited_pixels_and_original_baselines": True,
            "header_and_label_edits_ignored": True, "glyph_invalid_color_alpha_size_rejected": 7}


def initial_workspace(project):
    manifest = small_png._manifest(project)
    assert manifest and manifest["version"] == 2 and manifest["glyphs"], "migrate the PNG workspace before this regression"
    pixels = small_png.read_sheet(project / small_png.SHEET, manifest)
    assert len(pixels) == len(manifest["glyphs"])
    assert manifest["size"] == [1024, 2408]
    labels, owners, cells, expected_edits = set(), {}, set(), {}
    for index, (entry, actual) in enumerate(zip(manifest["glyphs"], pixels, strict=True)):
        baseline = bytes.fromhex(entry["baseline"])
        assert len(baseline) == len(actual) == 64 and set(baseline) <= {0, 1, 15} and set(actual) <= {0, 1, 15}
        assert not (labels & set(entry["characters"])), "one label is owned by multiple sheet cells"
        labels.update(entry["characters"])
        position = entry["x"], entry["y"]
        assert position not in cells
        cells.add(position)
        assert 0 <= position[0] <= manifest["size"][0] - 8 and 0 <= position[1] <= manifest["size"][1] - 8
        for slot in entry["native_tiles"]:
            assert slot not in owners, "a physical native tile is owned by multiple sheet cells"
            owners[slot] = index
        if actual != baseline:
            expected_edits.update(dict.fromkeys(entry["characters"], actual))
    assert small_png.changes(project) == expected_edits
    with patch.object(Path, "write_bytes", side_effect=AssertionError("initialization attempted to overwrite")), \
            patch.object(Path, "write_text", side_effect=AssertionError("initialization attempted to overwrite")):
        assert small_png.initialize(project)["existing_workspace_preserved"]
    for invalid in ("../escape.png", "/escape.png", "C:/escape.png", "nested/../../escape.png"):
        rejects(lambda: small_png._path(project, invalid), "legacy editing path escaped workspace")
    sample = manifest["glyphs"][0]
    replacement = bytearray.fromhex(sample["baseline"])
    replacement[0] = 15 if replacement[0] != 15 else 0
    replacement = bytes(replacement)
    single = {"version": 2, "size": manifest["size"], "glyphs": [sample]}
    with patch.object(small_png, "_manifest", return_value=single), \
            patch.object(Path, "is_file", return_value=True), \
            patch.object(small_png, "read_sheet", return_value=(replacement,)):
        assert small_png.changes(project) == dict.fromkeys(sample["characters"], replacement)
    with patch.object(small_png, "_manifest", return_value=single), patch.object(Path, "is_file", return_value=False):
        rejects(lambda: small_png.changes(project), "missing sheet silently passed")
    return {"sheet_glyphs": len(pixels), "distinct_labels": len(labels),
            "native_tile_ownership_unique": len(owners), "current_edited_labels_preserved": len(expected_edits),
            "existing_workspace_preserved": True}


def resource_override(project):
    built, charset, _, current_window = source(project)
    label = charset.rare[0]
    glyph = bytes((15, 1, 0, 15, 0, 0, 1, 0)) * 8
    # Read the same source/charset, changing just the one in-memory PNG result.
    from common.disc import Disc, image_path
    from font.psx_pages import dialogue_source, read_glyph_source
    with image_path(project / "OriginalROM", 1).open("rb") as stream:
        stock = Disc(stream).file("INIT", "WINDOW.BIN")[1]
    with image_path(project / "OriginalROM-JP", 1).open("rb") as stream:
        japanese = Disc(stream).file("INIT", "WINDOW.BIN")[1]
    font = read_glyph_source(dialogue_source(project / "Pipeline"))
    entry = {"file": "한글/" + label + ".png", "characters": [label],
             "baseline": built.glyphs[small_resource.NATIVE_COUNT].hex(), "native_tiles": []}
    entry.update(x=0, y=0)
    with patch.object(small_png, "_manifest", return_value={"version": 2, "size": [8, 8], "glyphs": [entry]}), \
            patch.object(Path, "is_file", return_value=True), \
            patch.object(small_png, "read_sheet", return_value=(glyph,)):
        overrides = small_png.changes(project)
        assert overrides == {label: glyph}
        assert small_png.apply_window(project, current_window) == current_window
    changed = small_resource.build(project, stock, japanese, charset, current_window, font,
                                   glyph_overrides=overrides)
    assert changed.labels == built.labels and changed.rare == built.rare
    assert changed.native_map == built.native_map and changed.rare_map == built.rare_map
    assert changed.label_ids == built.label_ids
    index = changed.glyph_index(charset.codes[label])
    assert index == small_resource.NATIVE_COUNT and changed.glyphs[index] == glyph
    record = changed.record(index)
    assert record[0] == small_resource.FLAG_RAW16 and small_resource.unpack2(record[1:]) == glyph
    assert changed.fallback(label).records == record
    for other in range(small_resource.RECORD_COUNT):
        if changed.labels[other] != label:
            start = other * small_resource.RECORD_BYTES
            assert changed.records[start:start + 17] == built.records[start:start + 17]
    return {"one_hangul_png_overrides_resource_and_fallback": True, "saved_name_ids_preserved": 2350,
            "edited_label": label, "fixed_id": index}, current_window


def verify(project):
    project = Path(project)
    guarded = (project / small_png.META, project / small_png.SHEET, project / "codex-lab/검수/작은 글꼴 번역 검수.json")
    before = {str(path): sha256(path.read_bytes()).hexdigest() for path in guarded}
    report = {"png_formats": png_formats(), "sheet_formats": sheet_formats(), "workspace": initial_workspace(project)}
    report["resource"], current_window = resource_override(project)
    report["window"] = window_edits(project, current_window)
    assert before == {str(path): sha256(path.read_bytes()).hexdigest() for path in guarded}
    report["real_png_rom_or_release_writes"] = 0
    return report


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", type=Path, default=Path(__file__).resolve().parents[3])
    print(json.dumps(verify(parser.parse_args().project), ensure_ascii=False, indent=2))
