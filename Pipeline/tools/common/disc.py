from functools import cached_property
from pathlib import Path
from hashlib import file_digest
from struct import pack, pack_into, unpack_from
from shutil import copyfile


RAW_SECTOR = 2352
DATA_SECTOR = 2048
SYNC = b"\x00" + b"\xff" * 10 + b"\x00"
DISCS = {
    1: "be72a5c3640b334133571beba3b3f6b36f5cf2438c40d66e675352f5da3028b8",
    2: "e6ca0727065f38f3dd413a1ae2bb2a99aa01324927ed2794ec243543533bda85",
    3: "49bf078d56c3feed02c13196e40a82a99c2da0ddcce2b53341e7d1d232056b7f",
}


def image_path(folder, number, required=True):
    paths = sorted(Path(folder).glob(f"* (Disc {number}).bin"))
    if not paths and not required:
        return None
    if len(paths) != 1:
        raise ValueError(f"{folder}: expected one Disc {number} BIN, found {len(paths)}")
    return paths[0]


def open_base(path, number):
    stream = path.open("rb")
    try:
        if file_digest(stream, "sha256").hexdigest() != DISCS[number]:
            raise ValueError(f"{path.name} is a different Korean base revision")
        stream._verified_ff7_disc = number
    except BaseException:
        stream.close()
        raise
    return stream


