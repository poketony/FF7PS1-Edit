"""Resident rare-name glyph hooks; normal text keeps its original renderer."""

from hashlib import sha256
from struct import pack, pack_into, unpack_from

from font.name_runtime import GLYPH_COUNT

from font.menu_test import ADD_PRIM, POLY_PTR, jal
from font.psx_test import Program, emit_merge_tile


MEASURE = 0x80026B1C
DRAW_STRING = 0x80026EF0
DIALOG = 0x8001D684
BUFFER_START = 0x80077DC8
BUFFER_MIDDLE = BUFFER_START + 12288
BUFFER_END = BUFFER_MIDDLE + 12288
GAME_STATE = 0x8009BBB0
CHOCOBO_MODE = 7
CHOCOBO_BUFFER_MIDDLE = BUFFER_START + 4096
CHOCOBO_BUFFER_END = CHOCOBO_BUFFER_MIDDLE + 4096
SAVE_BUFFER_START = 0x801D5070
SAVE_BUFFER_MIDDLE = SAVE_BUFFER_START + 0x5000
SAVE_BUFFER_END = SAVE_BUFFER_MIDDLE + 0x5000
PACKET_BYTES = 204
ANCHORS = (
    (0x800126FC, 0x80012714, "30d4103c683a364345ed7651fb51d6150628413e898e0a046c504d50682f0854"),
    (MEASURE, 0x80026C08, "2e04a7fae5f996daff0594f24e0e624b905598ab868c11b932ce0aa178850e48"),
    (DRAW_STRING, 0x80027038, "a2d89d0befcf24237725393fc58717fbf9bdbd8e1c5bfab663e21831003ff2e3"),
    (DIALOG, 0x8001DDDC, "82641d6a749da60ba4e23aec62ef9aa2e8ab9f6c1f3125a2a67438f78505d53f"),
)
HOOKS = (
    (0x80026B54, bytes.fromhex("0000829000000000"), "measure"),
    (0x80026F28, bytes.fromhex("00000392ff000234"), "menu"),
    (0x8001D72C, bytes.fromhex("06ff63240500622c"), "dialog"),
)


def jump(address):
    return 0x08000000 | (address >> 2 & 0x03FFFFFF)


def page_wrapper_program(address, room_address):
    """Queue the old 8px mode first in CPU order, then tail-call native 12px."""
    p = Program()
    sp, ra, gp = 29, 31, 28
    v0, page, a0, a1, a2, a3 = 2, 3, 4, 5, 6, 7
    ptr, byte, remaining, budget, check = range(8, 13)
    for mode in (0x1F, 0x3F, 0x7F):
        p.label(f"large_{mode:x}")
        if mode != 0x7F:
            p.branch(0, 0, "common")
            p.words[-1] = 0x34030000 | mode  # ori v1,zero,page in the delay slot
        else:
            p.imm(0x0D, page, 0, mode)
    p.label("common")
    p.imm(9, sp, sp, -40)
    for index, register in enumerate((a0, a1, a2, a3, ra)):
        p.imm(0x2B, register, sp, 16 + index * 4)
    # Every converted input is a validated FF-terminated UI string. Count bytes
    # conservatively: 32 per ordinary byte and 204 per F8 byte cover native
    # two-byte glyphs and cached three-byte glyphs without disc I/O.
    p.reg(0x21, ptr, a2)
    p.imm(0x24, remaining, gp, 0xB8)
    p.emit(0)
    p.shift(0, check, remaining, 1)
    p.reg(0x21, remaining, remaining, check)
    p.imm(9, budget, 0, 24)  # restore mode + the native optional final batch mode
    p.branch(ptr, 0, "empty")
    p.label("count")
    p.imm(0x24, byte, ptr, 0)
    p.emit(0)
    p.imm(9, check, 0, 255)
    p.branch(byte, check, "check_room")
    p.branch(remaining, 0, "empty")
    p.imm(9, budget, budget, 32)
    p.imm(9, check, 0, 0xF8)
    p.branch(byte, check, "count_next", equal=False)
    p.imm(9, budget, budget, 172)
    p.label("count_next")
    p.imm(9, ptr, ptr, 1)
    p.imm(9, remaining, remaining, -1)
    p.branch(0, 0, "count")
    p.label("check_room")
    p.reg(0x21, a0, budget)
    p.imm(9, a1, 0, 1)  # whitelisted MENU callers also own the title/save pools
    p.emit(jal(room_address), 0)
    p.branch(v0, 0, "queue", equal=False)
    p.label("empty")
    p.imm(0x2B, 0, sp, 24)  # native null-string path emits no packets
    p.branch(0, 0, "return")
    p.label("queue")
    p.reg(0x21, a0, 0)
    p.imm(9, a1, 0, 1)
    p.reg(0x21, a2, page)
    p.address(a3, "rectangle")
    p.emit(jal(0x800269E0), 0)
    p.label("return")
    for index, register in enumerate((a0, a1, a2, a3, ra)):
        p.imm(0x23, register, sp, 16 + index * 4)
    p.emit(jump(DRAW_STRING))
    p.imm(9, sp, sp, 40)
    p.data("rectangle", pack("<4H", 0, 0, 256, 256))
    binary = p.binary(address)
    return binary, {f"large_{mode:x}": address + p.labels[f"large_{mode:x}"] * 4
                    for mode in (0x1F, 0x3F, 0x7F)}


