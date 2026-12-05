import argparse
import json
from hashlib import sha256
from pathlib import Path
from struct import pack, unpack_from

from PIL import Image

from common.disc import Disc, PatchedDisc, image_path
from font.psx_test import Program
from font.stage import replace_window_sections, window_sections


ASSET = ("INIT", "WINDOW.BIN")
ATLAS_SIZE = 128
# KO_CODES describes physical tiles. J is deliberately not a one-byte encoding:
# 2D is also an existing, blank composite alias used inside some native text.
J_TILE = 0x2D
J_ESCAPE = b"\xF1\xF1"
J_SENTINEL = 0x1F1
SINGLE_LETTER = 0x80027038
SINGLE_END = 0x80027300
STRING_DRAW = SINGLE_END
STRING_END = 0x800273B4
DISPATCH = 0x80027128
SINGLE_SHA256 = "7197d48b4bc26050f2329969025a7f465ba488ef7a170bea31d560ba8502c4ea"
STRING_SHA256 = "54fad610656cc4204095c9110acfbc6c384bd584557e01e9079b992c9cd7ff09"
JP_CODES = dict(zip("0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ", (*range(0x33, 0x3D), *range(0xB4, 0xCE))))
KO_CODES = {
    **{digit: JP_CODES[digit] for digit in "0123456789"},
    "A": 0xB4, "B": 0xB5, "C": 0xB6, "D": 0xB7, "E": 0xB8, "F": 0xF3,
    "G": 0x70, "H": 0xF2, "I": 0x7A, "J": J_TILE, "K": 0x4D, "L": 0x73, "M": 0x57,
    "N": 0x53, "O": 0x87, "P": 0xC3, "Q": 0x9A, "R": 0x85, "S": 0x99,
    "T": 0x91, "U": 0x4B, "V": 0x61, "W": 0x67, "X": 0x8D, "Y": 0x9D, "Z": 0xAE,
}


def atlas(window):
    texture = window_sections(window)[0]
    if texture[:8] != b"\x10\0\0\0\x08\0\0\0":
        raise ValueError("expected the first WINDOW.BIN TIM to use 4-bit indexed pixels")
    clut_size, *clut_layout = unpack_from("<I4H", texture, 8)
    header = 8 + clut_size
    if (clut_size != 524 or clut_layout != [256, 480, 16, 16]
            or unpack_from("<I4H", texture, header) != (32780, 960, 256, 64, 256)
            or len(texture) != header + 32780):
        raise ValueError("unexpected small-font TIM layout")
    pixels = header + 12
    rect = b"".join(
        texture[pixels + y * 128 + 64:pixels + (y + 1) * 128] for y in range(128, 256)
    )
    return bytes(value >> shift & 15 for value in rect for shift in (0, 4)), texture[20:header]


