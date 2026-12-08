
"""Make independent two-track BIN/CUE discs from the published PPF release."""
from hashlib import file_digest, sha256
from pathlib import Path
from shutil import disk_usage

from build import stage
from build.cache import NAME, build_lock, identity
from build.current import RELEASE, commit_release
from common.disc import DATA_SECTOR, RAW_SECTOR, Disc, PatchedDisc, form1_sector, image_path, open_base
from font.name_build import FONT_FILE, FONT_LBA


def cue_time(frames):
    seconds, frames = divmod(frames, 75)
    minutes, seconds = divmod(seconds, 60)
    return f"{minutes:02}:{seconds:02}:{frames:02}"


def merged_cue(source, filename):
    # Keep the virtual pregap from the working release. A single-file CUE needs
    # an explicit zero pregap for Disc 1 to prevent an implicit 150-sector gap.
    frames, remainder = divmod(source.stat().st_size, RAW_SECTOR)
    if remainder or not 0 < frames <= FONT_LBA:
        raise ValueError(f"{source.name}: 원본 섹터 개수와 글꼴 트랙 위치가 맞지 않습니다.")
    return "\n".join([f'FILE "{filename}" BINARY', "  TRACK 01 MODE2/2352",
                      "    INDEX 01 00:00:00", "  TRACK 02 MODE2/2352",
                      f"    PREGAP {cue_time(FONT_LBA - frames)}",
                      f"    INDEX 01 {cue_time(frames)}", ""])


def verify_font_track(track):
    if not track or len(track) % RAW_SECTOR:
        raise ValueError("공유 글꼴 트랙의 섹터 개수가 올바르지 않습니다.")
    for offset in range(0, len(track), RAW_SECTOR):
        sector = track[offset:offset + RAW_SECTOR]
        lba = FONT_LBA + offset // RAW_SECTOR
        if sector != form1_sector(lba, sector[24:24 + DATA_SECTOR]):
            raise ValueError(f"공유 글꼴 트랙의 섹터 주소 또는 체크섬 오류 (LBA {lba})")


def copy_span(source, write, remaining):
    while remaining:
        size = min(remaining, 4 * 1024 * 1024)
        data = source.read(size)
        if len(data) != size:
            raise ValueError("원본 디스크를 끝까지 읽을 수 없습니다.")
        write(data)
        remaining -= size


def write_disc(source, overlay, track, target, number):
    digest = sha256()
    source_size = source.stat().st_size
    with open_base(source, number) as stream, target.open("xb") as image:
        disc = PatchedDisc(stream, overlay)

        def write(data):
            image.write(data)
            digest.update(data)

        stream.seek(0)
        for lba in sorted(disc.changes):
            copy_span(stream, write, lba * RAW_SECTOR - stream.tell())
            write(disc.sector(lba))
            # Relocated sectors can come from memory without advancing the input.
            stream.seek((lba + 1) * RAW_SECTOR)
        copy_span(stream, write, source_size - stream.tell())
        write(track)
    with target.open("rb") as image:
        if target.stat().st_size != source_size + len(track) or file_digest(image, "sha256").digest() != digest.digest():
            raise ValueError(f"{target.name}: 저장한 디스크 이미지가 합성 결과와 다릅니다.")
        stage.opening.verify_output(Disc(image).file("FIELD", stage.opening.NAME)[1])


def export(project):
    release = project / RELEASE
    output = release / "최종 디스크"
    playlist = f"{stage.STEM}.m3u"
    track_file = release / FONT_FILE
    images = [f"{stage.STEM}-Disc{number}.bin" for number in (1, 2, 3)]
    cues = [str(Path(name).with_suffix(".cue")) for name in images]
    patches = [release / Path(name).with_suffix(".ppf") for name in images]
    sources = [image_path(project / "OriginalROM", number) for number in (1, 2, 3)]
    with build_lock(project / "Pipeline" / (NAME + ".lock")):
        inputs = [*sources, *patches, *(release / cue for cue in cues), track_file, release / playlist]
        if not all(path.is_file() for path in inputs):
            raise ValueError("빌드 결과에 발행된 PPF·CUE 세 장과 M3U, 공유 글꼴이 필요합니다. 빌드.cmd로 먼저 발행하세요.")
        snapshot = tuple(identity(path) for path in inputs)
        track = track_file.read_bytes()
        verify_font_track(track)
        overlays = [path.read_bytes() for path in patches]
        prepared = stage.PreparedDiscs()
        prepared.font_track = track
        for number, (source, overlay) in enumerate(zip(sources, overlays, strict=True), 1):
            prepared[number] = source, overlay[len(stage.PPF_HEADER):]
        stage.verify(prepared, release, ppf=True)
        needed = sum(source.stat().st_size + len(track) for source in sources)
        if disk_usage(release).free < needed:
            raise ValueError(f"최종 디스크를 만들려면 {needed / 1_000_000_000:.2f}GB의 여유 공간이 필요합니다.")

        def populate(staging):
            for number, (source, overlay, image, cue) in enumerate(zip(sources, overlays, images, cues, strict=True), 1):
                text = merged_cue(source, image)
                write_disc(source, overlay, track, staging / image, number)
                (staging / cue).write_text(text, encoding="ascii", newline="\n")
                print(f"Disc {number}: BIN/CUE 저장 및 이미지 검증 완료", flush=True)
            (staging / playlist).write_text("\n".join(cues) + "\n", encoding="ascii", newline="\n")

        def verify_inputs():
            if tuple(identity(path) for path in inputs) != snapshot:
                raise ValueError("최종 디스크를 만드는 동안 원본 또는 빌드 결과가 바뀌었습니다.")

        commit_release(prepared, output, (*images, *cues, playlist), before_commit=verify_inputs, populate=populate)
    return output / playlist

