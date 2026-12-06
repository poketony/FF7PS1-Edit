"""Menu-only 8px font bank lifetime and guarded resident-space preparation.

The tail is borrowed only while native menus own the render arena. It is not
persistent WORLD/field storage: callers must invalidate it before resuming a
non-menu mode. The original 32KB stack remains above 801F8000.
"""
from hashlib import sha256
import gzip
from struct import pack, pack_into, unpack_from

from font.psx_test import Program
from font.small_resource import HEADER_WORDS

BANK_BASE = 0x801EC000
BANK_BYTES = 21 * 2048
BANK_END = BANK_BASE + BANK_BYTES
HEAP_RESERVE = 0x80062B84
HEAP_START_SITE = 0x80011114
HEAP_START_WORD = 0x2484F4E4
OLD_RESERVE = 0x8000
NEW_RESERVE = 0x14008  # CRT adds four to the base after calculating length; reserve an extra eight.
CRT_START, CRT_END = 0x800110C0, 0x80011154
CRT_SHA256 = "48f3af8896950e7d86fa8102c17e88d2a25e219e1318c6a96ddc648d06f7b9ce"
LOADER_START = 0x800211A4
LOADER_END = 0x800211EC
LOADER_CHAIN_CALL = 0x800211D4
LOADER_SHA256 = "c4199f88a2d4a688c0a654b2cb42ad2065e0388af38609735b048255736f1454"
READ_CHAIN = 0x80034A8C
READ_FILE = 0x80033EB0
DRAW_SYNC = 0x80043C10
MENU_RETURNS = ((0x80024D2C, 0x8FB00738, 0x27BD0750),
                (0x80024D78, 0x8FB00010, 0x27BD0018),
                (0x80024DBC, 0x8FB00010, 0x27BD0018),
                (0x80024E00, 0x8FB00010, 0x27BD0018),
                (0x80024E38, 0x8FBF0010, 0x27BD0018),
                (0x80024E70, 0x8FBF0010, 0x27BD0018))


def _jal(address):
    return 0x0C000000 | (address >> 2 & 0x03FFFFFF)


