import argparse
from hashlib import sha256
import json
from os.path import relpath
from pathlib import Path
import re
from struct import pack, unpack_from
import subprocess
import sys
from tempfile import NamedTemporaryFile
from xml.etree import ElementTree as xml

from PIL import Image


TOOLS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TOOLS))

from build.stage import PPF_HEADER
from common.disc import (
    DATA_SECTOR, RAW_SECTOR, SYNC, Disc, PatchedDisc, checksummed_sector, image_path, open_base,
)


DEFAULT_JPSXDEC = TOOLS / "video" / "jpsxdec" / "jpsxdec.jar"
VIDEO_MAGIC = bytes.fromhex("60010180")
BITSTREAM_MAGIC = bytes.fromhex("0038")


def movie_entries(disc):
    return disc.directory(*disc.root["MOVIE"])


def movie_data(disc, name):
    start, size = movie_entries(disc)[name]
    if not size or size % DATA_SECTOR:
        raise ValueError(f"{name}: invalid streaming extent size")
    disc.stream.seek(start * RAW_SECTOR)
    length = size // DATA_SECTOR * RAW_SECTOR
    data = disc.stream.read(length)
    if len(data) != length:
        raise ValueError(f"{name}: streaming extent exceeds the disc")
    return start, data


def run_decoder(jar, folder, *args):
    if not jar.is_file() or not jar.with_name("jpsxdec-lib.jar").is_file():
        raise ValueError("provide jpsxdec.jar and keep jpsxdec-lib.jar in the same directory")
    subprocess.run(["java", "-Djava.awt.headless=true", "-jar", str(jar), *map(str, args)],
                   cwd=folder, check=True)


def video_items(index):
    items = []
    for line in index.read_text(encoding="utf-8-sig").splitlines():
        if line.startswith("#:"):
            items.append(dict(part.split(":", 1) for part in line.split("|") if ":" in part))
    videos = [item for item in items if item.get("Type") == "Video"]
    if len(videos) != 1 or "Header Frames" not in videos[0]:
        raise ValueError("expected one FF7 video with numbered frames in the extent")
    video = videos[0]
    return video, [item["#"] for item in items if item.get("Type") == "XA"]


