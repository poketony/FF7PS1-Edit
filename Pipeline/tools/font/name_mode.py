"""Name-font preloads at mode entry, after the native CD chain is idle."""

from struct import pack, pack_into, unpack_from

from font.field_names import copy_program
from font.psx_test import Program


READ_CHAIN = 0x80034A8C
MENU_TABLE = 0x80048E00
ORIGINAL_NAME_LOCATION = (54101, 51200)
# Each original caller has already loaded its overlay. The guard also finishes
# any pending chain before making its own synchronous glyph-bank requests.
HOOKS = (
    (0x80011900, 0x0C032431, 0, "field_entry"),
    (0x800113F8, 0x0C029183, 0x00003821, "world_entry"),
    (0x80011428, 0x0C029183, 0x3C07801B, "world_entry"),
    (0x80014664, 0x0200F809, 0, "battle_entry"),
    (0x80024B24, 0x0C008D94, 0, "menu_entry"),
    (0x80024D64, 0x0C0744BB, 0x02002021, "name_entry"),
)


def _jal(address):
    return 0x0C000000 | (address >> 2 & 0x03FFFFFF)


def _jump(address):
    return 0x08000000 | (address >> 2 & 0x03FFFFFF)


def runtime_code(runtime, address):
    """Add mode wrappers and WORLD copies without changing overlay/BSS bounds."""
    p = Program()
    sp, ra, t0 = 29, 31, 8
    registers = (2, 3, *range(4, 16), 24, 25, ra)
    p.label("preload_guard")
    p.imm(9, sp, sp, -96)
    for i, reg in enumerate(registers):
        p.imm(0x2B, reg, sp, 16 + 4 * i)
    p.reg(0x10, t0, 0)  # mfhi t0
    p.imm(0x2B, t0, sp, 84)
    p.reg(0x12, t0, 0)  # mflo t0
    p.imm(0x2B, t0, sp, 88)
    p.constant(t0, runtime["preview_range"])
    p.imm(0x2B, 0, t0, 0)
    p.imm(0x2B, 0, t0, 12)
    p.imm(0x2B, 0, t0, 16)
    p.imm(0x2B, 0, t0, 28)
    p.label("wait_idle")
    p.emit(_jal(READ_CHAIN), 0)
    p.branch(2, 0, "wait_idle", equal=False)
    p.emit(_jal(runtime["preload_cd"]), 0)
    if "small_load_menu" in runtime:
        # Select from the saved return PC while all native caller arguments,
        # temporaries and HI/LO are still protected by this guard's frame.
        p.imm(0x23, 9, sp, 80)
        p.emit(0)
        for label in ("menu_entry", "name_entry"):
            p.address(t0, label + "_after_preload")
            p.branch(9, t0, "small_menu")
        p.emit(_jal(runtime["small_invalidate"]), 0)
        p.branch(0, 0, "small_done")
        p.label("small_menu")
        p.emit(_jal(runtime["small_load_menu"]), 0)
        p.label("small_done")
    p.imm(0x23, t0, sp, 84)
    p.emit(0)
    p.emit((t0 << 21) | 0x11)  # mthi t0
    p.imm(0x23, t0, sp, 88)
    p.emit(0)
    p.emit((t0 << 21) | 0x13)  # mtlo t0
    for i, reg in enumerate(registers):
        p.imm(0x23, reg, sp, 16 + 4 * i)
    p.imm(9, sp, sp, 96)
    p.reg(8, 0, ra)
    p.emit(0)

    targets = (("field_entry", 0x800C90C4), ("world_entry", 0x800A460C),
               ("menu_entry", 0x80023650), ("name_entry", 0x801D12EC),
               ("battle_entry", None))
    for label, target in targets:
        p.label(label)
        p.imm(9, sp, sp, -24)
        p.imm(0x2B, ra, sp, 20)
        p.call("preload_guard")
        p.label(label + "_after_preload")
        p.imm(0x23, ra, sp, 20)
        p.imm(9, sp, sp, 24)
        if target is None:
            p.reg(8, 0, 16)  # Original battle overlay callback is held in s0.
        else:
            p.emit(_jump(target))
        p.emit(0)
    data = p.binary(address)
    entries = {key: address + p.labels[key] * 4 for key in ("preload_guard", *(label for label, _ in targets))}
    world, labels = copy_program(address + len(data), window_text=20, text_budget=23, spend=0x800BA618)
    entries.update({"world_named_copy": labels["named_character"], "world_party_copy": labels["party_character"]})
    entries["mode_bytes"] = len(data) + len(world)
    return data + world, entries


def patch_executable(executable, runtime):
    load, size = unpack_from("<II", executable, 0x18)
    if executable[:8] != b"PS-X EXE" or len(executable) < 0x800 + size:
        raise ValueError("expected the Japanese International executable")
    result = bytearray(executable)
    report = []
    for site, original, delay, label in HOOKS:
        at = 0x800 + site - load
        expected = pack("<II", original, delay)
        replacement = pack("<II", _jal(runtime[label]), delay)
        if result[at:at + 8] == replacement:
            continue
        if result[at:at + 8] != expected:
            raise ValueError(f"the verified name preload call at {site:#010x} changed")
        result[at:at + 8] = replacement
        report.append({"site": site, "entry": runtime[label], "mode": label})
    return bytes(result), {"hooks": report, "read_chain": READ_CHAIN,
                           "resident_guard": runtime["preload_guard"], "loads_during_render": False}


def patch_name_table(executable, menu_lba, menu_bytes):
    if not 51200 <= menu_bytes <= 0x1C000 or menu_bytes % 2048 or menu_lba <= 0:
        raise ValueError("the name menu must fit the verified complete overlay allocation")
    load = unpack_from("<I", executable, 0x18)[0]
    at = 0x800 + MENU_TABLE - load
    current = unpack_from("<II", executable, at)
    revised = (menu_lba, menu_bytes)
    if current not in (ORIGINAL_NAME_LOCATION, revised):
        raise ValueError("the original name menu loc/length pair changed")
    result = bytearray(executable)
    pack_into("<II", result, at, *revised)
    return bytes(result), {"table_address": MENU_TABLE, "original": ORIGINAL_NAME_LOCATION,
                           "revised": revised, "loader": 0x800211A4}
