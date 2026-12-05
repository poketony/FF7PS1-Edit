"""Relocate only an enlarged KERNEL into a verified, unused source-ROM gap."""
from struct import pack, pack_into, unpack_from

from common.disc import (
    DATA_SECTOR, RAW_SECTOR, RELOCATION_SECTORS, RELOCATION_START,
    data_allocation, directory_records, form1_sector, ppf_records, relocation_sectors,
)


SOURCE_KERNEL = (636, 20312)


def kernel_records(disc, payload):
    """Return raw PPF records; leave the source image and existing overlays alone."""
    if not data_allocation(SOURCE_KERNEL[1]) < len(payload) <= RELOCATION_SECTORS * DATA_SECTOR:
        raise ValueError("relocated KERNEL must grow beyond its old allocation and fit 12 sectors")
    count = data_allocation(len(payload)) // DATA_SECTOR
    originals = relocation_sectors(disc, RELOCATION_START, count)
    if disc.directory(*disc.root["INIT"]).get("KERNEL.BIN") != SOURCE_KERNEL:
        raise ValueError("unexpected source KERNEL allocation")
    directory_lba, directory_length = disc.root["INIT"]
    directory = bytearray(disc.read(directory_lba, directory_length))
    entries = [(offset, record) for offset, name, record in directory_records(directory)
               if name == "KERNEL.BIN"]
    if len(entries) != 1:
        raise ValueError("expected one source KERNEL directory entry")
    at, record = entries[0]
    if (record[1] or record[25] & 0x82 or record[26] or record[27]
            or unpack_from(">I", record, 6)[0] != SOURCE_KERNEL[0]
            or unpack_from(">I", record, 14)[0] != SOURCE_KERNEL[1]):
        raise ValueError("unexpected source KERNEL directory format")
    pack_into("<I", directory, at + 2, RELOCATION_START)
    pack_into(">I", directory, at + 6, RELOCATION_START)
    pack_into("<I", directory, at + 10, len(payload))
    pack_into(">I", directory, at + 14, len(payload))
    yamada_lba, source = disc.file("INIT", "YAMADA.BIN")
    if len(source) < 24 or unpack_from("<II", source, 16) != SOURCE_KERNEL:
        raise ValueError("unexpected YAMADA KERNEL LBA/length pair")
    yamada = bytearray(source)
    pack_into("<II", yamada, 16, RELOCATION_START, len(payload))

    records = bytearray()
    for i, original in enumerate(originals):
        lba = RELOCATION_START + i
        block = payload[i * DATA_SECTOR:(i + 1) * DATA_SECTOR].ljust(DATA_SECTOR, b"\0")
        revised = form1_sector(lba, block)
        for offset in range(16, RAW_SECTOR, 255):
            after = revised[offset:offset + 255]
            if original[offset:offset + len(after)] != after:
                records.extend(pack("<QB", lba * RAW_SECTOR + offset, len(after)) + after)
    records.extend(ppf_records(disc, directory_lba, directory))
    records.extend(ppf_records(disc, yamada_lba, yamada))
    return records
