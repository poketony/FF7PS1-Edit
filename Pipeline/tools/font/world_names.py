"""WORLD player names use the resident copy helper, retaining original BSS."""

import gzip
from hashlib import sha256
from struct import pack, unpack_from



OVERLAY_RAM = 0x800A0000
NAMED_CHARACTER = 0x800B9F2C
PARTY_CHARACTER = 0x800BA0C4
NAME_GATES = (0x800B9F08, 0x800BA0A0)
STOCK = bytes.fromhex("00210400 0880013c")


def patch_world(source, runtime):
    from font.field_names import patch_name_gates
    from font.field_runtime import pack_overlay

    if source[8:11] != b"\x1f\x8b\x08":
        raise ValueError("expected the compressed WORLD overlay")
    code_size, bss_size = unpack_from("<II", source)
    raw = bytearray(gzip.decompress(source[8:]))
    if len(raw) != code_size:
        raise ValueError("the original WORLD code/BSS layout changed")
    for site, label in ((NAMED_CHARACTER, "world_named_copy"), (PARTY_CHARACTER, "world_party_copy")):
        at = site - OVERLAY_RAM
        revised = pack("<II", 0x08000000 | (runtime[label] >> 2 & 0x03FFFFFF), 0)
        if raw[at:at + 8] == revised:
            continue
        if raw[at:at + 8] != STOCK:
            raise ValueError(f"the verified WORLD name copy at {site:#010x} changed")
        raw[at:at + 8] = revised
    patch_name_gates(raw, OVERLAY_RAM, NAME_GATES)
    stream = min(gzip.compress(raw, compresslevel=9, mtime=0), pack_overlay(raw), key=len)
    result = source[:8] + stream
    if len(result) > len(source):
        raise ValueError(f"WORLD name hooks exceed the original file by {len(result) - len(source)} bytes")
    result = result.ljust(len(source), b"\0")
    if (unpack_from("<II", result) != (code_size, bss_size)
            or gzip.decompress(result[8:]) != raw):
        raise ValueError("WORLD name hooks changed overlay bounds or failed compression")
    return result, {"code_bytes": code_size, "bss_bytes": bss_size, "file_bytes": len(result),
                    "compressed_bytes": len(stream) + 8, "resident_named_copy": runtime["world_named_copy"],
                    "resident_party_copy": runtime["world_party_copy"], "sha256": sha256(result).hexdigest()}
