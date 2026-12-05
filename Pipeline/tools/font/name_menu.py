from struct import pack, pack_into

from font.psx_test import Program


MENU_RAM = 0x801D0000
NAME_BUFFER = 0x801D9730
DELETE = 0x801D06F8
CURSOR = 0x801D1034
DRAW_NAME = 0x801D10A4
AFTER_NAME = 0x801D10E8
DRAW_STRING = 0x80026EF0


def install_name_menu_rendering(raw):
    scan = Program()
    cursor, limit, last, current, char, width, follower = range(8, 15)
    scan.constant(cursor, NAME_BUFFER)
    scan.imm(0x09, limit, cursor, 6)
    scan.reg(0x21, last, cursor)
    scan.reg(0x21, current, cursor)
    scan.reg(0x21, 2, 0)
    scan.label("scan_name")
    scan.imm(0x24, char, current, 0)
    scan.imm(0x0D, width, 0, 0xFF)
    scan.branch(char, width, "scan_done")
    scan.imm(0x09, width, char, -0xFA)
    classify_byte = scan.words.pop()
    scan.words[-1] = classify_byte
    scan.reg(0x21, last, current)
    scan.imm(0x09, current, current, 1)
    scan.branch(current, limit, "scan_done")
    scan.imm(0x09, 2, 2, 1)
    count_glyph = scan.words.pop()
    scan.words[-1] = count_glyph  # Count one glyph, even at the byte limit.
    scan.imm(0x24, follower, current, 0)
    scan.imm(0x0B, width, width, 5)
    scan.imm(0x0B, follower, follower, 0xE7)
    scan.reg(0x24, width, width, follower)
    scan.reg(0x21, current, current, width)
    scan.branch(current, limit, "scan_name", equal=False)
    scan.label("scan_done")
    scan.imm(0x0B, width, 2, 6)
    scan.imm(0x0E, width, width, 1)
    scan.reg(0x23, 2, 2, width)  # Keep the caret on the last cell of a full name.
    scan.reg(0x08, 0, 31)
    scan.reg(0x23, 3, last, cursor)
    scan_address = DELETE + 8
    scan_code = scan.binary(scan_address)
    if scan_address + len(scan_code) > 0x801D0768:
        raise ValueError("the name scanner does not fit the old delete routine")

    draw = Program()
    draw.constant(6, NAME_BUFFER)
    draw.imm(0x0D, 4, 0, 100)
    draw.imm(0x0D, 5, 0, 52)
    draw.emit(0x0C000000 | ((DRAW_STRING >> 2) & 0x03FFFFFF))
    draw.imm(0x0D, 7, 0, 7)
    draw.emit(0x08000000 | ((AFTER_NAME >> 2) & 0x03FFFFFF), 0)
    delete_helper = DRAW_NAME + len(draw.words) * 4
    draw.reg(0x21, 15, 31)
    draw.emit(0x0C000000 | ((scan_address >> 2) & 0x03FFFFFF), 0)
    draw.imm(0x0D, char, 0, 0xFF)
    draw.reg(0x21, current, cursor, 3)
    draw.imm(0x28, char, current, 0)
    draw.reg(0x08, 0, 15)
    draw.imm(0x28, 3, cursor, 0x10)
    draw_code = draw.binary(DRAW_NAME)
    if DRAW_NAME + len(draw_code) > AFTER_NAME:
        raise ValueError("the name drawing code exceeds its original loop")

    data = bytearray(raw)
    at = DELETE - MENU_RAM
    data[at:at + 8 + len(scan_code)] = pack("<II", 0x08000000 | ((delete_helper >> 2) & 0x03FFFFFF), 0) + scan_code
    at = DRAW_NAME - MENU_RAM
    data[at:at + len(draw_code)] = draw_code
    # At the start of the underline loop, convert the byte cursor to a glyph cursor.
    pack_into("<I", data, CURSOR - MENU_RAM, 0x0C000000 | ((scan_address >> 2) & 0x03FFFFFF))
    pack_into("<III", data, 0x1044, 0x0040A021, 0x00009021, 0x02801021)
    pack_into("<I", data, 0x109C, 0x1440FFEB)  # Loop to the cached glyph cursor at 0x104C.
    return bytes(data)
