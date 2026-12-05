from hashlib import sha256

from common.disc import Disc, image_path
from common.field import edit_text, field_text
from font.stage import native_fonts
from opening import stage as opening


BARRET_ID = 30
BARRET_JP = bytes.fromhex("ddfa7e4f1d3dfba8fb0a89aee73f708c75fa9051aede")
BARRET_KO = bytes.fromhex("dd15793d77fbc2aee4e73ffa42e4fa85a884aede")
CHAM_GLYPH = "c215371843d83b30b389db1ec6d4fe95b111d25faa9e3872926729fc907047f3"


def apply_opening_dialogue(project, number, disc, data):
    # Remake 010-MAKO1, $ev_mako1_0020_0130_blt_0, Barret's first mission address.
    path = image_path(project / "OriginalROM-JP", number)
    with path.open("rb") as stream:
        reference = Disc(stream).file("FIELD", opening.NAME)[1]
    jp_field, jp_slots = field_text(reference)
    if jp_field[jp_slots[BARRET_ID]] != BARRET_JP:
        raise ValueError(f"Disc {number}: the opening line differs from the Japanese reference")

    fields, slots = field_text(data)
    old = fields[slots[BARRET_ID]]
    if old != BARRET_KO:
        raise ValueError(f"Disc {number}: the Korean opening line differs from the reviewed base")
    widths, atlases = native_fonts(disc.file("INIT", "WINDOW.BIN")[1])
    name, _, atlas = atlases[3]
    tile = atlas.crop((36, 12, 48, 24))  # Native FC 18, 참.
    if name != "FC" or widths[672 + 0x18] != 12 or sha256(tile.tobytes()).hexdigest() != CHAM_GLYPH:
        raise ValueError(f"Disc {number}: the native glyph for 참 differs from the reviewed font")
    # Replace 입 with 참. The approved Korean reference covers the first sentence.
    revised = old.replace(b"\xFB\xC2", b"\xFC\x18", 1)
    return edit_text(data, fields, slots, {BARRET_ID: revised}, opening.NAME)
