import gzip
from struct import pack_into, unpack_from

from font.name_runtime import GLYPH_COUNT
from font.psx_test import Program


NAMED_CHARACTER = 0x800CEA24
PARTY_CHARACTER = 0x800CEBBC
DIALOGUE_WINDOWS = 0x800828CC
SPEND_TEXT_BUDGET = 0x800CF0DC
LEGACY_NAME_BYTE_LIMIT = 6
NAME_BYTE_LIMIT = 10
NAME_GATES = (0x800CEA00, 0x800CEB98)


def name_gate_word(limit):
    # slti v0, a0, limit, in the native terminator branch's delay slot.
    return 0x28820000 | limit


def patch_name_gates(raw, overlay_address, sites):
    for site in sites:
        at = site - overlay_address
        old, = unpack_from("<I", raw, at)
        wanted = name_gate_word(NAME_BYTE_LIMIT)
        if old not in (name_gate_word(LEGACY_NAME_BYTE_LIMIT), wanted):
            raise ValueError(f"the verified name length gate at {site:#010x} changed")
        pack_into("<I", raw, at, wanted)


def copy_program(code_address, window_text=19, text_budget=22, spend=SPEND_TEXT_BUDGET,
                 byte_limit=NAME_BYTE_LIMIT):
    program = Program()
    a0, a1, a2, a3 = 4, 5, 6, 7
    name_offset, first, length, check, window, byte_count, target, next_byte = range(8, 16)
    third, ordinal = 24, 25
    v1 = 3

    # Both stock paths have already checked the terminator and the byte limit.
    # The party path supplies the same arguments in different registers.
    program.label("party_character")
    program.reg(0x21, a3, a2)
    program.reg(0x21, a2, a1)
    program.reg(0x21, a1, v1)
    program.label("named_character")
    program.imm(0x25, name_offset, a2, 0)
    program.imm(0x24, first, a1, 0)
    program.imm(0x09, length, 0, 1)
    program.imm(0x0E, check, first, 0xF8)
    program.branch(check, 0, "native_token", equal=False)
    program.imm(0x0B, check, name_offset, byte_limit - 2)
    program.branch(check, 0, "copy_glyph")
    program.imm(0x24, next_byte, a1, 1)
    program.imm(0x24, third, a1, 2)
    program.imm(0x09, ordinal, next_byte, -0x10)
    program.imm(0x0B, check, ordinal, 6)
    program.branch(check, 0, "copy_glyph")
    program.imm(0x0B, check, third, 231)
    program.branch(check, 0, "copy_glyph")
    program.shift(0, check, ordinal, 8)
    for shift in (4, 3, 0):
        program.shift(0, third, ordinal, shift)
        program.reg(0x23, check, check, third)
    program.imm(0x24, third, a1, 2)
    program.emit(0)
    program.reg(0x21, ordinal, check, third)
    program.imm(0x0B, check, ordinal, GLYPH_COUNT)
    program.branch(check, 0, "copy_glyph")
    program.imm(0x09, length, 0, 3)
    program.branch(0, 0, "copy_glyph")
    program.label("native_token")
    program.imm(0x09, check, first, -0xFA)
    program.imm(0x0B, check, check, 5)
    program.branch(check, 0, "copy_glyph")
    program.imm(0x0B, check, name_offset, byte_limit - 1)
    program.branch(check, 0, "copy_glyph")
    program.imm(0x24, next_byte, a1, 1)
    program.imm(0x0E, check, first, 0xFE)
    program.branch(check, 0, "ordinary_bank", equal=False)
    program.imm(0x0B, check, next_byte, 0xD2)
    program.branch(check, 0, "copy_glyph")
    program.branch(0, 0, "two_bytes")
    program.label("ordinary_bank")
    program.imm(0x0B, check, next_byte, 0xE7)
    program.branch(check, 0, "copy_glyph")
    program.label("two_bytes")
    program.imm(0x09, length, 0, 2)

    program.label("copy_glyph")
    program.constant(window, DIALOGUE_WINDOWS)
    program.shift(0, check, a0, 4)
    program.reg(0x21, window, window, check)
    program.imm(0x25, byte_count, window, 0x14)
    program.imm(0x25, check, window, 0x12)
    program.reg(0x21, target, window_text, byte_count)
    program.imm(0x28, first, target, 0)
    program.imm(0x09, byte_count, byte_count, 1)
    program.imm(0x09, check, check, 1)
    program.imm(0x29, check, window, 0x12)
    program.imm(0x0B, check, length, 2)
    program.branch(check, 0, "update_counts", equal=False)
    program.imm(0x28, next_byte, target, 1)
    program.imm(0x09, byte_count, byte_count, 1)
    program.imm(0x0E, check, length, 3)
    program.branch(check, 0, "update_counts", equal=False)
    program.imm(0x28, third, target, 2)
    program.imm(0x09, byte_count, byte_count, 1)
    program.label("update_counts")
    program.imm(0x29, byte_count, window, 0x14)
    program.reg(0x21, name_offset, name_offset, length)
    program.imm(0x29, name_offset, a2, 0)
    program.emit(0x08000000 | ((spend >> 2) & 0x03FFFFFF))
    program.reg(0x21, v1, a3, text_budget)

    return program.binary(code_address), {
        name: code_address + program.labels[name] * 4 for name in ("named_character", "party_character")
    }


