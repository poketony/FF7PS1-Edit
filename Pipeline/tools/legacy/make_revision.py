"""Build local PS1 overlays for the Korean International discs in OriginalROM."""

import argparse
from contextlib import ExitStack
from hashlib import file_digest, sha256
from os.path import relpath
from pathlib import Path
from shutil import copyfile
from struct import pack, unpack_from

import lzss
from make_preview import DISCS, Disc, checksummed_sector, field_text, ppf_records


CREDITS = {
    1: ("db", "5003140019001801ac0040031d",
        "3827a1233312c15978c91e2741c49f58b9a9b339f4dad6aa6ee79597aa67a646"),
    2: ("ce", "500314001e001801a00040031d",
        "1afe3b049bfb36bd8cd5f1489aca0c6ac58d6168be26ea6872a9b338410b32aa"),
}
INTEREST = {
    1: "eae7dd2dfcb64b7be46cfabafb98e4fcb562e430093ee73f09fc1376e4906ce4fa3f2859e4fbc6066c3227de",
    2: "eae7dd2dfcb64b7be48efaba6e31e4fcb562e480093ee73f09fc1376e48ee4908ee4fa3f285ce4fbc6068e3227de",
}
# CLOUD, then "너희들 이름엔 관심 없다. / 임무가 끝나면 남이다." with the field's line controls.
INTEREST_KR = bytes.fromhex("eae7dd2dfcb64be46cfabafb98e421fb73e430793ee73ffbc18013e4fa3f2859e42a6c793ede")
CORNEO_LINES = {
    # Remake 080-SLU5B, the same bedroom confrontation and speakers.
    17: ("eae7ddd2d2fbc9a89a9bde", "eae7ddfbc9a8e4400c79de"),
    28: ("ece7ddd2d2167ae40bfa3d9a1d09de", "ece7dd0bfa3de4400c79de"),
}


def edit_field(data, disc_no, name):
    variant = min(disc_no, 2)
    field, slots = field_text(data)
    expected = [bytes(field[slot]) for slot in slots]
    bindings = {}

    if name == "MD1STIN.DAT":
        branch, sequence, digest = CREDITS[variant]
        credits_at = 28 + 0x3D4
        credits_end = credits_at + len(bytes.fromhex(sequence))
        if (field[credits_at - 1:credits_end + 2] != bytes.fromhex(branch + sequence + "f835")
                or sha256(expected[29]).hexdigest() != digest):
            raise ValueError(f"Disc {disc_no}: unexpected credits script")
        # In the unpatched Japanese script, PMVIE 0x35 follows IFUB directly.
        # JMPF resumes there, preserving the existing relative branches and script offsets.
        skip_argument = credits_end - credits_at - 1
        field[credits_at:credits_end] = bytes((0x10, skip_argument)).ljust(credits_end - credits_at, b"\x5f")
        bindings[29] = b""
    elif name == "MD1_1.DAT":
        if expected[38] != bytes.fromhex(INTEREST[variant]):
            raise ValueError(f"Disc {disc_no}: unexpected Cloud dialogue")
        bindings[38] = INTEREST_KR
        old, new = bytes.fromhex("fb5bfbd8"), bytes.fromhex("fb5b94")
        for index in (31, 32, 33, 34, 41):
            if expected[index].count(old) != (2 if index == 31 else 1):
                raise ValueError(f"Disc {disc_no}: unexpected SOLDIER wording in text {index}")
            bindings[index] = expected[index].replace(old, new)
    elif name == "NRTHMK.DAT":
        old, new = bytes.fromhex("fb325ce4a51d9b"), bytes.fromhex("fb32e45ca51d9b")
        if disc_no != 1 or expected[44].count(old) != 1:
            raise ValueError(f"Disc {disc_no}: unexpected Wedge dialogue")
        bindings[44] = expected[44].replace(old, new)
    elif name == "COLNE_6.DAT":
        for index, (old, new) in CORNEO_LINES.items():
            if expected[index] != bytes.fromhex(old):
                raise ValueError(f"Disc {disc_no}: unexpected Corneo dialogue in text {index}")
            bindings[index] = bytes.fromhex(new)
    elif name == "MDS7PLR2.DAT":
        # 機械塔 is the maintenance tower attached to the plate pillar.
        if expected[0] != bytes.fromhex("3afc05fc06fba4fba5fbc8"):
            raise ValueError(f"Disc {disc_no}: unexpected Japanese tower label")
        bindings[0] = bytes.fromhex("3ab113e471fa17fc59")
    else:
        raise ValueError(f"unexpected field {name}")

    for index, replacement in bindings.items():
        slot = slots[index]
        if len(replacement) > len(expected[index]):
            raise ValueError(f"{name} text {index} does not fit its reserved slot")
        field[slot] = replacement.ljust(len(expected[index]), b"\xff")
        expected[index] = replacement

    packed = lzss.compress(field)
    encoded = pack("<I", len(packed)) + packed
    if len(encoded) > len(data):
        raise ValueError(f"{name} no longer fits the original sector allocation")
    encoded = encoded.ljust(len(data), b"\0")
    restored, restored_slots = field_text(encoded)
    if restored != field or [restored[slot] for slot in restored_slots] != expected:
        raise ValueError(f"{name} changed bytes outside the intended field data")
    return encoded


