"""Native12 ink-level regression; read-only assets, actual MIPS draw and SDK."""
from collections import Counter
from hashlib import sha256
from struct import pack, unpack_from

from common.disc import Disc, PatchedDisc, image_path
from font import name_runtime, name_render, small_png, small_resource
from font.psx_pages import dialogue_source, read_glyph_source
from font.small_font_codebook import NativeSmall
from font.stage import native_fonts, window_sections
from text import field_edits, legacy_codebook

SOURCE_SHA256 = "d18088afc5c393bc3a879fd1bd97bb421c4fe5689a4f67b5bc49f941f237a2f6"
BASE, GP, SP, STOP = 0x80000000, 0x80062B94, 0x801FE000, 0x801F0000
RECORD, OT = 0x800A2000, 0x80095000


def pixels(raw):
    return bytes(value >> shift & 3 for value in raw for shift in (0, 2, 4, 6))


def verify(project):
    from unicorn import UC_HOOK_CODE
    from unicorn import mips_const as reg

    source = dialogue_source(project / "Pipeline")
    protected = [source / name for name in ("glyphs.csv", "glyphs.2bpp", "widths.bin")]
    protected += [project / small_png.META, project / small_png.SHEET]
    before = {str(path): sha256(path.read_bytes()).hexdigest() for path in protected}
    assert before[str(source / "glyphs.2bpp")] == SOURCE_SHA256
    font = read_glyph_source(source)
    chars, packed, widths = font
    with image_path(project / "OriginalROM", 1).open("rb") as stream:
        original = Disc(stream)
        stock = original.file("INIT", "WINDOW.BIN")[1]
        executable = original.file(None, "SLPS_010.57")[1]
        current = PatchedDisc(stream, (project / "빌드 결과" / "FF7-Korean-Revision-Disc1.ppf").read_bytes())
        window = current.file("INIT", "WINDOW.BIN")[1]
    with image_path(project / "OriginalROM-JP", 1).open("rb") as stream:
        japanese = Disc(stream).file("INIT", "WINDOW.BIN")[1]
    codes, _ = field_edits.native_codes(stock, japanese, font)
    charset = name_runtime.build_charset(codes, source, japanese)
    lookup = {char: index for index, char in enumerate(chars)}
    old_records = bytearray()
    expected = []
    foreground_count = shadow_count = transparent_count = 0
    for ordinal, char in enumerate(charset.rare):
        index = lookup[char]
        raw = packed[index * 36:(index + 1) * 36]
        old = pixels(raw)
        # Independent pixel reference: convert only the generated foreground.
        wanted = bytes(3 if value == 2 else value for value in old)
        actual = charset.records[ordinal * 37:(ordinal + 1) * 37]
        assert set(old) == {0, 1, 2} and set(wanted) == {0, 1, 3}
        assert pixels(actual[:36]) == wanted and actual[36] == widths[index]
        assert name_runtime.decode_rare(charset.codes[char]) == ordinal
        expected.append(wanted)
        old_records.extend(raw + bytes((widths[index],)))
        foreground_count += old.count(2)
        shadow_count += old.count(1)
        transparent_count += old.count(0)
    assert len(expected) == 1180
    assert sha256("".join(charset.rare).encode("utf-8")).hexdigest() == name_runtime.RARE_REPERTOIRE_SHA256
    old_charset = name_runtime.Charset(dict(charset.codes), charset.rare, bytes(old_records) + charset.records[len(old_records):])
    final_window = small_png.apply_window(project, window)
    overrides = small_png.changes(project)
    old_small = small_resource.build(project, stock, japanese, old_charset, final_window, font, overrides)
    new_small = small_resource.build(project, stock, japanese, charset, final_window, font, overrides)
    assert old_small.raw_data == new_small.raw_data

    labels = legacy_codebook.large_reading(stock, japanese, font,
                project / "Pipeline/원본자료/한글패치-인코딩/ff7K(PS).tbl")
    native_tiles = {}
    for bank, count, image in native_fonts(window)[1]:
        for slot in range(count):
            code = bytes((slot,)) if bank == "base" else bytes.fromhex(bank) + bytes((slot,))
            char = labels[code]
            if len(char) == 1 and "가" <= char <= "힣":
                x, y = slot % 21 * 12, slot // 21 * 12
                tile = bytes(value // 85 for value in image.crop((x, y, x + 12, y + 12)).tobytes())
                assert set(tile) == {0, 1, 3}
                native_tiles[code] = tile
    assert len(native_tiles) == 1204
    assert expected[charset.rare.index("험")] == native_tiles[bytes.fromhex("FC96")]

    # WINDOW stores eight large-font color rows, duplicated for low/upper bits.
    sections = window_sections(window)
    clut = sections[2]
    assert unpack_from("<I4H", clut, 8) == (524, 256, 496, 32, 8)
    colors = unpack_from("<256H", clut, 20)
    rgb5 = lambda word: [word & 31, word >> 5 & 31, word >> 10 & 31]
    palettes = []
    for color in range(8):
        low = [colors[color * 32 + level] for level in range(4)]
        high = [colors[color * 32 + 16 + level * 4] for level in range(4)]
        assert low == high and low[0] == 0
        assert all(colors[color * 32 + level + other * 4] == low[level]
                   for level in range(4) for other in range(4))
        assert all(colors[color * 32 + 16 + level * 4 + other] == high[level]
                   for level in range(4) for other in range(4))
        assert sum(rgb5(high[3])) > sum(rgb5(high[2])) > sum(rgb5(high[1]))
        palettes.append(high)
    assert palettes[7][2:] == [0xC210, 0xF39C]
    assert palettes[6][2:] == [0x8210, 0x839C]

    runtime = name_runtime.runtime_metadata(0x80063704)
    runtime.update(draw=0x800A4000, small_mode=True)
    draw_code, entries = name_render.build(runtime)
    tile = name_runtime.scratch_tile(window)
    native = NativeSmall(executable)
    cpu = native.cpu
    cpu.mem_write(runtime["draw"] - BASE, draw_code)
    cpu.mem_write(runtime["tile72"] - BASE, tile)
    saved = tuple(getattr(reg, "UC_MIPS_REG_" + name) for name in
                  ("S0", "S1", "S2", "S3", "S4", "S5", "S6", "S7", "FP"))
    canaries = {register: 0x13570000 + i for i, register in enumerate(saved)}
    def forbidden(*args):
        raise AssertionError("large glyph drawing attempted CD I/O")
    cpu.hook_add(UC_HOOK_CODE, forbidden, begin=0x80033EB0, end=0x80033EB0)

    def draw(record, color):
        start = name_render.BUFFER_START
        cpu.mem_write(RECORD - BASE, record)
        cpu.mem_write(start - BASE, bytes([0xCC]) * 204)
        cpu.mem_write(0x80062DA4 - BASE, pack("<I", start))
        cpu.mem_write(OT - BASE, pack("<I", 0xFFFFFF))
        cpu.mem_write(name_render.GAME_STATE - BASE, pack("<h", 1))
        cpu.mem_write(SP + 16 - BASE, pack("<II", OT, 0))
        for register, value in canaries.items():
            cpu.reg_write(register, value)
        for name, value in (("A0", 40), ("A1", 60), ("A2", 496 + color), ("A3", RECORD),
                            ("GP", GP), ("SP", SP), ("RA", STOP)):
            cpu.reg_write(getattr(reg, "UC_MIPS_REG_" + name), value)
        cpu.emu_start(entries["draw"], STOP, count=100_000)
        assert cpu.reg_read(reg.UC_MIPS_REG_PC) == STOP
        assert cpu.reg_read(reg.UC_MIPS_REG_SP) == SP and cpu.reg_read(reg.UC_MIPS_REG_GP) == GP
        assert all(cpu.reg_read(register) == value for register, value in canaries.items())
        assert cpu.reg_read(reg.UC_MIPS_REG_V0) == 40 + record[36]
        assert unpack_from("<I", cpu.mem_read(0x80062DA4 - BASE, 4))[0] == start + 204
        packet = bytes(cpu.mem_read(start - BASE, 204))
        assert packet[3] == 50
        assert unpack_from("<I", packet, 8)[0] == 0xA0000000
        assert unpack_from("<hh", packet, 100) == (40, 60)
        assert unpack_from("<H", packet, 106)[0] == ((496 + color) << 6 | 17)
        assert packet[124:196] == tile and unpack_from("<I", packet, 200)[0] == 0xE100023E
        merged = packet[20:92]
        assert all(a & 0x33 == b & 0x33 for a, b in zip(merged, tile, strict=True))
        return bytes((byte >> shift & 15) >> 2 for byte in merged for shift in (0, 4))

    draws = 0
    for ordinal, wanted in enumerate(expected):
        record = charset.records[ordinal * 37:(ordinal + 1) * 37]
        for color in range(8):
            actual = draw(record, color)
            assert actual == wanted, (ordinal, color)
            assert [palettes[color][value] for value in actual] == [palettes[color][value] for value in wanted]
            draws += 1
    examples = {}
    for char in ("험", "튜"):
        ordinal = charset.rare.index(char)
        record = charset.records[ordinal * 37:(ordinal + 1) * 37]
        original = bytes(old_records[ordinal * 37:(ordinal + 1) * 37])
        for color in (6, 7):
            before_draw, after_draw = draw(original, color), draw(record, color)
            assert all((b == 3 if a == 2 else b == a) for a, b in zip(before_draw, after_draw, strict=True))
        examples[char] = {"ordinal": ordinal, "old_levels": dict(Counter(pixels(original[:36]))),
                          "new_levels": dict(Counter(pixels(record[:36])))}
    assert {str(path): sha256(path.read_bytes()).hexdigest() for path in protected} == before
    return {"rare_glyphs": 1180, "native_hangul_reference": 1204, "mips_merge_and_draw_color_cases": draws,
            "foreground_pixels_2_to_3": foreground_count, "shadow_pixels_preserved": shadow_count,
            "transparent_pixels_preserved": transparent_count, "glyph_widths_and_saved_ordinals_preserved": True,
            "source_glyph_sha256": SOURCE_SHA256, "glyph_source_and_small_png_files_unchanged": len(protected),
            "small_bank_unchanged_sha256": sha256(new_small.raw_data).hexdigest(),
            "white_old_new_rgb5": [rgb5(palettes[7][i]) for i in (2, 3)],
            "yellow_old_new_rgb5": [rgb5(palettes[6][i]) for i in (2, 3)],
            "험_native_fc96_exact_pixels": True, "examples": examples,
            "real_sdk_no_cd_and_preserved_abi": True, "rom_or_source_writes": 0}
