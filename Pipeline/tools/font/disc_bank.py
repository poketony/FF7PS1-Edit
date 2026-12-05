import json
from hashlib import sha256
from struct import pack, unpack_from

from common.disc import DATA_SECTOR, Disc, image_path
from common import lzss
from font.psx_pages import read_glyph_source


GLYPHS_PER_SECTOR = 128
GLYPH_BYTES = 36
RECORD_BYTES = GLYPH_BYTES + 1
# SystemLzsDecompress from ff7-decomp's cd.c, located in SLPS_010.57–59.
JP_LZS_ADDRESS = 0x80034AF8
JP_LZS_BYTES = 0xFC
JP_LZS_SHA256 = "0a1e8c3cf7d7a17670c8fa4d8b07081c73bd0e38f8cd25b7250572cb79bc1aaf"


def decompress_sector(sector, records):
    if len(sector) != DATA_SECTOR or not 1 <= records <= GLYPHS_PER_SECTOR:
        raise ValueError("invalid font sector request")
    length, = unpack_from("<I", sector)
    end = length + 4
    if not 4 < end <= DATA_SECTOR or any(sector[end:]):
        raise ValueError("invalid FF7 LZSS font sector packing")
    data = lzss.decompress(sector[4:end])
    if len(data) != records * RECORD_BYTES:
        raise ValueError("font sector decompressed to an unexpected size")
    return bytes(data)


def record_bytes(packed, widths, indices):
    return b"".join(
        packed[index * GLYPH_BYTES:(index + 1) * GLYPH_BYTES] + bytes((widths[index],))
        for index in indices
    )


def read_bank(path, packed, widths):
    bank = path.read_bytes()
    groups = range(0, len(widths), GLYPHS_PER_SECTOR)
    if len(bank) != len(groups) * DATA_SECTOR:
        raise ValueError("the glyph bank has an unexpected number of sectors")
    sectors = []
    for n, first in enumerate(groups):
        sector = bank[n * DATA_SECTOR:(n + 1) * DATA_SECTOR]
        indices = range(first, min(first + GLYPHS_PER_SECTOR, len(widths)))
        if decompress_sector(sector, len(indices)) != record_bytes(packed, widths, indices):
            raise ValueError(f"the glyph bank differs from the prepared font in sector {n + 1}")
        sectors.append(sector)
    return sectors


def verify_native(project, sectors, glyph_count):
    try:
        from unicorn import Uc, UC_ARCH_MIPS, UC_MODE_MIPS32, UC_MODE_LITTLE_ENDIAN
        from unicorn.mips_const import UC_MIPS_REG_A0, UC_MIPS_REG_A1, UC_MIPS_REG_PC, UC_MIPS_REG_RA
    except ImportError as exc:
        raise ValueError("--verify-native requires the optional Python unicorn package") from exc

    discs = []
    for folder in ("OriginalROM", "OriginalROM-JP"):
        for number in (1, 2, 3):
            path = image_path(project / folder, number, required=folder == "OriginalROM")
            if path is None:
                continue
            with path.open("rb") as stream:
                disc = Disc(stream)
                exe = disc.read(*disc.root[f"SLPS_010.{56 + number}"])
            load, = unpack_from("<I", exe, 0x18)
            start = 0x800 + JP_LZS_ADDRESS - load
            code = exe[start:start + JP_LZS_BYTES]
            if exe[:8] != b"PS-X EXE" or sha256(code).hexdigest() != JP_LZS_SHA256:
                raise ValueError(f"{folder} Disc {number} has a different SystemLzsDecompress")
            discs.append(f"{folder} Disc {number}")

    source, destination, stop = 0x80080000, 0x80081000, 0x80086000
    cached = 0x80000000
    cpu = Uc(UC_ARCH_MIPS, UC_MODE_MIPS32 | UC_MODE_LITTLE_ENDIAN)
    cpu.mem_map(0, 0x200000)
    cpu.mem_write(JP_LZS_ADDRESS - cached, code)
    canary = b"\xA5" * 16
    write_at = destination - cached - len(canary)
    for index, sector in enumerate(sectors):
        count = min(GLYPHS_PER_SECTOR, glyph_count - index * GLYPHS_PER_SECTOR)
        expected = decompress_sector(sector, count)
        cpu.mem_write(source - cached, sector)
        cpu.mem_write(write_at, b"\xA5" * (len(expected) + 2 * len(canary)))
        cpu.reg_write(UC_MIPS_REG_A0, source)
        cpu.reg_write(UC_MIPS_REG_A1, destination)
        cpu.reg_write(UC_MIPS_REG_RA, stop)
        cpu.emu_start(JP_LZS_ADDRESS, stop, count=200_000)
        if (cpu.reg_read(UC_MIPS_REG_PC) != stop
                or bytes(cpu.mem_read(write_at, len(expected) + 2 * len(canary))) != canary + expected + canary):
            raise ValueError(f"SystemLzsDecompress produced an unexpected result in font sector {index + 1}")
    return {
        "routine": "SystemLzsDecompress", "address": f"{JP_LZS_ADDRESS:#010x}",
        "routine_sha256": JP_LZS_SHA256, "discs_with_identical_routine": discs,
        "verified_sectors": len(sectors),
    }


def build(source, output, native_project=None):
    chars, packed, widths = read_glyph_source(source)
    if output.exists():
        raise ValueError(f"choose a new output folder: {output}")

    blocks = []
    lengths = []
    for first in range(0, len(chars), GLYPHS_PER_SECTOR):
        indices = range(first, min(first + GLYPHS_PER_SECTOR, len(chars)))
        raw = record_bytes(packed, widths, indices)
        payload = lzss.compress(raw)
        length = len(payload) + 4
        if length > DATA_SECTOR:
            raise ValueError(f"the font group beginning at glyph {first} exceeds one CD sector")
        block = (pack("<I", len(payload)) + payload).ljust(DATA_SECTOR, b"\0")
        if decompress_sector(block, len(indices)) != raw:
            raise ValueError(f"font group beginning at glyph {first} did not round trip")
        blocks.append(block)
        lengths.append(length)

    packed_bank = b"".join(blocks)
    manifest = {
        "glyphs": len(chars),
        "glyph_bytes": GLYPH_BYTES,
        "record_bytes": RECORD_BYTES,
        "glyphs_per_sector": GLYPHS_PER_SECTOR,
        "sector_bytes": DATA_SECTOR,
        "sectors": len(blocks),
        "max_encoded_sector_bytes": max(lengths),
        "decode_buffer_bytes": GLYPHS_PER_SECTOR * RECORD_BYTES,
        "sha256": sha256(packed_bank).hexdigest(),
        "ordinal_source": "glyphs.csv",
    }
    if native_project is not None:
        manifest["native_verification"] = verify_native(native_project, blocks, len(chars))

    output.mkdir(parents=True, exist_ok=False)
    target = output / "glyph-bank.lzs"
    target.write_bytes(packed_bank)
    (output / "glyph-bank.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return target
