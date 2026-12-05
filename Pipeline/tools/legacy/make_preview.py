"""Prepare a DuckStation PPF preview for the supplied Korean FF7 International discs."""

import argparse
from contextlib import ExitStack
from hashlib import file_digest
from os.path import relpath
from pathlib import Path
from struct import pack, pack_into, unpack_from

import lzss


RAW_SECTOR = 2352
DATA_SECTOR = 2048
SYNC = b"\x00" + b"\xff" * 10 + b"\x00"
DISCS = {
    1: "be72a5c3640b334133571beba3b3f6b36f5cf2438c40d66e675352f5da3028b8",
    2: "e6ca0727065f38f3dd413a1ae2bb2a99aa01324927ed2794ec243543533bda85",
    3: "49bf078d56c3feed02c13196e40a82a99c2da0ddcce2b53341e7d1d232056b7f",
}
FIELD_EDITS = {
    "MD1_1.DAT": ((32, 33, 41), "fb5bfbd8", "fb5b94"),
    "NRTHMK.DAT": ((44,), "fb325ce4a51d9b", "fb32e45ca51d9b"),
}


class Disc:
    def __init__(self, stream):
        self.stream = stream
        if (pvd := self.read(16, DATA_SECTOR))[:7] != b"\x01CD001\x01":
            raise ValueError("missing ISO-9660 primary volume descriptor")
        self.root = self.directory(*unpack_from("<I4xI", pvd, 158))

    def sector(self, lba):
        self.stream.seek(lba * RAW_SECTOR)
        sector = self.stream.read(RAW_SECTOR)
        if (len(sector) != RAW_SECTOR or sector[:12] != SYNC or sector[15] != 2
                or sector[16:20] != sector[20:24] or sector[18] & 0x20):
            raise ValueError(f"LBA {lba} is not a Mode 2 Form 1 sector")
        return sector

    def read(self, lba, length):
        blocks = (length + DATA_SECTOR - 1) // DATA_SECTOR
        return b"".join(self.sector(lba + i)[24:2072] for i in range(blocks))[:length]

    def directory(self, lba, length):
        data = self.read(lba, length)
        entries = {}
        offset = 0
        while offset < len(data):
            size = data[offset]
            if not size:
                offset = (offset // DATA_SECTOR + 1) * DATA_SECTOR
                continue
            record = data[offset:offset + size]
            name = record[33:33 + record[32]]
            if name not in (b"\0", b"\1"):
                entries[name.decode("ascii").split(";")[0]] = unpack_from("<I4xI", record, 2)
            offset += size
        return entries

    def file(self, directory, name):
        lba, size = self.directory(*self.root[directory])[name]
        return lba, self.read(lba, size)


def field_text(data):
    packed, = unpack_from("<I", data)
    field = lzss.decompress(data[4:4 + packed])
    base, next_section = unpack_from("<2I", field)
    event_end = 28 + next_section - base
    version, actors, _, start, extras = unpack_from("<HBBHH", field, 28)
    if version != 0x0502 or not 28 < 28 + start < event_end <= len(field):
        raise ValueError("unexpected field event header")
    extra_offsets = unpack_from(f"<{extras}I", field, 28 + 32 + actors * 8)
    end = min((28 + offset for offset in extra_offsets), default=event_end)
    start += 28
    first, = unpack_from("<H", field, start + 2)
    count = first // 2 - 1
    offsets = unpack_from(f"<{count}H", field, start + 2)
    return field, [slice(start + off, field.index(0xFF, start + off, end)) for off in offsets]


def patch_field(data, name):
    indices, old, new = FIELD_EDITS[name]
    old, new = bytes.fromhex(old), bytes.fromhex(new)
    field, slots = field_text(data)
    original = bytes(field)
    for index in indices:
        slot = slots[index]
        before = field[slot]
        if before.count(old) != 1:
            raise ValueError(f"{name} text {index} does not match the inspected source")
        after = before.replace(old, new)
        field[slot] = after.ljust(len(before), b"\xff")
    packed = lzss.compress(field)
    result = pack("<I", len(packed)) + packed
    if len(result) > len(data):
        raise ValueError(f"{name} no longer fits its original file length")
    result = result.ljust(len(data), b"\0")
    restored, new_slots = field_text(result)
    if restored != field:
        raise ValueError(f"{name} failed the LZSS round trip")
    for index, (before, after) in enumerate(zip(slots, new_slots, strict=True)):
        expected = original[before].replace(old, new) if index in indices else original[before]
        if restored[after] != expected:
            raise ValueError(f"{name} text {index} would be modified unexpectedly")
    return result


def edc_table():
    for value in range(256):
        for _ in range(8):
            value = (value >> 1) ^ (0xD8018001 if value & 1 else 0)
        yield value


EDC = tuple(edc_table())
GF_DOUBLE = tuple(((i << 1) ^ (0x11D if i & 0x80 else 0)) for i in range(256))
GF_REVERSE = {i ^ double: i for i, double in enumerate(GF_DOUBLE)}


def parity(source, major_count, minor_count, major_step, minor_step):
    span = major_count * minor_count
    result = bytearray(major_count * 2)
    for major in range(major_count):
        offset = (major // 2) * major_step + major % 2
        a = b = 0
        for _ in range(minor_count):
            value = source[offset]
            a = GF_DOUBLE[a ^ value]
            b ^= value
            offset = (offset + minor_step) % span
        a = GF_REVERSE[GF_DOUBLE[a] ^ b]
        result[major] = a
        result[major + major_count] = a ^ b
    return result


def checksummed_sector(raw):
    sector = bytearray(raw)
    edc = 0
    for byte in sector[16:2072]:
        edc = (edc >> 8) ^ EDC[(edc ^ byte) & 0xff]
    pack_into("<I", sector, 2072, edc)
    sector[12:16] = b"\0" * 4  # Mode 2 address bytes are zero during parity calculation.
    sector[2076:2248] = parity(sector[12:], 86, 24, 2, 86)
    sector[2248:2352] = parity(sector[12:], 52, 43, 86, 88)
    sector[12:16] = raw[12:16]
    return bytes(sector)


def ppf_records(disc, lba, payload):
    records = bytearray()
    for chunk in range(0, len(payload), DATA_SECTOR):
        original = disc.sector(lba)
        sector = bytearray(original)
        block = payload[chunk:chunk + DATA_SECTOR]
        sector[24:24 + len(block)] = block
        if sector != original:
            revised = checksummed_sector(sector)
            for offset in range(24, RAW_SECTOR, 255):
                before = original[offset:offset + 255]
                after = revised[offset:offset + 255]
                if before != after:
                    records.extend(pack("<QB", lba * RAW_SECTOR + offset, len(after)) + after)
        lba += 1
    return records


def build(original, output):
    if output.exists():
        raise ValueError("choose a new output folder")
    with ExitStack() as files:
        images = {}
        for disc_no, digest in DISCS.items():
            [path] = original.glob(f"* (Disc {disc_no}).bin")
            stream = files.enter_context(path.open("rb"))
            if file_digest(stream, "sha256").hexdigest() != digest:
                raise ValueError(f"{path.name} is a different disc revision")
            images[disc_no] = path, Disc(stream)

        generated = {}
        playlist = []
        for number, (path, disc) in images.items():
            stem = f"FF7-Korean-Preview-Disc{number}"
            if number == 1:
                pvd = disc.sector(16)
                if checksummed_sector(pvd) != pvd:
                    raise ValueError("could not verify source sector checksums on Disc 1")
                records = bytearray()
                for name in FIELD_EDITS:
                    lba, field = disc.file("FIELD", name)
                    records.extend(ppf_records(disc, lba, patch_field(field, name)))
                header = b"PPF30\x02" + b"FF7 International Korean text corrections".ljust(50, b" ") + bytes(4)
                generated[f"{stem}.ppf"] = header + records
            binary = relpath(path.resolve(), output.resolve())
            cue = f'FILE "{binary}" BINARY\n  TRACK 01 MODE2/2352\n    INDEX 01 00:00:00\n'
            generated[f"{stem}.cue"] = cue.encode("utf-8")
            playlist.append(f"{stem}.cue")

    output.mkdir(parents=True, exist_ok=False)
    generated["FF7-Korean-Preview.m3u"] = ("\n".join(playlist) + "\n").encode("utf-8")
    for name, content in generated.items():
        (output / name).write_bytes(content)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("original", type=Path, help="folder with the three original Korean BIN files")
    parser.add_argument("output", type=Path, help="new folder for the local PPF overlays")
    args = parser.parse_args()
    try:
        build(args.original, args.output)
    except (OSError, ValueError, KeyError) as error:
        parser.exit(1, f"{error}\n")