def data_allocation(length):
    return ((length + DATA_SECTOR - 1) // DATA_SECTOR) * DATA_SECTOR


def directory_records(data):
    offset = 0
    while offset < len(data):
        size = data[offset]
        if not size:
            offset = data_allocation(offset + 1)
            continue
        record = data[offset:offset + size]
        name = record[33:33 + record[32]]
        if name not in (b"\0", b"\1"):
            yield offset, name.decode("ascii").split(";")[0], record
        offset += size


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
        blocks = data_allocation(length) // DATA_SECTOR
        return b"".join(self.sector(lba + i)[24:2072] for i in range(blocks))[:length]

    def directory(self, lba, length):
        return {name: unpack_from("<I4xI", record, 2)
                for _, name, record in directory_records(self.read(lba, length))}

    def file(self, directory, name):
        files = self.root if directory is None else self.directory(*self.root[directory])
        lba, size = files[name]
        return lba, self.read(lba, size)

    @cached_property
    def relocation_layout(self):
        source_number(self.stream)
        volume = unpack_from("<I", self.read(16, DATA_SECTOR), 80)[0]
        return volume, iso_extents(self)

    def resize_files(self, directory, lengths, *, relocated=None):
        relocated = relocated or {}
        if lengths.keys() & relocated.keys() or relocated and directory != "FIELD":
            raise ValueError(f"{directory}: conflicting ISO size and relocation changes")
        spans = sorted((start, start + data_allocation(length) // DATA_SECTOR)
                       for start, length in relocated.values())
        if (any(not field_relocation_span(start, stop - start) for start, stop in spans)
                or any(left[1] > right[0] for left, right in zip(spans, spans[1:]))):
            raise ValueError("overlapping or out-of-range FIELD relocation")

        lba, size = self.root[directory]
        data = bytearray(self.read(lba, size))
        records = list(directory_records(data))
        extents = [(name, *unpack_from("<I4xI", record, 2)) for _, name, record in records]
        pending = lengths.keys() | relocated.keys()
        seen = set()
        for offset, name, record in records:
            if name not in pending:
                continue
            start, previous = unpack_from("<I4xI", record, 2)
            if (name in seen or record[1] or record[25] & 0x82 or record[26] or record[27]
                    or unpack_from(">I", record, 6)[0] != start
                    or unpack_from(">I", record, 14)[0] != previous):
                raise ValueError(f"{directory}/{name}: invalid ISO file allocation")
            if name in relocated:
                target, length = relocated[name]
                if not name.endswith(".DAT") or length <= data_allocation(previous):
                    raise ValueError(f"{directory}/{name}: relocation requires an oversized DAT")
                pack_into("<I", data, offset + 2, target)
                pack_into(">I", data, offset + 6, target)
            else:
                length = lengths[name]
                if not previous < length <= data_allocation(previous):
                    raise ValueError(f"{directory}/{name}: not a single file growing within its current sectors")
                old_end, new_end = start * DATA_SECTOR + previous, start * DATA_SECTOR + length
                for other, sector, file_size in extents:
                    if other != name and sector * DATA_SECTOR < new_end and sector * DATA_SECTOR + file_size > old_end:
                        raise ValueError(f"{directory}/{name}: extra bytes would overlap {other}")
            # ISO 9660 stores both the extent address and length in both byte orders.
            pack_into("<I", data, offset + 10, length)
            pack_into(">I", data, offset + 14, length)
            seen.add(name)
        if seen != pending:
            raise ValueError(f"{directory}: missing directory records for resized files")
        return lba, data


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


class PatchedDisc(Disc):
    def __init__(self, stream, overlay):
        if (len(overlay) < 60 or overlay[:6] != b"PPF30\x02"
                or overlay[56:60] != bytes(4)):
            raise ValueError("expected a PPF3 overlay produced by this pipeline")
        size = stream.seek(0, 2)
        self.changes = {}
        self.converted = {}
        at = 60
        while at < len(overlay):
            if at + 9 > len(overlay):
                raise ValueError("truncated PPF record header")
            address, length = unpack_from("<QB", overlay, at)
            at += 9
            sector, offset = divmod(address, RAW_SECTOR)
            if (not length or not 16 <= offset <= RAW_SECTOR - length
                    or address + length > size or at + length > len(overlay)):
                raise ValueError("a PPF record exceeds the source sector or overlay")
            self.changes.setdefault(sector, []).append((offset, overlay[at:at + length]))
            at += length
        converted = sorted(lba for lba, edits in self.changes.items() if any(at < 24 for at, _ in edits))
        if converted:
            original = Disc(stream)
            ranges = []
            for lba in converted:
                if not ranges or ranges[-1][0] + ranges[-1][1] != lba or lba == FIELD_RELOCATION_START:
                    ranges.append([lba, 0])
                ranges[-1][1] += 1
            originals = relocation_sources(original, ranges)
            for lba in converted:
                revised = bytearray(originals[lba])
                for offset, data in self.changes[lba]:
                    revised[offset:offset + len(data)] = data
                expected = form1_sector(lba, revised[24:2072])
                if revised != expected:
                    raise ValueError(f"invalid relocated Form 1 sector for LBA {lba}")
                self.converted[lba] = bytes(revised)
        super().__init__(stream)
        field_sectors = {lba for lba in self.converted if field_relocation_span(lba, 1)}
        directory = self.root.get("FIELD")
        directory_edited = False
        if directory is not None:
            start, size = directory
            directory_edited = any(lba in self.changes for lba in range(start, start + data_allocation(size) // DATA_SECTOR))
        if field_sectors or directory_edited:
            self.verify_field_relocation(original if converted else Disc(stream), field_sectors)

    def verify_field_relocation(self, original, converted):
        if self.root.get("FIELD") != original.root.get("FIELD"):
            raise ValueError("FIELD relocation changed the directory extent")
        lba, size = original.root["FIELD"]
        before = original.directory(lba, size)
        after = self.directory(lba, size)
        if before.keys() != after.keys():
            raise ValueError("FIELD relocation changed the directory entries")
        moved, resized, occupied = {}, {}, set()
        for name, (target, length) in after.items():
            start, previous = before[name]
            if target != start:
                count = data_allocation(length) // DATA_SECTOR
                if not field_relocation_span(target, count):
                    raise ValueError(f"{name}: invalid converted FIELD extent")
                moved[name] = (target, length)
                occupied.update(range(target, target + count))
            elif length != previous:
                resized[name] = length
        if occupied != converted:
            raise ValueError("converted FIELD sectors do not match relocated DAT extents")
        _, expected = original.resize_files("FIELD", resized, relocated=moved)
        if self.read(lba, size) != expected:
            raise ValueError("FIELD relocation changed unrelated ISO metadata")


    def sector(self, lba):
        if lba in self.converted:
            return self.converted[lba]
        original = super().sector(lba)
        if lba not in self.changes:
            return original
        revised = bytearray(original)
        for start, data in self.changes[lba]:
            revised[start:start + len(data)] = data
        if checksummed_sector(revised) != revised:
            raise ValueError(f"invalid PPF checksum for LBA {lba}")
        return bytes(revised)


def form1_sector(lba, data):
    if not 0 <= lba < 100 * 60 * 75 - 150 or len(data) != DATA_SECTOR:
        raise ValueError("invalid Mode 2 Form 1 sector address or data size")
    seconds, frames = divmod(lba + 150, 75)
    minutes, seconds = divmod(seconds, 60)
    address = bytes((value // 10 << 4) | value % 10 for value in (minutes, seconds, frames))
    header = SYNC + address + b"\x02" + b"\x00\x00\x08\x00" * 2
    return checksummed_sector((header + data).ljust(RAW_SECTOR, b"\0"))


# Separate audited source pools. The FIELD pool begins beyond the KERNEL reservation.
RELOCATION_START = 54300
RELOCATION_SECTORS = 12
FIELD_RELOCATION_START = 54312
FIELD_RELOCATION_STOP = 54900


def field_relocation_span(start, count):
    return count > 0 and FIELD_RELOCATION_START <= start < start + count <= FIELD_RELOCATION_STOP


def source_number(stream):
    known = getattr(stream, "_verified_ff7_disc", None)
    if known in DISCS:
        return known
    position = stream.tell()
    try:
        stream.seek(0)
        digest = file_digest(stream, "sha256").hexdigest()
    finally:
        stream.seek(position)
    for number, expected in DISCS.items():
        if digest == expected:
            return number
    raise ValueError("relocation requires an unmodified Korean source ROM")


def iso_extents(disc):
    """Allocated ISO blocks, including directories, all path tables and metadata."""
    extents = [(0, 16, "system area")]
    roots = []
    paths = []
    volume = None

    def both(data, offset, size=4):
        little = int.from_bytes(data[offset:offset + size], "little")
        big = int.from_bytes(data[offset + size:offset + 2 * size], "big")
        if little != big:
            raise ValueError("ISO little/big-endian fields disagree")
        return little

    def extent(start, length, label, attributes=0, unit=0, gap=0):
        blocks = data_allocation(length) // DATA_SECTOR
        if unit:
            blocks += ((blocks + unit - 1) // unit) * gap
        elif gap:
            raise ValueError("ISO interleave gap without a file unit")
        stop = start + attributes + blocks
        if start < 0 or stop > volume:
            raise ValueError(f"ISO extent outside its volume: {label}")
        extents.append((start, stop, label))

    for lba in range(16, 256):
        descriptor = disc.read(lba, DATA_SECTOR)
        if descriptor[1:7] != b"CD001\x01":
            raise ValueError("invalid ISO volume descriptor")
        kind = descriptor[0]
        extents.append((lba, lba + 1, "volume descriptor"))
        if kind == 255:
            break
        if kind not in (0, 1, 2):
            raise ValueError("unsupported ISO volume descriptor")
        if kind not in (1, 2):
            continue
        size = both(descriptor, 80)
        if volume is not None and size != volume:
            raise ValueError("ISO descriptor volume sizes disagree")
        volume = size
        if both(descriptor, 128, 2) != DATA_SECTOR:
            raise ValueError("unsupported ISO logical block size")
        root = descriptor[156:156 + descriptor[156]]
        if len(root) < 34 or root[1] or not root[25] & 2:
            raise ValueError("unsupported ISO root directory")
        roots.append((both(root, 2), both(root, 10), "ROOT"))
        table_size = both(descriptor, 132)
        if not table_size:
            raise ValueError("missing ISO path table")
        tables = []
        for offset, endian in ((140, "little"), (144, "little"), (148, "big"), (152, "big")):
            start = int.from_bytes(descriptor[offset:offset + 4], endian)
            if not start:
                if offset in (140, 148):
                    raise ValueError("missing mandatory ISO path table")
                continue
            extent(start, table_size, "path table")
            table = disc.read(start, table_size)
            entries = []
            cursor = 0
            while cursor < len(table):
                length = table[cursor]
                stop = cursor + 8 + length + length % 2
                if not length or stop > len(table) or table[cursor + 1]:
                    raise ValueError("unsupported ISO path table entry")
                address = int.from_bytes(table[cursor + 2:cursor + 6], endian)
                entries.append(address)
                cursor = stop
            tables.append(entries)
            paths.extend(entries)
        if any(entries != tables[0] for entries in tables[1:]):
            raise ValueError("ISO path table directory addresses disagree")
    else:
        raise ValueError("missing ISO volume descriptor terminator")
    if volume is None:
        raise ValueError("missing ISO primary volume")
    seen = {}
    while roots:
        start, length, label = roots.pop()
        if start in seen:
            if seen[start] != length:
                raise ValueError("ISO directory aliases have different lengths")
            continue
        seen[start] = length
        extent(start, length, label + " directory")
        data = disc.read(start, length)
        for _, name, record in directory_records(data):
            if len(record) < 34 or len(record) != record[0]:
                raise ValueError("truncated ISO directory record")
            address, size = both(record, 2), both(record, 10)
            child = label + "/" + name
            if record[25] & 2:
                if record[1] or record[26] or record[27] or record[25] & 0x80:
                    raise ValueError("unsupported ISO directory allocation")
                roots.append((address, size, child))
            else:
                extent(address, size, child, record[1], record[26], record[27])
    if any(address not in seen for address in paths):
        raise ValueError("ISO path table references an unvisited directory")
    return extents


def check_unoccupied(volume, extents, start, count):
    if start < 16 or count < 1 or start + count > volume:
        raise ValueError("invalid free ISO block range")
    for first, stop, name in extents:
        if first < start + count and start < stop:
            raise ValueError(f"relocation overlaps occupied ISO extent: {name}")


def unoccupied_span(disc, start, count):
    volume = unpack_from("<I", disc.read(16, DATA_SECTOR), 80)[0]
    extents = iso_extents(disc)
    check_unoccupied(volume, extents, start, count)
    return extents


def empty_form2_sector(raw, lba):
    expected_header = form1_sector(lba, bytes(DATA_SECTOR))[:16]
    if (len(raw) != RAW_SECTOR or raw[:16] != expected_header
            or raw[16:24] != b"\x00\x00\x20\x00" * 2
            or any(raw[24:2348])):
        raise ValueError(f"LBA {lba} is not a pristine empty Mode 2 Form 2 sector")
    edc = 0
    for byte in raw[16:2348]:
        edc = (edc >> 8) ^ EDC[(edc ^ byte) & 0xff]
    if unpack_from("<I", raw, 2348)[0] != edc:
        raise ValueError(f"invalid empty Form 2 source EDC for LBA {lba}")
    return raw


def kernel_relocation_span(start, count):
    return count > 0 and RELOCATION_START <= start < start + count <= RELOCATION_START + RELOCATION_SECTORS


def relocation_sources(disc, ranges):
    if type(disc) is not Disc:
        raise ValueError("relocation requires the original disc")
    ranges = sorted(ranges)
    if (any(not (kernel_relocation_span(start, count) or field_relocation_span(start, count))
            for start, count in ranges)
            or any(start + count > following for (start, count), (following, _) in zip(ranges, ranges[1:]))):
        raise ValueError("relocation is outside the audited source gaps or overlaps another range")
    volume, extents = disc.relocation_layout
    result = {}
    for start, count in ranges:
        check_unoccupied(volume, extents, start, count)
        disc.stream.seek(start * RAW_SECTOR)
        for lba in range(start, start + count):
            result[lba] = empty_form2_sector(disc.stream.read(RAW_SECTOR), lba)
    return result


def relocation_sectors(disc, start, count):
    if not kernel_relocation_span(start, count):
        raise ValueError("relocation is outside the audited KERNEL source gap")
    return list(relocation_sources(disc, [(start, count)]).values())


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


def write_image(source, target, records, tail=b""):
    partial = target.with_suffix(".bin.partial")
    copyfile(source, partial)
    with partial.open("r+b") as image:
        cursor = 0
        while cursor < len(records):
            offset, size = unpack_from("<QB", records, cursor)
            cursor += 9
            image.seek(offset)
            image.write(records[cursor:cursor + size])
            cursor += size
        if tail:
            image.seek(0, 2)
            image.write(tail)
    partial.rename(target)
