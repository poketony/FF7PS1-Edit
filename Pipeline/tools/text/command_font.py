from hashlib import sha256
from struct import unpack_from

from font.stage import replace_window_sections, window_sections
from text.field_edits import KOREAN_WINDOW_SHA256


# The battle command labels use the 8-pixel atlas in WINDOW.BIN's first TIM.
# These bytes were checked against the D-ROP atlas and existing Korean commands.
GLYPHS = {
    " ": b"\x3F", "간": b"\x15", "기": b"\x71", "내": b"\x6F", "다": b"\x79",
    "싸": b"\x44", "우": b"\x68", "치": b"\x9E", "파": b"\x08", "훔": b"\xD7",
    "흉": b"\x86",
}
READING = {code: char for char, code in GLYPHS.items()}
READING.update({bytes((code,)): char for code, char in (
    (0x49, "어"), (0x5A, "마"), (0x5B, "석"), (0x67, "W"), (0x6C, "이"),
    (0x6D, "잔"), (0x77, "법"), (0x7F, "여"), (0x83, "방"), (0x84, "소"),
    (0x95, "전"), (0xA5, "하"), (0xAD, "투"), (0xD9, "템"), (0xDB, "환"),
    (0xEB, "아"),
)})


def with_fight_glyph(window, command_data):
    if sha256(window).hexdigest() != KOREAN_WINDOW_SHA256:
        raise ValueError("the original Korean small font differs")
    if any(code in entry.raw for entry in command_data for code in (0x04, 0x2D, 0x44)):
        raise ValueError("the existing command table uses the new small-font tile")
    texture = window_sections(window)[0]
    offset = 8 + unpack_from("<I", texture, 8)[0]
    if unpack_from("<I4H", texture, offset) != (32780, 960, 256, 64, 256):
        raise ValueError("the small font TIM layout differs")
    pixels = offset + 12

    def rows(code):
        x, y = 128 + (code % 16) * 8, 128 + (code // 16) * 8
        return [pixels + row * 128 + x // 2 for row in range(y, y + 8)]

    target = rows(0x44)
    if any(texture[at:at + 4] != bytes(4) for at in target):
        raise ValueError("the small-font tile is already occupied")

    # Keep the native vowel of 사 and fit two ㅅ strokes beside it.
    base = [[(value >> shift) & 15 for value in texture[at:at + 4] for shift in (0, 4)]
            for at in rows(0xEA)]
    left = (".#.#.", ".#.#.", "#.#.#", "#...#", ".....", ".....", ".....", ".....")
    ink = [[ink == "#" for ink in row] + [tone == 1 for tone in source[5:]]
           for row, source in zip(left, base, strict=True)]
    edited = bytearray(texture)
    for y, at in enumerate(target):
        row = []
        for x in range(8):
            shadow = ((x and ink[y][x - 1]) or (y and ink[y - 1][x])
                      or (x and y and ink[y - 1][x - 1]))
            row.append(1 if ink[y][x] else 15 if shadow else 0)
        edited[at:at + 4] = bytes(row[i] | (row[i + 1] << 4) for i in range(0, 8, 2))

    return replace_window_sections(window, {0: bytes(edited)})
