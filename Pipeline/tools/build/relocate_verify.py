"""Narrow, in-memory KERNEL relocation checks; never create a BIN or publish a PPF."""
import argparse
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from struct import pack, pack_into, unpack_from
import sys

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from build.relocate import SOURCE_KERNEL, kernel_records
from build.stage import PPF_HEADER
from common.disc import (
    DATA_SECTOR, EDC, RAW_SECTOR, RELOCATION_START, Disc, PatchedDisc,
    checksummed_sector, data_allocation, directory_records, empty_form2_sector,
    form1_sector, image_path, iso_extents, relocation_sectors, source_number, unoccupied_span,
)


def rejected(action):
    try:
        action()
    except ValueError:
        return
    raise AssertionError("unsafe relocation input was accepted")


def snapshot(disc):
    root = unpack_from("<I4xI", disc.read(16, DATA_SECTOR), 158)
    pending = [("ROOT", *root)]
    result = {}
    while pending:
        parent, start, length = pending.pop()
        result[parent] = (start, length, 2)
        for _, name, record in directory_records(disc.read(start, length)):
            address, size = unpack_from("<I4xI", record, 2)
            label = parent + "/" + name
            result[label] = (address, size, record[25])
            if record[25] & 2:
                pending.append((label, address, size))
    return result


def sectors_as_records(lba, raw):
    return b"".join(pack("<QB", lba * RAW_SECTOR + at, len(raw[at:at + 255])) + raw[at:at + 255]
                    for at in range(16, RAW_SECTOR, 255))


def negatives(disc, overlay):
    disc.stream.seek(RELOCATION_START * RAW_SECTOR)
    blank = disc.stream.read(RAW_SECTOR)
    nonempty = bytearray(blank)
    nonempty[24] = 1
    edc = 0
    for byte in nonempty[16:2348]:
        edc = (edc >> 8) ^ EDC[(edc ^ byte) & 0xff]
    pack_into("<I", nonempty, 2348, edc)
    rejected(lambda: empty_form2_sector(nonempty, RELOCATION_START))
    bad_edc = bytearray(blank)
    bad_edc[2348] ^= 1
    rejected(lambda: empty_form2_sector(bad_edc, RELOCATION_START))
    bad_bcd = bytearray(blank)
    bad_bcd[12] ^= 1
    rejected(lambda: empty_form2_sector(bad_bcd, RELOCATION_START))
    bad_duplicate = bytearray(blank)
    bad_duplicate[20] ^= 1
    rejected(lambda: empty_form2_sector(bad_duplicate, RELOCATION_START))
    rejected(lambda: source_number(BytesIO(b"not a source ROM")))
    rejected(lambda: unoccupied_span(disc, SOURCE_KERNEL[0], 1))
    rejected(lambda: unoccupied_span(disc, 16, 1))
    path = next((start, stop) for start, stop, label in iso_extents(disc) if label == "path table")
    rejected(lambda: unoccupied_span(disc, path[0], path[1] - path[0]))
    rejected(lambda: relocation_sectors(disc, RELOCATION_START + 12, 1))
    rejected(lambda: relocation_sectors(disc, RELOCATION_START, 13))
    rejected(lambda: kernel_records(disc, bytes(24577)))
    rejected(lambda: kernel_records(disc, bytes(data_allocation(SOURCE_KERNEL[1]))))
    for offset in range(16):
        records = pack("<QB", RELOCATION_START * RAW_SECTOR + offset, 1) + blank[offset:offset + 1]
        rejected(lambda records=records: PatchedDisc(disc.stream, PPF_HEADER + records))
    for lba in (SOURCE_KERNEL[0], RELOCATION_START + 12):
        records = pack("<QB", lba * RAW_SECTOR + 16, 1) + b"\0"
        rejected(lambda records=records: PatchedDisc(disc.stream, PPF_HEADER + records))
    partial = pack("<QB", RELOCATION_START * RAW_SECTOR + 16, 8) + b"\0\0\x08\0" * 2
    rejected(lambda: PatchedDisc(disc.stream, PPF_HEADER + partial))
    converted = PatchedDisc(disc.stream, overlay)
    maximum = converted.file("INIT", "KERNEL.BIN")[1].ljust(12 * DATA_SECTOR, b"\x5a")
    full = PatchedDisc(disc.stream, PPF_HEADER + kernel_records(disc, maximum))
    assert full.file("INIT", "KERNEL.BIN") == (RELOCATION_START, maximum)
    assert len(full.converted) == 12
    broken = bytearray(converted.sector(RELOCATION_START))
    broken[2072] ^= 1
    rejected(lambda: PatchedDisc(disc.stream, overlay + sectors_as_records(RELOCATION_START, broken)))
    malformed = bytearray(converted.sector(RELOCATION_START))
    malformed[16] = malformed[20] = 1
    malformed = checksummed_sector(malformed)
    rejected(lambda: PatchedDisc(disc.stream, overlay + sectors_as_records(RELOCATION_START, malformed)))
    return {
        "pristine_source_hash": True,
        "occupied_file_system_and_path_table": True,
        "nonempty_form2_with_valid_edc": True,
        "invalid_form2_edc_bcd_duplicate_header": True,
        "header_bytes_0_through_15": 16,
        "outside_reserved_gap_and_capacity": True,
        "maximum_12_sector_payload_roundtrip": True,
        "incomplete_conversion": True,
        "invalid_converted_edc": True,
        "noncanonical_subheader_even_with_valid_checksums": True,
    }