def movie_inventory(project):
    for number in (1, 2, 3):
        with image_path(project / "OriginalROM", number).open("rb") as stream:
            disc = Disc(stream)
            for name, (start, size) in sorted(movie_entries(disc).items()):
                if not name.endswith((".MOV", ".STR")):
                    continue
                stream.seek(start * RAW_SECTOR)
                probe = stream.read(min(32, size // DATA_SECTOR) * RAW_SECTOR)
                video = any(probe[at + 24:at + 28] == VIDEO_MAGIC for at in range(0, len(probe), RAW_SECTOR))
                if video:
                    yield number, name, start, size // DATA_SECTOR


def inventory(project):
    for number, name, start, sectors in movie_inventory(project):
        print(f"Disc {number}\t{name}\tLBA {start}\t{sectors} sectors")


def extract(project, number, name, output, jar, start, end, audio, japanese):
    folder = "OriginalROM-JP" if japanese else "OriginalROM"
    source = image_path(project / folder, number)
    with source.open("rb") as stream:
        lba, data = movie_data(Disc(stream), name)
    output.mkdir(parents=True, exist_ok=False)
    raw = output / "source.str"
    index = output / "source.idx"
    raw.write_bytes(data)
    run_decoder(jar, output, "-f", raw, "-x", index)
    video, audio_items = video_items(index)
    frames = int(video["Frame Count"])
    bounds = re.fullmatch(r"(\d+)-(\d+)", video["Header Frames"])
    if not bounds or int(bounds[2]) - int(bounds[1]) + 1 != frames:
        raise ValueError("unexpected FF7 video frame numbering")
    last = frames - 1 if end is None else end
    if not 0 <= start <= last < frames:
        raise ValueError(f"choose a zero-based frame range within 0–{frames - 1}")
    frames_dir = output / "Frames"
    frames_dir.mkdir()
    run_decoder(jar, frames_dir, "-f", raw, "-x", index, "-i", video["#"], "-vf", "png",
                "-num", "Index", "-noaud", "-start", start, "-end", last)
    numbers = set()
    for frame in frames_dir.glob("*.png"):
        match = re.search(r"\[(\d+)\]\.png$", frame.name)
        if not match:
            raise ValueError(f"unrecognized exported frame: {frame.name}")
        number_in_video = int(match[1])
        frame.rename(frames_dir / f"{number_in_video:06d}.png")
        numbers.add(number_in_video)
    if numbers != set(range(start, last + 1)):
        raise ValueError("the decoder did not export every frame in the requested interval")
    if audio:
        audio_dir = output / "Audio"
        audio_dir.mkdir()
        for item in audio_items:
            run_decoder(jar, audio_dir, "-f", raw, "-x", index, "-i", item, "-af", "wav")
    (output / "Edits").mkdir()
    manifest = {
        "disc": number, "asset": name, "japanese": japanese, "lba": lba,
        "sha256": sha256(data).hexdigest(), "item": video["#"],
        "frames": frames, "first_header_frame": int(bounds[1]),
        "dimensions": list(map(int, video["Dimensions"].split("x"))),
        "first_exported": start, "last_exported": last,
    }
    (output / "movie.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(f"{name}: exported frames {start}–{last} to {frames_dir}")


def replacement_records(original, revised, start, expected_frames):
    if len(original) != len(revised):
        raise ValueError("the edited movie no longer fits its original extent")
    records = bytearray()
    changed = set()
    for offset in range(0, len(original), RAW_SECTOR):
        old = original[offset:offset + RAW_SECTOR]
        new = revised[offset:offset + RAW_SECTOR]
        if old == new:
            continue
        chunk, count, frame, used = unpack_from("<HHII", new, 28)
        if (old[:12] != SYNC or old[15] != 2 or old[18] & 0x24 or old[24:28] != VIDEO_MAGIC
                or old[:36] != new[:36] or old[40:44] != new[40:44] or frame not in expected_frames
                or not 0 <= chunk < count or not 0 < used <= count * 2016):
            raise ValueError(f"replacement touched a non-video or unexpected sector at LBA {start + offset // RAW_SECTOR}")
        if chunk == 0 and old[58:60] != BITSTREAM_MAGIC:
            if old[98:100] != BITSTREAM_MAGIC or old[44:96] != new[44:96]:
                raise ValueError(f"frame {frame}: the FF7 camera data changed")
        if checksummed_sector(new) != new:
            raise ValueError(f"frame {frame}: invalid Mode 2 Form 1 checksum")
        changed.add(frame)
        for at in range(24, RAW_SECTOR, 255):
            block = new[at:at + 255]
            if block != old[at:at + 255]:
                records.extend(pack("<QB", start * RAW_SECTOR + offset + at, len(block)) + block)
    if changed != expected_frames:
        raise ValueError(f"no verified replacement for frame headers {sorted(expected_frames - changed)}")
    return records


def prepare_patch(source, work, jar, previous, manifest):
    if manifest["japanese"]:
        raise ValueError("exported Japanese frames are references; create the edit workspace from the Korean disc")
    with open_base(source, manifest["disc"]) as stream:
        start, original = movie_data(Disc(stream), manifest["asset"])
        if start != manifest["lba"] or sha256(original).hexdigest() != manifest["sha256"]:
            raise ValueError("movie bytes no longer match the extracted source")
        disc = PatchedDisc(stream, previous)
        end = start + len(original) // RAW_SECTOR
        if any(start <= lba < end for lba in disc.changes):
            raise ValueError("the supplied PPF already edits this movie")

    edits = xml.Element("str-replace", version="0.3")
    expected = set()
    for path in sorted((work / "Edits").glob("*.png")):
        if not re.fullmatch(r"\d{6}", path.stem):
            raise ValueError(f"{path.name}: use the same six-digit filename as the exported PNG")
        number_in_video = int(path.stem)
        if not manifest["first_exported"] <= number_in_video <= manifest["last_exported"]:
            raise ValueError(f"{path.name}: this frame was not exported into the workspace")
        with Image.open(path) as image:
            if image.format != "PNG" or list(image.size) != manifest["dimensions"]:
                raise ValueError(f"{path.name}: keep the original PNG dimensions")
            image.verify()
        xml.SubElement(edits, "replace", frame=path.stem).text = f"Edits/{path.name}"
        expected.add(number_in_video + manifest["first_header_frame"])
    if not expected:
        raise ValueError("copy the edited PNGs into Edits first")

    # jPSXdec modifies its input in place, so give it a private copy of just this extent.
    with (NamedTemporaryFile(suffix=".str", dir=work, delete_on_close=False) as scratch,
          NamedTemporaryFile(suffix=".xml", dir=work, delete_on_close=False) as replacements):
        scratch.write(original)
        xml.ElementTree(edits).write(replacements, encoding="utf-8", xml_declaration=True)
        scratch.close()
        replacements.close()
        run_decoder(jar, work, "-f", scratch.name, "-x", work / "source.idx", "-i", manifest["item"],
                    "-replaceframes", replacements.name)
        records = replacement_records(original, Path(scratch.name).read_bytes(), start, expected)
    return records, len(expected)


def patch(project, work, output, jar, overlay):
    manifest = json.loads((work / "movie.json").read_text(encoding="utf-8"))
    source = image_path(project / "OriginalROM", manifest["disc"])
    cue = output.with_suffix(".cue")
    if output.suffix.lower() != ".ppf" or output.exists() or cue.exists():
        raise ValueError("choose a new .ppf path without a sibling CUE")
    previous = overlay.read_bytes() if overlay else PPF_HEADER
    records, frames = prepare_patch(source, work, jar, previous, manifest)
    with output.open("xb") as target:
        target.write(previous + records)
    with cue.open("x", encoding="utf-8", newline="\n") as track:
        track.write(f'FILE "{relpath(source, output.parent)}" BINARY\n  TRACK 01 MODE2/2352\n    INDEX 01 00:00:00\n')
    print(f"{frames} edited frames verified in {output}")


def main():
    cli = argparse.ArgumentParser(description="Extract and patch FF7 PS1 MDEC movie frames")
    cli.add_argument("--project", type=Path, default=TOOLS.parents[1])
    cli.add_argument("--jpsxdec", type=Path, default=DEFAULT_JPSXDEC)
    commands = cli.add_subparsers(dest="command", required=True)
    commands.add_parser("list", help="list movie extents containing MDEC data")
    export = commands.add_parser("extract", help="export editable PNGs and optional XA audio WAVs")
    export.add_argument("--disc", type=int, choices=(1, 2, 3), required=True)
    export.add_argument("--asset", required=True)
    export.add_argument("--out", type=Path, required=True)
    export.add_argument("--start", type=int, default=0, help="first frame (zero-based)")
    export.add_argument("--end", type=int, help="last frame (inclusive)")
    export.add_argument("--audio", action="store_true")
    export.add_argument("--japanese", action="store_true", help="extract from the Japanese reference disc")
    build = commands.add_parser("patch", help="encode Edits PNGs into a new PPF and CUE")
    build.add_argument("--work", type=Path, required=True)
    build.add_argument("--out", type=Path, required=True)
    build.add_argument("--with-ppf", type=Path, help="include the existing PPF for this disc")
    args = cli.parse_args()
    project, jar = args.project.resolve(), args.jpsxdec.resolve()
    try:
        if args.command == "list":
            inventory(project)
        elif args.command == "extract":
            extract(project, args.disc, args.asset.upper(), args.out.resolve(), jar,
                    args.start, args.end, args.audio, args.japanese)
        else:
            patch(project, args.work.resolve(), args.out.resolve(), jar, args.with_ppf)
    except (OSError, ValueError, KeyError, subprocess.CalledProcessError) as error:
        cli.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
