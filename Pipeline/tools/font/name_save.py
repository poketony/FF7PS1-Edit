"""Save-slot preview names: initialized headers, existing file layout intact."""

from struct import pack, unpack_from

from font.psx_test import Program


SAVE_HEADER_NAMES = 0x801E38D0
SAVE_MASK_ENTRY = 0x801D1C84
LOAD_HEADER = 0x801D1DCC
LOAD_HEADER_CALL = 0x801D3870
WRITE_SLOT = 0x801D2BC4
WRITE_SLOT_CALL = 0x801D157C
CLEANUP_CALL = 0x801D07C4
CLEANUP = 0x801D1BFC
SAVE_POOL_START = 0x801D5070
SAVE_POOL_MIDDLE = SAVE_POOL_START + 0x5000
SAVE_POOL_END = SAVE_POOL_MIDDLE + 0x5000


def _jal(address):
    return 0x0C000000 | (address >> 2 & 0x03FFFFFF)


def _jump(address):
    return 0x08000000 | (address >> 2 & 0x03FFFFFF)


def runtime_code(runtime, address):
    p = Program()
    sp, ra = 29, 31
    t0, t1, t2, t3 = range(8, 12)
    p.label("save_reset")
    p.constant(t0, runtime["preview_range"])
    p.imm(0x2B, 0, t0, 0)
    p.imm(0x2B, 0, t0, 12)
    p.imm(0x2B, 0, t0, 16)
    p.imm(0x2B, 0, t0, 28)
    # Displaced native GetSaveSlotMask prologue; all callers retain their ABI.
    p.imm(9, sp, sp, -0x58)
    p.imm(0x2B, 16, sp, 0x38)
    p.emit(_jump(SAVE_MASK_ENTRY + 8), 0)

    p.label("save_header_loaded")
    p.constant(25, LOAD_HEADER)
    p.branch(0, 0, "save_io")
    p.label("save_slot_written")
    p.constant(25, WRITE_SLOT)
    p.label("save_io")
    p.imm(9, sp, sp, -24)
    p.imm(0x2B, 4, sp, 16)
    p.imm(0x2B, ra, sp, 20)
    p.reg(9, ra, 25)
    p.emit(0)
    p.branch(2, 0, "save_done", equal=False)
    p.imm(0x23, t0, sp, 16)
    p.emit(0)
    p.imm(0x0C, t0, t0, 15)
    p.imm(0x0B, t1, t0, 15)
    p.branch(t1, 0, "save_done")
    p.constant(t1, runtime["preview_range"])
    p.imm(0x23, t2, t1, 12)
    p.imm(0x0D, t3, 0, 1)
    p.reg(4, t3, t0, t3)  # sllv bit, bit, slot
    p.reg(0x25, t2, t2, t3)
    p.imm(0x2B, t2, t1, 12)
    p.imm(0x2B, t2, t1, 28)
    p.constant(t0, SAVE_HEADER_NAMES)
    p.imm(0x2B, t0, t1, 0)
    p.imm(9, t0, t0, 0x20)
    p.imm(0x2B, t0, t1, 16)
    p.label("save_idle")
    p.emit(_jal(0x80034A8C), 0)
    p.branch(2, 0, "save_idle", equal=False)
    p.emit(_jal(runtime["preload_cd"]), 0)
    p.reg(0x21, 2, 0)  # Keep native LoadSaveHeader's successful return value.
    p.label("save_done")
    p.imm(0x23, ra, sp, 20)
    p.imm(9, sp, sp, 24)
    p.reg(8, 0, ra)
    p.emit(0)
    p.label("save_exit")
    p.imm(9, sp, sp, -24)
    p.imm(0x2B, ra, sp, 20)
    p.emit(_jal(CLEANUP), 0)
    p.imm(0x2B, 2, sp, 16)
    p.emit(_jal(runtime["preload_guard"]), 0)
    p.imm(0x23, 2, sp, 16)
    p.imm(0x23, ra, sp, 20)
    p.imm(9, sp, sp, 24)
    p.reg(8, 0, ra)
    p.emit(0)
    return p.binary(address), {key: address + p.labels[key] * 4 for key in
                              ("save_reset", "save_header_loaded", "save_slot_written", "save_exit")}


def patch_menu(source, runtime):
    from font.name_render import build

    name_draw = runtime["small_draw"] if runtime.get("small_mode") else build(runtime)[1]["large_7f"]
    result = bytearray(source)
    changes = (
        (SAVE_MASK_ENTRY, bytes.fromhex("a8ffbd273800b0af"), pack("<II", _jump(runtime["save_reset"]), 0)),
        (LOAD_HEADER_CALL, pack("<II", _jal(LOAD_HEADER), 0), pack("<II", _jal(runtime["save_header_loaded"]), 0)),
        (WRITE_SLOT_CALL, pack("<II", _jal(WRITE_SLOT), 0), pack("<II", _jal(runtime["save_slot_written"]), 0)),
        (CLEANUP_CALL, pack("<II", _jal(CLEANUP), 0), pack("<II", _jal(runtime["save_exit"]), 0)),
        (0x801D39F0, pack("<I", _jal(0x80027300)), pack("<I", _jal(name_draw))),
        (0x801D39F8, pack("<I", 0x340400EC), pack("<I", 0x340400EC if runtime.get("small_mode") else 0x34040108)),
        (0x801D3A14, pack("<I", 0x34040106), pack("<I", 0x34040106 if runtime.get("small_mode") else 0x34040122)),
    )
    for address, old, new in changes:
        at = address - 0x801D0000
        if result[at:at + len(new)] == new:
            continue
        if result[at:at + len(old)] != old:
            raise ValueError(f"the verified save-name preview code at {address:#010x} changed")
        result[at:at + len(new)] = new
    return bytes(result), {"save_header_names": SAVE_HEADER_NAMES, "header_count": 15,
                           "header_stride": 0x54, "preview_pool_bytes": 0x5000,
                           "name_renderer": name_draw, "save_file_layout_changed": False}
