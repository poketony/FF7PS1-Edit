"""Fixed-ID small-font resource checks without output files or gameplay."""
from hashlib import sha256
from struct import pack, unpack_from

from common.disc import Disc, PatchedDisc, image_path
from font import name_runtime, small_latin, small_resource as resource
from font.psx_pages import dialogue_source, read_glyph_source
from font.rasterize import ks_hangul
from font.small_font_codebook import NativeSmall, sprite_tiles
from text.field_edits import native_codes

COMMANDS = ("잔여", "싸우기", "마법", "소환", "아이템", "훔치기", "간파", "돈 던지기",
            "던지기", "변화", "필살", "조종하기", "흉내 내기", "적의 기술", "전체:", "", "",
            "강탈", "체인지", "방어", "리미트 ", "W 마법", "W 소환", "W 아이템", "전체 베기",
            "연속 베기", "거합 베기", "마구베기", "", "", "", "")


def source(project, glyph_overrides=None, native_edits=None):
    with image_path(project / "OriginalROM", 1).open("rb") as stream:
        disc = Disc(stream)
        stock_window = disc.file("INIT", "WINDOW.BIN")[1]
        executable = disc.file(None, "SLPS_010.57")[1]
        current = PatchedDisc(stream, (project / "빌드 결과" / "FF7-Korean-Revision-Disc1.ppf").read_bytes())
        current_window = current.file("INIT", "WINDOW.BIN")[1]
    with image_path(project / "OriginalROM-JP", 1).open("rb") as stream:
        japanese = Disc(stream).file("INIT", "WINDOW.BIN")[1]
    if native_edits:
        from font.stage import window_sections, replace_window_sections

        sections = window_sections(current_window)
        texture = bytearray(sections[0])
        first = 8 + unpack_from("<I", texture, 8)[0] + 12
        for slot, glyph in native_edits.items():
            assert len(glyph) == 64 and all(value in (0, 1, 15) for value in glyph)
            for row in range(8):
                at = first + (128 + slot // 16 * 8 + row) * 128 + 64 + slot % 16 * 4
                texture[at:at + 4] = bytes(glyph[row * 8 + x] | glyph[row * 8 + x + 1] << 4 for x in range(0, 8, 2))
        current_window = replace_window_sections(current_window, {0: bytes(texture)})
    font = read_glyph_source(dialogue_source(project / "Pipeline"))
    codes, _ = native_codes(stock_window, japanese, font)
    charset = name_runtime.build_charset(codes, dialogue_source(project / "Pipeline"), japanese)
    built = resource.build(project, stock_window, japanese, charset, current_window, font, glyph_overrides=glyph_overrides)
    return built, charset, small_latin.patch_menu_renderer(executable), current_window


def arbitrary_overrides(built):
    """A top-left shadow is impossible under the generated-shadow rule."""
    return {label: bytes((15,)) + glyph[1:] for index, (label, glyph) in
            enumerate(zip(built.labels, built.glyphs, strict=True))
            if built.records[index * resource.RECORD_BYTES] in (0, 3)}


def verify(project):
    built, charset, executable, window = source(project)
    data = built.raw_data
    assert unpack_from("<8I", data) == resource.HEADER_WORDS
    assert len(data) == 43008 and len(built.records) == resource.RECORD_COUNT * resource.RECORD_BYTES and built.sidecar == b""
    assert not any(data[resource.USED_BYTES:])
    codes = resource.native_codes()
    assert len(codes) == 1302 and len(set(codes)) == 1302
    assert all(resource.encoded_index(raw) == i for i, raw in enumerate(codes))
    assert built.native_map == pack("<1302H", *range(1302))
    assert built.rare_map == pack("<1180H", *range(1302, 2482))
    assert sha256("".join(built.rare).encode("utf-8")).hexdigest() == name_runtime.RARE_REPERTOIRE_SHA256
    for ordinal, char in enumerate(built.rare):
        raw = name_runtime.encode_rare(ordinal)
        assert charset.codes[char] == raw
        assert built.glyph_index(raw) == 1302 + ordinal
        assert built.labels[1302 + ordinal] == char
    for char in ks_hangul():
        assert built.labels[built.glyph_index(charset.codes[char])] == char

    native = NativeSmall(executable)
    atlas, _ = small_latin.atlas(window)
    native_values, decoded = set(), 0
    for glyph_id in range(resource.RECORD_COUNT):
        record = built.records[glyph_id * 17:(glyph_id + 1) * 17]
        flag, payload = record[0], record[1:]
        target = resource.unpack2(built.raw16[glyph_id * 16:(glyph_id + 1) * 16])
        if flag == resource.FLAG_UNSUPPORTED:
            try:
                built.record(glyph_id)
            except ValueError:
                continue
            raise AssertionError("an unsupported original label silently passed preflight")
        if flag == resource.FLAG_FOREGROUND:
            actual = resource.with_shadow(payload[:8])
            assert not any(payload[8:])
        elif flag == resource.FLAG_RAW16:
            actual = resource.unpack2(payload)
        else:
            assert flag == resource.FLAG_NATIVE and not any(payload[2:])
            value = int.from_bytes(payload[:2], "little")
            packets, _ = native.draw(value, single=True)
            tiles = sprite_tiles(packets)
            assert len(tiles) == 1 and tiles[0]["relative_y"] == 0
            actual = small_latin.tile(atlas, int(tiles[0]["physical_tile"], 16))
            native_values.add(value)
        assert actual == target, (glyph_id, built.labels[glyph_id], flag)
        decoded += 1
    assert decoded == resource.RECORD_COUNT - 4
    assert {item["label"] for item in built.metadata["unsupported_native"]} == {"쟛", "元", "봣", "깄"}
    assert {0x1F1, 0x44, 0xFF}.issubset(native_values)
    flags = built.metadata["record_flag_counts"].copy()
    for ordinal in range(name_runtime.RARE_COUNT, name_runtime.GLYPH_COUNT):
        flag = built.record(resource.NATIVE_COUNT + ordinal)[0]
        flags[str(flag)] -= 1
    assert flags == {"0": 2237, "1": 238, "2": 4, "3": 3}
    fallback = built.fallback(COMMANDS)
    assert list(fallback.ids) == sorted(set(fallback.ids))
    assert len(fallback.entries) == len(fallback.ids) * 19
    assert fallback.raw_data == pack("<H", len(fallback.ids)) + fallback.entries + built.sidecar
    for position, glyph_id in enumerate(fallback.ids):
        assert unpack_from("<H", fallback.entries, position * 19)[0] == glyph_id
        assert fallback.entries[position * 19 + 2:position * 19 + 19] == built.record(glyph_id)
    for invalid in (b"", b"\xE7", b"\xFA\xD2", b"\xFE\xD2", b"\xF8\x10\xE7", b"\xF8\x15\xE6"):
        try:
            built.glyph_index(invalid)
        except ValueError:
            pass
        else:
            raise AssertionError(f"invalid small code was accepted: {invalid.hex()}")
    for label in ("쟛", "元", "봣", "깄", "🙂"):
        try:
            built.fallback(label)
        except ValueError:
            pass
        else:
            raise AssertionError(f"unsupported character was accepted: {label}")
    edits = arbitrary_overrides(built)
    j = bytearray(small_latin.tile(atlas, small_latin.J_TILE))
    j[0] = 15
    altered, altered_charset, _, altered_window = source(project, edits, {0x2D: bytes(j), 0x44: bytes(64)})
    assert altered.rare == built.rare and altered_charset.codes == charset.codes
    assert len(altered.raw_data) == 43008 and altered.sidecar == b""
    raw_count = 0
    for index, label in enumerate(altered.labels):
        record = altered.records[index * 17:(index + 1) * 17]
        if label in edits:
            assert record[0] == 3 and resource.unpack2(record[1:]) == edits[label]
            raw_count += 1
    assert raw_count == 2240 + len(resource.RESTORED_SYMBOLS) and len(altered.glyphs) == resource.RECORD_COUNT
    for label, value, glyph in (("J", 0x1F1, bytes(j)), ("싸", 0x44, bytes(64))):
        glyph_id = altered.label_index(label)
        assert altered.record(glyph_id) == bytes((1,)) + pack("<H", value) + bytes(14)
        assert altered.glyphs[glyph_id] == glyph
    assert small_latin.tile(small_latin.atlas(altered_window)[0], 0x44) == bytes(64)
    try:
        source(project, {"J": bytes(64)})
    except ValueError as error:
        assert "WINDOW" in str(error)
    else:
        raise AssertionError("a native PNG glyph diverged from the actual WINDOW")
    return {"arbitrary_raw_glyph_roundtrips": raw_count, "edited_j_and_blank_fight_preserved": True,
            "supported_fixed_ids": decoded, "ks2350": 2350, "frozen_name_rare_ids": 1180,
            "native_single_calls": 238, "unique_native_single_codes": len(native_values),
            "real_gp_and_sdk": True, "reference_shadow_roundtrips": 2350,
            "full_bank_bytes": len(data), "command_fallback_count": len(fallback.ids),
            "command_fallback_entries_bytes": len(fallback.entries), "sidecar_bytes": len(fallback.sidecar), "direct_raw_glyphs": 3,
            "unsupported_original_labels": built.metadata["unsupported_native"],
            "raw_data_sha256": sha256(data).hexdigest(), "rom_or_translation_writes": 0}
