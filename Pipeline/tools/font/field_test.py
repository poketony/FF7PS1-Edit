import json
from struct import pack_into, unpack_from

from build import stage as build_stage
from common.disc import Disc, image_path, open_base, write_image
from common.field import field_text, pack_field
from font import field_runtime as runtime
from font.cache_probe import read_tiles
from font.psx_pages import read_glyph_source
from opening import stage as opening
from text.approved import apply_opening_dialogue


OPENING_LINE = 30
OPENING_WINDOW = bytes.fromhex("5003280014007000290040031e")  # WSIZE 3, then MES 3, 30.
OPENING_WINDOW_OFFSET = 0x4AE


def add_map_glyphs(data, font, sample):
    base, slots = field_text(data)
    expected = [bytes(base[slot]) for slot in slots]
    line = expected[OPENING_LINE]
    stock = bytes.fromhex("dd15793d77fbc2aee4e73ffa42e4fa85a884aede")
    reviewed = stock.replace(b"\xFB\xC2", b"\xFC\x18", 1)
    if expected[29] or line not in (stock, reviewed):
        raise ValueError("the opening field does not have the expected cleared credits and dialogue")
    codes, payload = runtime.glyph_records(base, font, sample)
    # The sample shares the two existing rows of the opening dialogue box.
    first, second = line[:-1].split(b"\xE7")
    first_sample = b"".join(codes[char] for char in sample[:-2])
    last_sample = b"".join(codes[char] for char in sample[-2:])
    shown = first + first_sample + b"\xE7" + second + b"\xE4" + last_sample + line[-1:]
    if len(sample) >= 2:
        at = OPENING_WINDOW_OFFSET
        if base[at:at + len(OPENING_WINDOW)] != OPENING_WINDOW:
            raise ValueError("unexpected window command for the opening dialogue")
        pack_into("<H", base, at + 6, 0x80)
    position = slots[29].start + 1
    end = position + len(shown) + 1
    if end > slots[OPENING_LINE].start or any(value != 0xFF for value in base[position:end]):
        raise ValueError("the field test line does not fit in the cleared credits string space")
    table = 28 + unpack_from("<H", base, 32)[0]
    pack_into("<H", base, table + 2 + OPENING_LINE * 2, position - table)
    base[position:end] = shown + b"\xFF"
    offset = (len(base) + 3) & ~3
    raw = base.ljust(offset, b"\0") + payload
    address = runtime.MAP_HEADER_RAM + offset
    if runtime.MAP_HEADER_RAM + len(raw) > runtime.MAP_TEXTURE_RAM:
        raise ValueError("the field glyph trailer overlaps the map texture buffer")
    result = pack_field(data, raw, opening.NAME)
    restored, restored_slots = field_text(result)
    expected[OPENING_LINE] = shown
    if restored != raw or [restored[slot] for slot in restored_slots] != expected:
        raise ValueError("the field test changed unexpected scripts or strings")
    opening.verify_output(result)
    return result, address, codes


def build(project, source, sample, output):
    if output.exists():
        raise ValueError(f"choose a new output folder: {output}")
    if not 1 <= len(sample) <= 4:
        raise ValueError("the two lines of the test dialogue can display one to four sample glyphs")
    font = read_glyph_source(source)
    path = image_path(project / "OriginalROM", 1)
    with open_base(path, 1) as stream:
        disc = Disc(stream)
        window = disc.file("INIT", "WINDOW.BIN")[1]
        lba, field = disc.file("FIELD", opening.NAME)
        opened = opening.apply(field, 1)
        if image_path(project / "OriginalROM-JP", 1, required=False):
            opened = apply_opening_dialogue(project, 1, disc, opened)
        revised, trailer, codes = add_map_glyphs(opened, font, sample)
        overlay = disc.file("FIELD", runtime.FIELD_OVERLAY)[1]
        code_size, bss = unpack_from("<2I", overlay)
        hook = runtime.OVERLAY_RAM + code_size + bss
        fields = build_stage.dialogue_files(disc, 1, False, revised)
        fields[runtime.FIELD_OVERLAY] = runtime.patch_overlay(
            overlay, {(lba, len(field)): (trailer, len(revised))}, window, variable_widths=13 in font[2],
        )
        records = build_stage.records_for_disc(disc, 1, False, [], field_payloads=fields)
        tiles = read_tiles(window, [code[1] for code in codes.values()])
    output.mkdir(parents=True, exist_ok=False)
    name = f"{build_stage.STEM}-Disc1"
    write_image(path, output / f"{name}.bin", records)
    cue = output / f"{name}.cue"
    cue.write_text(f'FILE "{name}.bin" BINARY\n  TRACK 01 MODE2/2352\n    INDEX 01 00:00:00\n',
                   encoding="utf-8", newline="\n")
    build_stage.verify({1: (path, records)}, output, check_playlist=False)
    report = {
        "map": opening.NAME, "map_lba": lba, "sample": sample, "text_id": OPENING_LINE,
        "codes": {char: code.hex(" ").upper() for char, code in codes.items()}, "sample_ram": f"{trailer:#010x}",
        "field_loop_hook_ram": f"{hook:#010x}",
        "map_texture_vram": [list(tile[:2]) for tile in tiles.values()],
    }
    (output / "field-glyph-test.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8",
    )
    return cue