def tile(pixels, slot):
    x, y = (slot % 16) * 8, (slot // 16) * 8
    return b"".join(pixels[row * ATLAS_SIZE + x:row * ATLAS_SIZE + x + 8] for row in range(y, y + 8))


ESSENTIAL_SYMBOLS = {" ": 0x3F, ".": 0xB2, "+": 0xB3, "-": 0xE1, "%": 0xD3, "/": 0xD4, ":": 0xD5}


def encode_latin(text):
    """Encode newly supplied small-font Latin text, without an FF terminator."""
    codes = {char: bytes((code,)) for char, code in (KO_CODES | ESSENTIAL_SYMBOLS).items()}
    codes["J"] = J_ESCAPE
    try:
        return b"".join(codes[char] for char in text)
    except KeyError as exc:
        raise ValueError(f"unsupported small-font Latin character: {exc.args[0]}") from exc


def restore_window(window, japanese_window):
    """Copy only the missing J into an unused physical tile, preserving Hangul."""
    pixels, palettes = atlas(window)
    original, original_palettes = atlas(japanese_window)
    wanted = tile(original, JP_CODES["J"])
    if palettes != original_palettes or not any(wanted):
        raise ValueError("the Japanese small-font palette or J glyph differs")
    if tile(pixels, J_TILE) not in (bytes(64), wanted):
        raise ValueError("the reserved small-font J tile is already occupied")
    for char, code in KO_CODES.items():
        if char != "J" and tile(pixels, code) != tile(original, JP_CODES[char]):
            raise ValueError(f"the existing small-font {char} glyph differs")
    if tile(pixels, J_TILE) == wanted:
        return window
    sections = window_sections(window)
    texture, reference = bytearray(sections[0]), window_sections(japanese_window)[0]
    start = 8 + unpack_from("<I", texture, 8)[0] + 12
    for row in range(8):
        target = start + (128 + J_TILE // 16 * 8 + row) * 128 + 64 + J_TILE % 16 * 4
        source = start + (128 + JP_CODES["J"] // 16 * 8 + row) * 128 + 64 + JP_CODES["J"] % 16 * 4
        texture[target:target + 4] = reference[source:source + 4]
    result = replace_window_sections(window, {0: bytes(texture)})
    checked, checked_palettes = atlas(result)
    if checked_palettes != palettes or any(
        tile(checked, slot) != (wanted if slot == J_TILE else tile(pixels, slot))
        for slot in range(256)
    ) or window_sections(result)[1:] != sections[1:]:
        raise ValueError("restoring small-font J changed another font asset")
    return result


def string_program():
    """Use the original 180-byte routine allocation; F1 F1 consumes one cell."""
    code = Program()
    pointer, x, count, y_color = 16, 17, 18, 19
    saved = (pointer, x, count, y_color, 31)
    code.imm(0x09, 29, 29, -0x28)
    for i, register in enumerate(saved):
        code.imm(0x2B, register, 29, 0x10 + i * 4)
    code.reg(0x21, pointer, 6)
    code.reg(0x21, x, 4)
    # Only y's low half reaches the sprite. Store the color in its high half.
    code.imm(0x0C, y_color, 5, 0xFFFF)
    code.shift(0, 8, 7, 16)
    code.reg(0x25, y_color, y_color, 8)
    code.branch(pointer, 0, "done")
    code.words.pop()
    code.reg(0x21, count, 0)
    code.label("next")
    code.imm(0x24, 2, 28, 0xB8)
    code.emit(0)
    code.reg(0x2A, 2, count, 2)
    code.branch(2, 0, "done")
    code.imm(0x24, 6, pointer, 0)
    code.imm(0x0D, 2, 0, 0xFF)
    code.branch(6, 2, "done")
    code.words.pop()
    code.imm(0x0D, 2, 0, J_ESCAPE[0])
    code.branch(6, 2, "draw", equal=False)
    code.words.pop()
    code.imm(0x24, 3, pointer, 1)
    code.emit(0)  # R3000 load delay before comparing the escape's second byte.
    code.branch(3, 2, "draw", equal=False)
    code.imm(0x09, pointer, pointer, 1)
    code.imm(0x0D, 6, 0, J_SENTINEL)
    code.label("draw")
    code.imm(0x09, pointer, pointer, 1)
    code.reg(0x21, 4, x)
    code.reg(0x21, 5, y_color)
    code.emit(0x0C000000 | (SINGLE_LETTER >> 2 & 0x03FFFFFF))
    code.shift(2, 7, y_color, 16)
    code.imm(0x09, count, count, 1)
    code.branch(0, 0, "next")
    code.words.pop()
    code.imm(0x09, x, x, 8)
    code.label("done")
    for i, register in enumerate(saved):
        code.imm(0x23, register, 29, 0x10 + i * 4)
    code.imm(0x09, 29, 29, 0x28)
    code.reg(0x08, 0, 31)
    code.emit(0)
    result = code.binary(STRING_DRAW)
    if len(result) > STRING_END - STRING_DRAW:
        raise ValueError("the small-font escape decoder exceeds its original routine")
    return result.ljust(STRING_END - STRING_DRAW, b"\0")


def patch_menu_renderer(executable):
    if executable[:8] != b"PS-X EXE":
        raise ValueError("the small-font renderer requires a PS-X executable")
    load, size = unpack_from("<II", executable, 0x18)
    if not load <= SINGLE_LETTER < STRING_END <= load + size or len(executable) < size + 0x800:
        raise ValueError("the executable does not contain the expected small-font routines")
    offset = lambda address: 0x800 + address - load
    single = executable[offset(SINGLE_LETTER):offset(SINGLE_END)]
    strings = executable[offset(STRING_DRAW):offset(STRING_END)]
    # The old uppercase-only guard is redundant with the following 29..32 test.
    # Reuse it for a sentinel that can never arrive from a normal one-byte input.
    patch = pack("<5I", 0x24C2FE0F, 0x14400003, 0, 0x08009C80, 0x3403002D)
    if sha256(single).hexdigest() != SINGLE_SHA256:
        restored = bytearray(single)
        at = DISPATCH - SINGLE_LETTER
        if single[at:at + len(patch)] != patch:
            raise ValueError("the original small-font glyph renderer differs")
        restored[at:at + len(patch)] = bytes.fromhex("4c00c224 ff004230 1a00422c 3a004014 0f00c230")
        if sha256(restored).hexdigest() != SINGLE_SHA256:
            raise ValueError("the patched small-font glyph renderer differs")
    decoder = string_program()
    if sha256(strings).hexdigest() != STRING_SHA256 and strings != decoder:
        raise ValueError("the original small-font string renderer differs")
    result = bytearray(executable)
    result[offset(DISPATCH):offset(DISPATCH) + len(patch)] = patch
    result[offset(STRING_DRAW):offset(STRING_END)] = decoder
    return bytes(result)


def assess(reference, current):
    jp_pixels, jp_palettes = atlas(reference)
    ko_pixels, ko_palettes = atlas(current)
    same_palettes = jp_palettes == ko_palettes
    ko_tiles = tuple(tile(ko_pixels, i) for i in range(256))
    comparisons = {}
    for character, jp_code in JP_CODES.items():
        jp_tile = tile(jp_pixels, jp_code)
        if not any(jp_tile):
            raise ValueError(f"the Japanese {character} tile is blank")
        ko_code = KO_CODES.get(character)
        identical = [f"{slot:02X}" for slot, glyph in enumerate(ko_tiles) if glyph == jp_tile]
        if ko_code is None:
            status = "unassigned" if identical else "missing"
        else:
            status = "identical" if ko_tiles[ko_code] == jp_tile and same_palettes else "missing" if not any(ko_tiles[ko_code]) else "different"
        comparisons[character] = {
            "japanese_slot": f"{jp_code:02X}",
            "korean_slot": f"{ko_code:02X}" if ko_code is not None else None,
            "menu_encoding": encode_latin(character).hex(" ").upper(),
            "identical_korean_tiles": identical,
            "status": status,
        }
    return {
        "japanese_window_sha256": sha256(reference).hexdigest(),
        "korean_window_sha256": sha256(current).hexdigest(),
        "same_cluts": same_palettes,
        "characters": comparisons,
        "essential_symbols": {
            char: {"slot": f"{slot:02X}", "status": "identical" if same_palettes and tile(jp_pixels, slot) == ko_tiles[slot] else "different"}
            for char, slot in ESSENTIAL_SYMBOLS.items()
        },
    }


def write_atlas(path, data):
    pixels, palettes = atlas(data)
    colors = unpack_from("<16H", palettes)
    image = Image.frombytes("P", (ATLAS_SIZE, ATLAS_SIZE), pixels)
    image.putpalette(bytes((color >> shift & 31) * 255 // 31 for color in colors for shift in (0, 5, 10)))
    image.save(path, transparency=0, bits=4)
    with Image.open(path) as saved:
        if saved.tobytes() != pixels:
            raise ValueError(f"{path.name}: small-font index values changed during export")


def export(project, output, revision=None):
    reports = {}
    assets = {}
    for number in (1, 2, 3):
        with image_path(project / "OriginalROM-JP", number).open("rb") as stream:
            japanese = Disc(stream).file(*ASSET)[1]
        with image_path(project / "OriginalROM", number).open("rb") as stream:
            base = Disc(stream).file(*ASSET)[1]
            if revision is not None:
                patch = revision / f"FF7-Korean-Revision-Disc{number}.ppf"
                current = PatchedDisc(stream, patch.read_bytes()).file(*ASSET)[1]
            else:
                current = base
        reports[number] = assess(japanese, current)
        if revision is not None:
            base_pixels, _ = atlas(base)
            current_pixels, _ = atlas(current)
            reports[number]["changed_slots_vs_korean_base"] = [
                f"{slot:02X}" for slot in range(256) if tile(base_pixels, slot) != tile(current_pixels, slot)
            ]
        assets[number] = (japanese, current)

    output.mkdir(parents=True, exist_ok=False)
    previous = {}
    for number, pair in assets.items():
        for language, window in zip(("jp", "ko"), pair, strict=True):
            key = language, atlas(window)
            if key not in previous:
                filename = f"disc-{number}-{language}.png"
                write_atlas(output / filename, window)
                previous[key] = filename
            reports[number][f"{language}_atlas"] = previous[key]
    report = output / "small-latin.json"
    report.write_text(json.dumps(reports, indent=2) + "\n", encoding="utf-8")
    return report


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description="Compare the FF7 International 8×8 English font with the Japanese discs")
    cli.add_argument("--project", type=Path, default=Path(__file__).resolve().parents[3])
    cli.add_argument("--out", type=Path, required=True)
    cli.add_argument("--revision", type=Path, help="folder with all three PPFs to compare instead of the Korean base")
    args = cli.parse_args()
    try:
        print(export(args.project, args.out, args.revision))
    except (KeyError, OSError, ValueError) as error:
        cli.exit(1, f"{error}\n")