def verify(project):
    results = []
    rejections = None
    release_hashes = {}
    for number in (1, 2, 3):
        path = image_path(project / "OriginalROM", number)
        release = project / "빌드 결과" / f"FF7-Korean-Revision-Disc{number}.ppf"
        existing = release.read_bytes()
        release_hashes[number] = sha256(existing).hexdigest()
        with path.open("rb") as stream:
            original = Disc(stream)
            current = PatchedDisc(stream, existing)
            current_kernel = current.file("INIT", "KERNEL.BIN")[1]
            assert len(current_kernel) <= 21668
            extension = bytes((i * 13 + 7) % 256 for i in range(21668 - len(current_kernel)))
            payload = current_kernel + extension
            delta = kernel_records(original, payload)
            revised = PatchedDisc(stream, existing + delta)
            assert revised.file("INIT", "KERNEL.BIN") == (RELOCATION_START, payload)
            before, after = snapshot(current), snapshot(revised)
            assert before.keys() == after.keys()
            kernel_key = "ROOT/INIT/KERNEL.BIN"
            assert {k: v for k, v in before.items() if k != kernel_key} == {
                k: v for k, v in after.items() if k != kernel_key}
            current_yamada = current.file("INIT", "YAMADA.BIN")[1]
            expected_yamada = bytearray(current_yamada)
            pack_into("<II", expected_yamada, 16, RELOCATION_START, len(payload))
            assert revised.file("INIT", "YAMADA.BIN")[1] == expected_yamada
            for start, stop, label in iso_extents(original):
                if label == "path table":
                    assert current.read(start, (stop - start) * DATA_SECTOR) == revised.read(
                        start, (stop - start) * DATA_SECTOR)
            converted_count = data_allocation(len(payload)) // DATA_SECTOR
            assert set(revised.converted) == set(range(RELOCATION_START, RELOCATION_START + converted_count))
            for i in range(converted_count):
                block = payload[i * DATA_SECTOR:(i + 1) * DATA_SECTOR].ljust(DATA_SECTOR, b"\0")
                assert revised.sector(RELOCATION_START + i) == form1_sector(RELOCATION_START + i, block)
            for lba in range(SOURCE_KERNEL[0], SOURCE_KERNEL[0] + data_allocation(SOURCE_KERNEL[1]) // DATA_SECTOR):
                assert revised.sector(lba) == current.sector(lba)
            for lba in revised.changes:
                raw = revised.sector(lba)
                assert raw == checksummed_sector(raw)
            if number == 1:
                rejections = negatives(original, existing + delta)
            results.append({
                "disc": number, "kernel_bytes": len(payload), "kernel_lba": RELOCATION_START,
                "converted_form1_sectors": converted_count, "iso_entries_preserved": len(before) - 1,
                "all_changed_sectors_checked": len(revised.changes),
                "delta_record_bytes": len(delta), "kernel_sha256": sha256(payload).hexdigest(),
            })
        assert sha256(release.read_bytes()).hexdigest() == release_hashes[number]
        print(f"Disc {number}: in-memory KERNEL restoration and ISO preservation passed", flush=True)
    return {
        "scope": "Current PPF plus representative 21668-byte KERNEL payload; memory only",
        "discs": results, "rejection_checks": rejections,
        "source_roms_and_release_ppfs_unchanged": True, "release_ppf_sha256": release_hashes,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", type=Path, default=Path(__file__).resolve().parents[3])
    parser.add_argument("--report", type=Path)
    args = parser.parse_args()
    report = verify(args.project)
    if args.report:
        args.report.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, ensure_ascii=True))


if __name__ == "__main__":
    main()
