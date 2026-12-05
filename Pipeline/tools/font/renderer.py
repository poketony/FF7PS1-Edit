from hashlib import sha256
from struct import unpack_from


ANCHORS = {
    "dialog_draw": (0x8001D684, "a0ffbd273800b0af2180e0004000b2af"),
    "menu_measure": (0x80026B1C, "f8ffbd2721300000b800829300000000"),
    "menu_draw_glyph": (0x80026C08, "b0ffbd273400b3af219880004000b6af"),
    "menu_decode_and_draw": (0x80026EF0, "c8ffbd272000b0af2180c0002c00b3af"),
}


def inspect(disc, number):
    name = f"SLPS_010.5{number + 6}"
    exe = disc.read(*disc.root[name])
    if not exe.startswith(b"PS-X EXE"):
        raise ValueError(f"{name}: missing PS-X EXE header")
    load, size = unpack_from("<II", exe, 0x18)
    entries = {}
    for routine, (address, signature) in ANCHORS.items():
        offset = address - load + 2048
        expected = bytes.fromhex(signature)
        if not 2048 <= offset <= 2048 + size - 64 or exe[offset:offset + 16] != expected:
            raise ValueError(f"{name}: unexpected renderer bytes at {address:#x}")
        entries[routine] = {
            "ram_address": f"{address:#010x}",
            "exe_offset": f"{offset:#x}",
            "first_64_sha256": sha256(exe[offset:offset + 64]).hexdigest(),
        }
    loads = ((0x80026B40, "0780083c2806088d"), (0x80026CF8, "0780023c2806428c"))
    for address, signature in loads:
        offset = address - load + 2048
        if exe[offset:offset + 8] != bytes.fromhex(signature):
            raise ValueError(f"{name}: font metric pointer load changed at {address:#x}")
    return {
        "file": name, "width_table_pointer": "0x80070628", "verified_routines": entries,
    }