def patch_name_copy(raw, overlay_address, code_address):
    patch_name_gates(raw, overlay_address, NAME_GATES)
    code, entries = copy_program(code_address)
    stock = bytes.fromhex("00210400 0880013c")  # Both paths start by indexing the window.
    for site, label in ((NAMED_CHARACTER, "named_character"), (PARTY_CHARACTER, "party_character")):
        offset = site - overlay_address
        if raw[offset:offset + len(stock)] != stock:
            raise ValueError("the Japanese field name copy routine changed")
        destination = entries[label]
        pack_into("<II", raw, offset, 0x08000000 | ((destination >> 2) & 0x03FFFFFF), 0)
    return code


def refresh_field_overlay(source):
    """Update only the installed name helper and its two FIELD gates."""
    from font.field_runtime import MAP_HEADER_RAM, OVERLAY_RAM, pack_overlay

    raw = bytearray(gzip.decompress(source[8:]))
    instruction, delay = unpack_from("<II", raw, PARTY_CHARACTER - OVERLAY_RAM)
    if instruction >> 26 != 2 or delay:
        raise ValueError("the released FIELD has no verified party-name jump")
    address = 0x80000000 | ((instruction & 0x03FFFFFF) << 2)
    code, entries = copy_program(address)
    start = address - OVERLAY_RAM
    if not 0 <= start < len(raw) or address + len(code) > MAP_HEADER_RAM:
        raise ValueError("the released FIELD name helper is outside its overlay")
    for site, label in ((NAMED_CHARACTER, "named_character"), (PARTY_CHARACTER, "party_character")):
        instruction, delay = unpack_from("<II", raw, site - OVERLAY_RAM)
        if (instruction, delay) != (0x08000000 | ((entries[label] >> 2) & 0x03FFFFFF), 0):
            raise ValueError("the released FIELD name-helper jump changed")
    legacy, _ = copy_program(address, byte_limit=LEGACY_NAME_BYTE_LIMIT)
    if raw[start:] not in (legacy, code):
        raise ValueError("the released FIELD name helper has unexpected code")
    new_gate = name_gate_word(NAME_BYTE_LIMIT)
    if raw[start:] == code and all(unpack_from("<I", raw, site - OVERLAY_RAM)[0] == new_gate for site in NAME_GATES):
        return source
    patch_name_gates(raw, OVERLAY_RAM, NAME_GATES)
    raw[start:] = code
    result = source[:8] + pack_overlay(raw)
    if len(result) > len(source):
        raise ValueError("the revised FIELD name gates exceed its original allocation")
    return result.ljust(len(source), b"\0")