def build(runtime):
    """Return renderer bytes and hook addresses for name_runtime's reserved area."""
    address = runtime["draw"]
    if address & 3 or runtime["record_width_offset"] != 36:
        raise ValueError("unsupported resident name renderer layout")
    x, y = runtime["tile_x"], runtime["tile_y"]
    if (x, y) != (832, 388):
        raise ValueError("the rare renderer requires the isolated FE00 scratch tile")
    p = Program()
    sp, ra, gp = 29, 31, 28
    v0, v1, a0, a1, a2, a3 = 2, 3, 4, 5, 6, 7
    t0, t1, t2, t3, t4, t5 = range(8, 14)
    s0, s1, s2, s3, s4, s5 = range(16, 22)

    def load(op, target, source, offset):
        p.imm(op, target, source, offset)
        p.emit(0)  # R3000 load delay, including loads followed by a branch.

    def goto(target):
        p.emit(jump(target), 0)

    def hook_frame():
        p.imm(9, sp, sp, -32)
        p.imm(0x2B, ra, sp, 28)
        p.imm(0x2B, a0, sp, 24)

    def hook_return():
        load(0x23, ra, sp, 28)
        p.imm(9, sp, sp, 32)

    p.label("measure")
    p.imm(9, sp, sp, -24)
    p.imm(0x2B, ra, sp, 20)
    p.call("find")
    load(0x23, ra, sp, 20)
    p.imm(9, sp, sp, 24)
    p.branch(v0, 0, "measure_normal")
    p.imm(9, a0, a0, 3)
    p.imm(9, a2, a2, 1)
    goto(0x80026BE8)  # Add the returned advance once; retain the cell limit.
    p.label("measure_normal")
    load(0x24, v0, a0, 0)
    goto(0x80026B5C)

    p.label("menu")
    hook_frame()
    p.reg(0x21, a0, s0)
    p.call("find")
    p.branch(v0, 0, "menu_normal")
    p.reg(0x21, a3, v0)
    load(0x23, a0, sp, 24)
    p.shift(0, a0, a0, 16)
    p.shift(3, a0, a0, 16)
    p.shift(3, a1, s1, 16)
    p.imm(0x0C, a2, s3, 255)
    p.imm(9, a2, a2, 0x1F0)
    load(0x23, t0, gp, 0x2C0)
    p.imm(0x2B, t0, sp, 16)
    load(0x24, t0, gp, 0xB9)
    p.reg(0x2B, t0, 0, t0)
    p.shift(0, t1, t0, 11)
    p.shift(0, t0, t0, 10)
    p.reg(0x21, t0, t0, t1)
    p.imm(0x2B, t0, sp, 20)
    p.call("draw")
    p.imm(9, s0, s0, 3)
    hook_return()
    goto(0x80026F94)
    p.label("menu_normal")
    load(0x23, a0, sp, 24)
    hook_return()
    load(0x24, v1, s0, 0)
    p.imm(0x0D, v0, 0, 255)
    goto(0x80026F30)

    p.label("dialog")
    hook_frame()
    p.reg(0x21, a0, s0)
    p.call("find")
    p.branch(v0, 0, "dialog_normal")
    p.reg(0x21, s4, v0)
    p.reg(0x21, s3, v1)
    # Match native wrapping before applying the optional fixed 13px advance.
    p.shift(0, t0, s2, 16)
    p.shift(3, t0, t0, 16)
    p.reg(0x21, t0, t0, s3)
    load(0x21, t1, sp, 0x40)
    p.reg(0x2A, t2, t1, t0)
    p.branch(t2, 0, "dialog_color")
    p.imm(9, s2, 0, 8)
    load(0x25, t0, sp, 0x38)
    p.imm(9, t0, t0, 16)
    p.imm(0x29, t0, sp, 0x38)
    load(0x23, t0, gp, 0x294)
    p.imm(9, t0, t0, 1)
    p.imm(0x2B, t0, gp, 0x294)

    p.label("dialog_color")
    load(0x21, t0, gp, 0x72)
    load(0x21, t1, gp, 0x74)
    p.branch(t1, 0, "dialog_rainbow", equal=False)
    p.branch(t0, 0, "dialog_base_color")
    load(0x25, t0, gp, 0x76)
    p.shift(2, t0, t0, 2)
    p.imm(0x0C, t0, t0, 1)
    p.branch(t0, 0, "dialog_base_color", equal=False)
    load(0x21, t0, gp, 0x70)
    p.branch(t0, 0, "dialog_advance")  # Invisible blink phase still consumes one token.
    p.imm(9, s5, 0, 0x1F0)
    p.branch(0, 0, "dialog_draw")
    p.label("dialog_base_color")
    load(0x25, s5, gp, 0x70)
    p.imm(9, s5, s5, 0x1F0)
    p.branch(0, 0, "dialog_draw")
    p.label("dialog_rainbow")
    load(0x21, t0, gp, 0x76)
    load(0x25, t1, sp, 0x50)
    p.shift(3, t0, t0, 2)
    p.reg(0x23, t0, t0, t1)
    p.imm(0x0C, s5, t0, 7)
    p.imm(0x0D, s5, s5, 0x1F0)
    p.label("dialog_draw")
    p.reg(0x21, a0, s2)
    load(0x21, a1, sp, 0x38)
    p.reg(0x21, a2, s5)
    p.reg(0x21, a3, s4)
    p.constant(t0, 0x80062E54)
    load(0x23, t0, t0, 0)
    p.imm(0x2B, t0, sp, 16)
    load(0x23, t0, gp, 0x7C)
    p.reg(0x2B, t0, 0, t0)
    p.shift(0, t0, t0, 1)
    p.imm(0x2B, t0, sp, 20)
    p.call("draw")
    p.label("dialog_advance")
    load(0x23, t0, gp, 0x80)
    p.branch(t0, 0, "dialog_variable")
    p.imm(9, s3, 0, 13)
    p.label("dialog_variable")
    p.reg(0x21, s2, s2, s3)
    load(0x25, t0, gp, 0x78)
    p.imm(9, t0, t0, -1)
    p.imm(0x29, t0, gp, 0x78)
    load(0x23, t0, gp, 0x2F0)
    p.imm(9, t0, t0, 3)
    p.imm(0x2B, t0, gp, 0x2F0)
    p.imm(9, s0, s0, 3)
    hook_return()
    goto(0x8001DD6C)
    p.label("dialog_normal")
    load(0x23, a0, sp, 24)
    hook_return()
    p.imm(9, v1, a0, -0xFA)
    p.imm(0x0B, v0, v1, 5)
    goto(0x8001D734)

    # Preserve the caller's live argument/temporary registers around lookup.
    # Only v0(record or zero) and v1(advance) are results.
    p.label("find")
    registers = (a0, t0, t1, t2, t3, ra)
    # The resident lookup is a leaf using only t0..t3, v0/v1. Preserve the
    # parser/lookup clobbers; the other live native arguments remain untouched.
    p.imm(9, sp, sp, -40)
    for i, reg in enumerate(registers):
        p.imm(0x2B, reg, sp, 16 + i * 4)
    p.reg(0x21, v0, 0)
    p.reg(0x21, v1, 0)
    load(0x24, t0, a0, 0)
    p.imm(9, t1, 0, 0xF8)
    p.branch(t0, t1, "find_return", equal=False)
    load(0x24, t0, a0, 1)
    p.imm(9, t0, t0, -0x10)
    p.imm(0x0B, t1, t0, 6)
    p.branch(t1, 0, "find_return")
    load(0x24, t1, a0, 2)
    p.imm(0x0B, t2, t1, 231)
    p.branch(t2, 0, "find_return")
    p.shift(0, t2, t0, 8)
    for amount in (4, 3):
        p.shift(0, t3, t0, amount)
        p.reg(0x23, t2, t2, t3)
    p.reg(0x23, t2, t2, t0)
    p.reg(0x21, a0, t2, t1)
    p.imm(0x0B, t0, a0, GLYPH_COUNT)
    p.branch(t0, 0, "find_return")
    p.emit(jal(runtime["lookup"]), 0)
    p.label("find_return")
    for i, reg in enumerate(registers):
        load(0x23, reg, sp, 16 + i * 4)
    p.imm(9, sp, sp, 40)
    p.reg(8, 0, ra)
    p.emit(0)

    # a0=x, a1=y, a2=CLUT row, a3=record; stack16=OT, stack20=semi flag.
    # A battle caller may pass its reserved packet address in stack20 instead.
    # One packet uploads, draws, restores all 72 bytes and restores the TPage.
    p.label("draw")
    frame = 56
    saved = (s0, s1, s2, s3, s4, ra)
    p.imm(9, sp, sp, -frame)
    for i, reg in enumerate(saved):
        p.imm(0x2B, reg, sp, 24 + i * 4)
    for target, source in ((s0, a0), (s1, a1), (s2, a2), (s3, a3)):
        p.reg(0x21, target, source)
    load(0x23, t3, sp, frame + 20)
    if runtime["small_mode"]:
        p.reg(0x2A, t0, t3, 0)
        p.reg(0x21, s4, t3)
        p.branch(t0, 0, "draw_reserved", equal=False)
    p.shift(2, a0, t3, 8)
    p.imm(9, a0, a0, PACKET_BYTES)
    p.reg(0x21, a1, 0)
    p.call("packet_room")
    p.branch(v0, 0, "draw_return")
    p.reg(0x21, s4, v0)
    p.label("draw_reserved")
    p.address(t0, "packet")
    p.reg(0x21, t1, s4)
    p.imm(9, t2, 0, PACKET_BYTES // 4)
    p.label("copy_template")
    load(0x23, t3, t0, 0)
    p.imm(0x2B, t3, t1, 0)
    p.imm(9, t0, t0, 4)
    p.imm(9, t1, t1, 4)
    p.imm(9, t2, t2, -1)
    p.branch(t2, 0, "copy_template", equal=False)
    p.constant(t0, runtime["tile72"])
    p.imm(9, t1, s4, 124)
    p.imm(9, t2, 0, 18)
    p.label("copy_stock")
    load(0x23, t3, t0, 0)
    p.imm(0x2B, t3, t1, 0)
    p.imm(9, t0, t0, 4)
    p.imm(9, t1, t1, 4)
    p.imm(9, t2, t2, -1)
    p.branch(t2, 0, "copy_stock", equal=False)
    p.reg(0x21, a0, s3)
    p.constant(a1, runtime["tile72"])
    p.imm(9, a2, s4, 20)
    p.call("merge_tile")
    p.imm(0x0C, t0, s0, 0xFFFF)
    p.shift(0, t1, s1, 16)
    p.reg(0x25, t0, t0, t1)
    p.imm(0x2B, t0, s4, 100)
    p.shift(0, t0, s2, 6)
    p.imm(0x0D, t0, t0, 17)  # Upper-plane CLUT x=272.
    p.shift(0, t0, t0, 16)
    p.imm(0x0D, t0, t0, (y % 256) << 8)
    p.imm(0x2B, t0, s4, 104)
    load(0x23, t0, sp, frame + 20)
    if runtime["small_mode"]:
        p.reg(0x2A, t3, t0, 0)
    p.imm(0x0C, t0, t0, 2)
    p.shift(0, t0, t0, 24)  # Semi-transparency belongs to the GP0 opcode byte.
    p.imm(0x0F, t1, 0, 0x6500)
    p.reg(0x25, t0, t0, t1)
    p.imm(0x2B, t0, s4, 96)
    if runtime["small_mode"]:
        p.branch(t3, 0, "draw_link", equal=False)
    p.constant(t0, POLY_PTR)
    p.imm(9, t1, s4, PACKET_BYTES)
    p.imm(0x2B, t1, t0, 0)
    p.label("draw_link")
    load(0x23, a0, sp, frame + 16)
    p.reg(0x21, a1, s4)
    p.emit(jal(ADD_PRIM), 0)
    p.label("draw_return")
    load(0x24, t0, s3, 36)
    p.reg(0x21, v0, s0, t0)
    for i, reg in enumerate(saved):
        load(0x23, reg, sp, 24 + i * 4)
    p.imm(9, sp, sp, frame)
    p.reg(8, 0, ra)
    p.emit(0)

    # Leaf shared by native rare-glyph packets and protected UI strings.
    # a0=required bytes, a1=validated MENU/save caller; v0=pointer or zero.
    # v1 is deliberately preserved for the UI wrapper's restore-page argument.
    p.label("packet_room")
    p.constant(t0, POLY_PTR)
    load(0x23, v0, t0, 0)
    p.imm(0x0C, t1, v0, 3)
    p.branch(t1, 0, "room_miss", equal=False)
    p.constant(t0, BUFFER_START)
    p.reg(0x2B, t1, v0, t0)
    p.branch(t1, 0, "room_miss", equal=False)
    p.constant(t0, SAVE_BUFFER_START)
    p.reg(0x2B, t1, v0, t0)
    p.branch(t1, 0, "room_main", equal=False)
    p.branch(a1, 0, "room_save", equal=False)
    p.constant(t0, runtime["preview_range"])
    load(0x23, t1, t0, 0)
    p.branch(t1, 0, "room_miss")
    p.label("room_save")
    p.constant(t0, SAVE_BUFFER_END)
    p.constant(t2, SAVE_BUFFER_MIDDLE)
    p.branch(0, 0, "room_selected")
    p.label("room_main")
    p.constant(t0, GAME_STATE)
    load(0x21, t1, t0, 0)
    p.imm(0x0E, t1, t1, CHOCOBO_MODE)
    p.branch(t1, 0, "room_ordinary", equal=False)
    p.constant(t0, CHOCOBO_BUFFER_END)
    p.constant(t2, CHOCOBO_BUFFER_MIDDLE)
    p.branch(0, 0, "room_selected")
    p.label("room_ordinary")
    p.constant(t0, BUFFER_END)
    p.constant(t2, BUFFER_MIDDLE)
    p.label("room_selected")
    p.reg(0x2B, t1, v0, t0)
    p.branch(t1, 0, "room_miss")
    p.reg(0x2B, t1, v0, t2)
    p.branch(t1, 0, "room_bound")
    p.reg(0x21, t0, t2)
    p.label("room_bound")
    p.reg(0x21, t2, v0, a0)
    p.reg(0x2B, t1, t0, t2)
    p.branch(t1, 0, "room_miss", equal=False)
    p.reg(8, 0, ra)
    p.emit(0)
    p.label("room_miss")
    p.reg(8, 0, ra)
    p.reg(0x21, v0, 0)

    emit_merge_tile(p)
    tpage = x // 64 | (y // 256) << 4
    dest = x | y << 16
    words = (0xE1000220 | tpage, 0xA0000000, dest, 0x000C0003,
             *([0] * 18), 0x01000000, 0x65000000, 0, 0, 0x000C000C,
             0xA0000000, dest, 0x000C0003, *([0] * 18), 0x01000000, 0xE100023E)
    if len(words) != 50:
        raise AssertionError("rare glyph packet size changed")
    p.label("packet")
    p.emit(len(words) << 24, *words)
    payload = p.binary(address)
    entries = {name: address + p.labels[name] * 4 for name in ("measure", "menu", "dialog", "find", "draw", "packet_room")}
    if runtime.get("small_mode"):
        return payload, entries
    # Import only while generating code; the catalog itself depends on Program,
    # not this renderer. Equipment effects share their call site with 8px names.
    from text.menu_catalog import mixed_draw_program

    page_code, page_entries = page_wrapper_program(address + len(payload), entries["packet_room"])
    payload += page_code
    entries.update(page_entries)
    mixed_address = address + len(payload)
    payload += mixed_draw_program(mixed_address, page_entries["large_1f"])
    entries["equipment_mixed"] = mixed_address
    if len(payload) > runtime["draw_bytes"]:
        raise ValueError("rare renderer exceeds its resident reservation")
    return payload, entries


def patch_executable(executable, runtime):
    """Patch only the three verified dispatch sites; return executable/code/report."""
    if not executable.startswith(b"PS-X EXE"):
        raise ValueError("missing PS-X EXE header")
    load, size = unpack_from("<II", executable, 0x18)
    payload, entries = build(runtime)
    revised = bytearray(executable)
    # Check complete routines, recovering only our own three installed branches.
    recovered = bytearray(executable)
    for address, old, name in HOOKS:
        at = address - load + 0x800
        new = pack("<II", jump(entries[name]), 0)
        if executable[at:at + 8] not in (old, new):
            raise ValueError(f"unexpected rare glyph dispatch at {address:#x}")
        recovered[at:at + 8] = old
        revised[at:at + 8] = new
    for start, end, digest in ANCHORS:
        at = start - load + 0x800
        if not 0x800 <= at <= 0x800 + size - (end - start):
            raise ValueError("renderer routine is outside the loaded executable")
        if sha256(recovered[at:at + end - start]).hexdigest() != digest:
            raise ValueError(f"unverified original renderer routine at {start:#x}")
    return bytes(revised), payload, {"renderer_bytes": len(payload), "entries": entries,
                                    "scratch_vram_words": [runtime["tile_x"], runtime["tile_y"], 3, 12],
                                    "primitive_buffer_bytes": 12288, "chocobo_primitive_buffer_bytes": 4096, "save_primitive_buffer_bytes": 20480,
                                    "game_state_address": GAME_STATE, "disc_reads": False}