def runtime_code(address, ready_address, bank_lba):
    """Return resident code/entries; never read a disc from a draw/lookup path."""
    if (address & 3 or ready_address & 3 or bank_lba <= 0 or
            not 0x80063524 <= ready_address < 0x80069310 or
            not 0x80063524 <= address < 0x80069310):
        raise ValueError("small font runtime must use reserved resident KERNEL storage")
    p = Program()
    sp, ra, s0, s1 = 29, 31, 16, 17
    v0, a0, a1, a2, a3, t0, t1, t2 = 2, 4, 5, 6, 7, 8, 9, 10

    def load(reg, source, offset):
        p.imm(0x23, reg, source, offset)
        p.emit(0)

    def call(target):
        p.emit(_jal(target), 0)

    p.label("small_invalidate")
    p.reg(0x21, v0, 0)
    p.label("small_invalidate_return")
    p.constant(t0, ready_address)
    p.imm(0x2B, 0, t0, 0)
    p.reg(8, 0, ra)
    p.emit(0)

    p.label("small_load_menu")
    p.imm(9, sp, sp, -32)
    for n, reg in enumerate((s0, s1, ra)):
        p.imm(0x2B, reg, sp, 20 + n * 4)
    p.constant(s0, ready_address)
    p.reg(0x21, s1, 0)
    load(v0, s0, 0)
    p.imm(9, t0, 0, 1)
    p.branch(v0, t0, "validate")
    p.label("read")
    p.imm(0x2B, 0, s0, 0)
    p.imm(9, s1, 0, 1)
    p.label("idle")
    call(READ_CHAIN)
    p.branch(v0, 0, "idle", equal=False)
    p.reg(0x21, a0, 0)
    call(DRAW_SYNC)
    p.constant(t0, BANK_BASE)
    p.imm(0x2B, 0, t0, 0)  # A failed/short read cannot inherit an old magic word.
    p.constant(a0, bank_lba)
    p.constant(a1, BANK_BYTES)  # 43008 exceeds signed ADDIU immediate range.
    p.constant(a2, BANK_BASE)
    p.reg(0x21, a3, 0)
    call(READ_FILE)
    p.label("read_idle")
    call(READ_CHAIN)
    p.branch(v0, 0, "read_idle", equal=False)
    p.label("validate")
    p.constant(t0, BANK_BASE)
    for n, expected in enumerate(HEADER_WORDS):
        load(t1, t0, n * 4)
        p.constant(t2, expected)
        p.branch(t1, t2, "invalid", equal=False)
    p.imm(9, v0, 0, 1)
    p.imm(0x2B, v0, s0, 0)
    p.branch(0, 0, "done")
    p.label("invalid")
    p.branch(s1, 0, "read")  # stale ready flag: reload once, not from the renderer
    p.reg(0x21, v0, 0)
    p.label("done")
    for n, reg in enumerate((s0, s1, ra)):
        load(reg, sp, 20 + n * 4)
    p.imm(9, sp, sp, 32)
    p.reg(8, 0, ra)
    p.emit(0)

    # Replace only native LoadMenuOvl's final ReadChain call. Preserve that
    # call's return value, the loader's existing frame, and its normal caller.
    p.label("small_loader_complete")
    p.imm(9, sp, sp, -24)
    p.imm(0x2B, ra, sp, 20)
    call(READ_CHAIN)
    p.imm(0x2B, v0, sp, 16)
    p.call("small_load_menu")
    load(v0, sp, 16)
    load(ra, sp, 20)
    p.imm(9, sp, sp, 24)
    p.reg(8, 0, ra)
    p.emit(0)
    code = p.binary(address)
    if address + len(code) > 0x80069310:
        raise ValueError("small loader exceeds resident KERNEL text storage")
    entries = {name: address + p.labels[name] * 4 for name in
               ("small_load_menu", "small_invalidate", "small_invalidate_return", "small_loader_complete")}
    return code, entries