def write_image(source, target, records):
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
    partial.rename(target)


def build(original, output, images=False):
    if output.exists():
        raise ValueError("choose a new output folder")
    generated = {}
    image_builds = []
    playlist = []
    with ExitStack() as files:
        for disc_no, digest in DISCS.items():
            [path] = original.glob(f"* (Disc {disc_no}).bin")
            stream = files.enter_context(path.open("rb"))
            if file_digest(stream, "sha256").hexdigest() != digest:
                raise ValueError(f"{path.name} is a different disc revision")
            disc = Disc(stream)
            if checksummed_sector(disc.sector(16)) != disc.sector(16):
                raise ValueError(f"Disc {disc_no}: invalid source sector checksum")
            names = ["COLNE_6.DAT", "MD1STIN.DAT", "MD1_1.DAT", "MDS7PLR2.DAT"]
            if disc_no == 1:
                names.append("NRTHMK.DAT")
            records = bytearray()
            fields = disc.directory(*disc.root["FIELD"])
            for name in sorted(names, key=lambda name: fields[name][0]):
                lba, size = fields[name]
                data = disc.read(lba, size)
                records.extend(ppf_records(disc, lba, edit_field(data, disc_no, name)))

            stem = f"FF7-Korean-Revision-Disc{disc_no}"
            if images:
                binary = f"{stem}.bin"
                image_builds.append((path, output / binary, records))
            else:
                header = b"PPF30\x02" + b"FF7 International Korean revision".ljust(50, b" ") + bytes(4)
                generated[f"{stem}.ppf"] = header + records
                binary = relpath(path.resolve(), output.resolve())
            generated[f"{stem}.cue"] = (
                f'FILE "{binary}" BINARY\n  TRACK 01 MODE2/2352\n    INDEX 01 00:00:00\n'
            ).encode("utf-8")
            playlist.append(f"{stem}.cue")

    output.mkdir(parents=True, exist_ok=False)
    for source, target, records in image_builds:
        write_image(source, target, records)
    generated["FF7-Korean-Revision.m3u"] = ("\n".join(playlist) + "\n").encode("utf-8")
    for name, contents in generated.items():
        (output / name).write_bytes(contents)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("original", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--images", action="store_true", help="write standalone BIN/CUE images")
    args = parser.parse_args()
    try:
        build(args.original, args.output, args.images)
    except (OSError, ValueError, KeyError) as error:
        parser.exit(1, f"{error}\n")