def patch_executable(executable, entries):
    """Reserve font storage outside the native heap and hook the verified MNU loader."""
    from font.name_runtime import OVERFLOW_CACHE_BYTES, OVERFLOW_CACHE_RAM
    if not executable.startswith(b"PS-X EXE"):
        raise ValueError("small font loader requires the original PS-X executable")
    load, size = unpack_from("<II", executable, 0x18)
    def offset(address):
        at = address - load + 0x800
        if not 0x800 <= at <= 0x800 + size - 4:
            raise ValueError("small font anchor is outside the loaded executable")
        return at
    result = bytearray(executable)
    heap_start = (OVERFLOW_CACHE_RAM + OVERFLOW_CACHE_BYTES + 3) & ~3
    if not 0x8009F4E8 < heap_start <= 0x800A0000:
        raise ValueError("the cache reservation reaches native overlay RAM")
    # The CRT adds four to this BSS-end pointer in InitHeap's delay slot.
    original_heap_start = 0x800A0000 + (HEAP_START_WORD & 0xFFFF) - 0x10000 + 4
    if OVERFLOW_CACHE_RAM != original_heap_start:
        raise ValueError("the cache reservation must start at the original heap")
    heap_start_word = (HEAP_START_WORD & 0xFFFF0000) | ((heap_start - 4) & 0xFFFF)
    heap_start_at = offset(HEAP_START_SITE)
    if unpack_from("<I", result, heap_start_at)[0] not in (HEAP_START_WORD, heap_start_word):
        raise ValueError("native CRT heap start changed")
    crt = bytearray(result[offset(CRT_START):offset(CRT_END)])
    pack_into("<I", crt, HEAP_START_SITE - CRT_START, HEAP_START_WORD)
    if sha256(crt).hexdigest() != CRT_SHA256:
        raise ValueError("native CRT heap/stack arithmetic changed")
    pack_into("<I", result, heap_start_at, heap_start_word)
    if unpack_from("<I", result, offset(0x80011170))[0] != 0x200000:
        raise ValueError("native CRT stack-top table changed")
    heap_at = offset(HEAP_RESERVE)
    if unpack_from("<I", result, heap_at)[0] not in (OLD_RESERVE, NEW_RESERVE):
        raise ValueError("native CRT stack/heap reserve changed")
    call_at = offset(LOADER_CHAIN_CALL)
    old = pack("<II", _jal(READ_CHAIN), 0)
    new = pack("<II", _jal(entries["small_loader_complete"]), 0)
    if result[call_at:call_at + 8] not in (old, new):
        raise ValueError("native MNU loader ReadChain call changed")
    recovered = bytearray(result[offset(LOADER_START):offset(LOADER_END)])
    relative = LOADER_CHAIN_CALL - LOADER_START
    recovered[relative:relative + 8] = old
    if sha256(recovered).hexdigest() != LOADER_SHA256:
        raise ValueError("native LoadMenuOvl routine failed its full anchor")
    pack_into("<I", result, heap_at, NEW_RESERVE)
    result[call_at:call_at + 8] = new
    for address, restored, frame in MENU_RETURNS:
        at = offset(address)
        original = pack("<II", 0x03E00008, 0)
        replacement = pack("<II", 0x08000000 | (entries["small_invalidate_return"] >> 2 & 0x03FFFFFF), 0)
        if (result[at - 8:at] != pack("<II", restored, frame) or
                result[at:at + 8] not in (original, replacement)):
            raise ValueError(f"native menu return at {address:#x} changed")
        result[at:at + 8] = replacement
    return bytes(result), {"bank_ram": [BANK_BASE, BANK_END], "bank_bytes": BANK_BYTES,
                            "bios_init_heap_start": heap_start, "bios_init_heap_size": 0x801EBFFC - heap_start,
                            "name_cache_ram": [OVERFLOW_CACHE_RAM, OVERFLOW_CACHE_RAM + OVERFLOW_CACHE_BYTES],
                            "bios_heap_end": 0x801EBFFC, "explicit_bank_start": BANK_BASE, "native_stack": [0x801F8000, 0x80200000],
                            "loader_hook": LOADER_CHAIN_CALL,
                            "loader_entry": entries["small_loader_complete"],
                            "menu_only_bank": True, "invalidate_menu_returns": [r[0] for r in MENU_RETURNS], "loads_during_render": False}


def compact_kernel_members(chunks):
    """Compact complete text blocks, checking all expanded strings verbatim.

    Call before name_runtime.kernel_payload: member9 must contain text only.
    An incomplete block is kept byte-for-byte. Command's native small strings
    never receive F9 references; new dictionaries are limited to description
    blocks whose native getters expand them. Raw members are four-byte aligned.
    """
    from text import kernel

    if b"FF7N" in chunks[9].data:
        raise ValueError("compact KERNEL text before appending a resident name runtime")
    raw = [chunk.data for chunk in chunks]
    changes, skipped = [], []
    for name, (index, count) in kernel.TABLES.items():
        if index < 9:
            continue
        small = name == "command"
        entries = kernel.strings(raw[index], count, small)
        if any(not entry.terminated for entry in entries):
            skipped.append(name)
            continue
        values = [entry.raw + b"\xFF" for entry in entries]
        plain = bytearray(count * 2)
        for j in sorted(range(count), key=lambda n: -len(values[n])):
            at = plain.find(values[j], count * 2)
            if at < 0:
                at = len(plain)
                plain.extend(values[j])
            pack_into("<H", plain, j * 2, at)
        candidate = bytes(plain)
        if 9 <= index <= 16:
            dictionary = min(
                kernel.compact_dictionary_strings(values),
                kernel.compact_dictionary_strings(values, reverse=True),
                kernel.compact_dictionary_strings(values, order=kernel.nearby_dictionary_order(values)),
                kernel.compact_dictionary_strings(values, order=kernel.nearby_dictionary_order(values, reverse=False)),
                key=len,
            )
            if len(dictionary) < len(candidate):
                candidate = bytes(dictionary)
        candidate = candidate.ljust((len(candidate) + 3) & ~3, b"\xFF")
        if len(candidate) >= len(raw[index]):
            continue
        after = kernel.strings(candidate, count, small)
        if [(r.raw, r.terminated) for r in after] != [(r.raw, r.terminated) for r in entries]:
            raise ValueError(f"{name}: compacted text/control bytes differ")
        changes.append({"table": name, "member": index, "before": len(raw[index]),
                        "after": len(candidate), "saved": len(raw[index]) - len(candidate)})
        raw[index] = candidate
    return raw, changes, skipped


def compact_kernel_text(data):
    from text import kernel
    from font.field_runtime import pack_overlay

    chunks = kernel.archive(data)
    raw, changes, skipped = compact_kernel_members(chunks)
    encoded = [chunk.encoded for chunk in chunks]
    for row in changes:
        index = row["member"]
        candidate = raw[index]
        compressed = min(gzip.compress(candidate, compresslevel=9, mtime=0), pack_overlay(candidate), key=len)
        encoded[index] = pack("<3H", len(compressed), len(candidate), chunks[index].kind) + compressed
    output = b"".join(encoded)
    if len(output) > len(data):
        raise ValueError("compacted KERNEL needs more than its existing encoded allocation")
    output = output.ljust(len(data), b"\0")
    verified = kernel.archive(output)
    for name, (index, count) in kernel.TABLES.items():
        small = name == "command"
        before = kernel.strings(chunks[index].data, count, small)
        after = kernel.strings(verified[index].data, count, small)
        if [(r.raw, r.terminated) for r in before] != [(r.raw, r.terminated) for r in after]:
            raise ValueError(f"{name}: final KERNEL text differs")
    return output, {"raw_text_saved": sum(r["saved"] for r in changes), "members": changes,
                    "incomplete_members_preserved": skipped, "all_tables_raw_text_identical": True,
                    "command_F9_added": False, "new_F9_blocks": "description members9..16 only", "encoded_allocation_preserved": len(output)}


def patch_money_layout(executable):
    """Keep native 8px/time/frame/X geometry; give GIL and uint32 amount rows."""
    if not executable.startswith(b"PS-X EXE"):
        raise ValueError("money layout requires the native PS-X executable")
    load, size = unpack_from("<II", executable, 0x18)
    result = bytearray(executable)
    changes = ((0x800244BC, 0x340500BA, 0x340500B4),
               (0x800244A0, 0x340500BA, 0x340500BC))
    for address, old, new in changes:
        at = address - load + 0x800
        if not 0x800 <= at <= 0x800 + size - 4 or unpack_from("<I", result, at)[0] not in (old, new):
            raise ValueError(f"native currency y at {address:#x} changed")
        pack_into("<I", result, at, new)
    # Number count/formatter, original x positions, and original window bounds.
    anchors = ((0x8002449C, 0x2684000B), (0x800244AC, 0x3407000A),
               (0x800244B0, _jal(0x80028DAC)), (0x800244B8, 0x26840005),
               (0x800244F8, 0x02802821), (0x800244FC, 0x340600A4),
               (0x80024500, 0x34070056), (0x80024504, 0x34020024))
    for address, expected in anchors:
        if unpack_from("<I", result, address - load + 0x800)[0] != expected:
            raise ValueError(f"native currency width/value/frame anchor at {address:#x} changed")
    return bytes(result), {"label_y": 180, "amount_y": 188, "time_y": 172,
                            "native_number_cells": 10, "native_unsigned_value_preserved": True,
                            "fully_open_window": [278, 164, 86, 36], "native_display_width": 368,
                            "location_window_top": 200, "frame_and_all_x_unchanged": True,
                            "party_limit_bar_geometry_unchanged": True,
                            "patch_sites": [site[0] for site in changes]}
