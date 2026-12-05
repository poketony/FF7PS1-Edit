import argparse
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed
from fractions import Fraction
from hashlib import file_digest, sha256
import json
from html import escape
from os import startfile
from pathlib import Path
import re
from shutil import copyfile, which
from subprocess import CalledProcessError, run
import sys
from tempfile import TemporaryDirectory

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from common.disc import Disc, image_path
from common.paths import EDITED
from video import stage


MANIFEST = "영상.json"
REFERENCE = "한글패치판.mp4"
JAPANESE = "일판.mp4"
SUBTITLES = "자막.srt"
VIDEO_NAMES = ("수정본.mp4", "수정본.mov", "수정본.mkv", "편집본.mp4", "편집본.mov", "편집본.mkv")
LOCAL_FFMPEG = Path(__file__).with_name("ffmpeg") / "ffmpeg.exe"


def ffmpeg_path():
    return str(LOCAL_FFMPEG) if LOCAL_FFMPEG.is_file() else which("ffmpeg")


def ffmpeg(folder, *args, level="error"):
    executable = ffmpeg_path()
    if executable is None:
        raise ValueError("FFmpeg이 필요합니다. Pipeline/tools/video/ffmpeg의 실행 파일을 확인하세요")
    command = [executable, "-hide_banner", "-nostdin", "-loglevel", level, *map(str, args)]
    result = run(command, cwd=folder, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if result.returncode:
        raise ValueError("FFmpeg 처리 실패: " + (result.stderr.strip() or str(result.returncode)))
    return result.stderr


def inputs(work):
    videos = [work / name for name in VIDEO_NAMES if (work / name).is_file()]
    if len(videos) > 1:
        raise ValueError(f"{work}: 편집본 영상은 한 파일만 둡니다")
    subs = work / SUBTITLES
    return (videos[0] if videos else None), (subs if subs.is_file() else None)


def timing(index):
    video, _ = stage.video_items(index)
    speed = int(video.get("Disc Speed", 2))
    rate = Fraction(75 * speed) / Fraction(video["Sectors/Frame"])
    if not 1 <= rate <= 60:
        raise ValueError("원본 영상의 프레임 속도를 확인할 수 없습니다")
    return video, speed, rate


def index_movie(source, asset, scratch):
    with source.open("rb") as stream:
        lba, raw = stage.movie_data(Disc(stream), asset)
    encoded = scratch / "source.str"
    index = scratch / "source.idx"
    encoded.write_bytes(raw)
    stage.run_decoder(stage.DEFAULT_JPSXDEC, scratch, "-f", encoded, "-x", index)
    video, _, rate = timing(index)
    bounds = re.fullmatch(r"(\d+)-(\d+)", video["Header Frames"])
    frames = int(video["Frame Count"])
    if not bounds or int(bounds[2]) - int(bounds[1]) + 1 != frames:
        raise ValueError("원본 영상의 프레임 번호를 확인할 수 없습니다")
    return {"asset": asset, "lba": lba, "sha256": sha256(raw).hexdigest(), "item": video["#"],
            "frames": frames, "first_header_frame": int(bounds[1]),
            "dimensions": list(map(int, video["Dimensions"].split("x"))), "fps": str(rate)}


def decode_movie(scratch, manifest):
    stage.run_decoder(stage.DEFAULT_JPSXDEC, scratch, "-f", scratch / "source.str",
                      "-x", scratch / "source.idx", "-i", manifest["item"], "-vf", "avi:rgb",
                      "-num", "Index", "-start", manifest["first_exported"], "-end", manifest["last_exported"])
    result, = scratch.glob("*.avi")
    return result


def select_clip(manifest):
    rate = Fraction(manifest["fps"])
    first, last = manifest["first_exported"], manifest["last_exported"]
    timeline = f"settb=expr={1/rate},setpts=N"
    if first == 0 and last == manifest["frames"] - 1:
        return timeline
    # jPSXdec AVI keeps original timestamps and can prefix a sparse clip with a blank frame.
    start, end = (Fraction(first) - Fraction(1, 4)) / rate, (Fraction(last) + Fraction(3, 4)) / rate
    return f"select='gte(t,{float(start):.10f})*lt(t,{float(end):.10f})'," + timeline


def verify_video(path, frames, rate, dimensions):
    info = ffmpeg(path.parent, "-i", path, "-map", "0:v:0", "-an", "-vf", "showinfo", "-progress", "pipe:2",
                  "-f", "null", "NUL", level="info")
    count = re.findall(r"^frame=(\d+)$", info, re.MULTILINE)
    size = re.search(r" n:\s*0 .*? s:(\d+)x(\d+) ", info)
    timing = re.search(r"config in time_base: [^,]+, frame_rate: (\d+/[1-9]\d*)", info)
    if (not count or int(count[-1]) != frames or not size or [int(size[1]), int(size[2])] != dimensions
            or not timing or Fraction(timing[1]) != rate):
        raise ValueError(f"{path.name}: 원본 {frames}프레임/{dimensions}/{rate}FPS, "
                         f"변환본 {count[-1] if count else '?'}프레임/"
                         f"{size.groups() if size else '?'}/{timing[1] if timing else '?'}FPS")


def prepare(project, number, asset, start, end, output, japanese=False):
    if ffmpeg_path() is None:
        raise ValueError("FFmpeg이 필요합니다. Pipeline/tools/video/ffmpeg의 실행 파일을 확인하세요")
    if output.exists() and not (output / MANIFEST).is_file() and any(output.iterdir()):
        raise ValueError(f"{output}: 이미 다른 자료가 있는 폴더입니다")
    source = image_path(project / ("OriginalROM-JP" if japanese else "OriginalROM"), number)
    with TemporaryDirectory(prefix="ff7-export-") as temporary:
        scratch = Path(temporary)
        manifest = index_movie(source, asset, scratch)
        last = manifest["frames"] - 1 if end is None else end
        if not 0 <= start <= last < manifest["frames"]:
            raise ValueError(f"영상 구간은 0~{manifest['frames'] - 1} 안에서 선택하세요")
        manifest.update(disc=number, japanese=japanese, first_exported=start, last_exported=last)
        avi = decode_movie(scratch, manifest)
        rate, count = Fraction(manifest["fps"]), last - start + 1
        output.mkdir(parents=True, exist_ok=True)
        pending = scratch / "output.mp4"
        ffmpeg(scratch, "-i", avi, "-map", "0:v:0", "-map", "0:a?", "-vf", select_clip(manifest),
               "-af", f"atrim=start={float(Fraction(start)/rate):.10f}:duration={float(Fraction(count)/rate):.10f},asetpts=PTS-STARTPTS",
               "-frames:v", count, "-fps_mode", "cfr", "-r", str(rate),
               "-c:v", "libx264", "-crf", 15, "-pix_fmt", "yuv420p", "-c:a", "aac", "-movflags", "+faststart", pending)
        verify_video(pending, count, rate, manifest["dimensions"])
        manifest["format_version"] = 2
        copyfile(pending, output / REFERENCE)
        (output / MANIFEST).write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(output / REFERENCE)
    return output


def prepare_japanese_reference(project, number, asset, output, manifest):
    with image_path(project / "OriginalROM-JP", number).open("rb") as handle:
        _, raw = stage.movie_data(Disc(handle), asset)
    different = sha256(raw).hexdigest() != manifest["sha256"]
    if not (output / JAPANESE).is_file():
        if different:
            with TemporaryDirectory(prefix="ff7-jp-reference-") as root:
                temporary = Path(root) / "movie"
                prepare(project, number, asset, manifest["first_exported"], manifest["last_exported"], temporary, japanese=True)
                copyfile(temporary / REFERENCE, output / JAPANESE)
        else:
            copyfile(output / REFERENCE, output / JAPANESE)
    return different


def prepare_all(project):
    output = project / "Pipeline" / EDITED / "MOVIE"
    groups = defaultdict(list)
    for number, asset, _, _ in stage.movie_inventory(project):
        with image_path(project / "OriginalROM", number).open("rb") as handle:
            lba, raw = stage.movie_data(Disc(handle), asset)
        groups[sha256(raw).hexdigest()].append((number, asset, lba))
    total = sum(len(group) for group in groups.values())

    def export_group(checksum, group):
        number, asset, _ = group[0]
        folder = output / asset / f"Disc{number}"
        plan = folder / MANIFEST
        ready = json.loads(plan.read_text(encoding="utf-8")) if plan.is_file() else {}
        if (ready.get("sha256") != checksum or ready.get("format_version") != 2 or not (folder / REFERENCE).is_file()
                or ready.get("first_exported") != 0 or ready.get("last_exported") != ready.get("frames", 0) - 1):
            prepare(project, number, asset, 0, None, folder)
        result = []
        for n, name, lba in group:
            target = output / name / f"Disc{n}"
            if target != folder:
                target.mkdir(parents=True, exist_ok=True)
                manifest = json.loads((folder / MANIFEST).read_text(encoding="utf-8"))
                manifest.update(disc=n, asset=name, lba=lba)
                target_plan = target / MANIFEST
                ready = json.loads(target_plan.read_text(encoding="utf-8")) if target_plan.is_file() else {}
                if ready.get("format_version") != 2 or not (target / REFERENCE).exists():
                    copyfile(folder / REFERENCE, target / REFERENCE)
                    target_plan.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            info = json.loads((target / MANIFEST).read_text(encoding="utf-8"))
            different = prepare_japanese_reference(project, n, name, target, info)
            result.append({"disc": n, "asset": name, "folder": target.relative_to(output).as_posix(),
                           "frames": info["last_exported"] - info["first_exported"] + 1,
                           "fps": info["fps"], "japanese_differs": different})
        return result

    results, failures = [], []
    with ThreadPoolExecutor(max_workers=2) as jobs:
        pending = {jobs.submit(export_group, checksum, group): group for checksum, group in groups.items()}
        for task in as_completed(pending):
            try:
                result = task.result()
                results.extend(result)
                print(f"영상 준비 {len(results)}/{total} · {result[0]['asset']}", flush=True)
            except Exception as exc:
                failures.append(f"{pending[task][0][:2]} · {exc}")
                print(f"영상 준비 실패 · {failures[-1]}", flush=True)
    results.sort(key=lambda row: (row["disc"], row["asset"]))
    report = {"total": total, "videos": results, "failures": failures}
    (output / "영상 목록.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    rows = []
    for item in results:
        name, location = escape(item["asset"]), escape(item["folder"], quote=True)
        seconds = float(Fraction(item["frames"]) / Fraction(item["fps"]))
        jp = f'<a href="{location}/일판.mp4">일판 원본</a>'
        rows.append(f'<tr><td>{item["disc"]}</td><td>{name}</td><td>{int(seconds)//60}:{int(seconds)%60:02d}</td>'
                    f'<td><a href="{location}/한글패치판.mp4">한글패치판 원본</a></td><td>{jp}</td>'
                    f'<td><a href="{location}/">수정본 저장 폴더</a></td></tr>')
    html = ('<!doctype html><meta charset="utf-8"><title>FF7 영상 목록</title>'
            '<style>body{font:16px/1.6 system-ui;margin:28px}table{border-collapse:collapse}td,th{padding:5px 18px;border-bottom:1px solid #ccc;text-align:left}</style>'
            f'<h1>FF7 영상 목록</h1><p>세 디스크 영상 {len(results)}/{total}개. 양쪽 원본을 보고 같은 폴더에 수정본.mp4 또는 자막.srt를 저장한다.</p>'
            '<table><thead><tr><th>디스크</th><th>영상</th><th>길이</th><th>기존 한글판</th><th>일판 비교</th><th>저장 위치</th></tr></thead><tbody>'
            + ''.join(rows) + '</tbody></table>')
    (output / "영상 목록.html").write_text(html, encoding="utf-8")
    if failures:
        raise ValueError("\n".join(failures))
    return report


def timecode(frame, rate):
    seconds = float(Fraction(frame) / rate)
    minutes, seconds = divmod(seconds, 60)
    return f"{int(minutes):02d}:{seconds:06.3f}"


def patch(source, work, previous, manifest):
    edited, subs = inputs(work)
    if not edited and not subs:
        return bytearray(), 0
    if edited and not subs and (work / REFERENCE).is_file():
        with edited.open("rb") as new, (work / REFERENCE).open("rb") as old:
            if file_digest(new, "sha256").digest() == file_digest(old, "sha256").digest():
                return bytearray(), 0

    first, last = manifest["first_exported"], manifest["last_exported"]
    rate = Fraction(manifest["fps"])
    with TemporaryDirectory(prefix="ff7-video-") as pending:
        scratch = Path(pending)
        original = index_movie(source, manifest["asset"], scratch)
        if any(original[key] != manifest[key] for key in ("sha256", "lba", "frames", "dimensions", "fps")):
            raise ValueError(f"{manifest['asset']}: 편집용 영상을 준비한 원본과 디스크가 다릅니다")
        avi = decode_movie(scratch, manifest)
        raw_original = scratch / "original.rgb"
        ffmpeg(scratch, "-i", avi, "-vf", select_clip(manifest), "-an", "-fps_mode", "passthrough",
               "-pix_fmt", "rgb24", "-f", "rawvideo", raw_original)
        if edited:
            args = ["-i", edited, "-map", "0:v:0"]
        else:
            args = ["-f", "rawvideo", "-pixel_format", "rgb24", "-video_size", "x".join(map(str, manifest["dimensions"])),
                    "-framerate", str(rate), "-i", raw_original]
        filters = ["showinfo"]
        if subs:
            copyfile(subs, scratch / "subtitles.srt")
            filters.append("subtitles=subtitles.srt:force_style='FontName=Malgun Gothic,FontSize=18,Outline=1,MarginV=12'")
        raw_edited = scratch / "edited.rgb"
        info = ffmpeg(scratch, *args, "-vf", ",".join(filters), "-an", "-fps_mode", "passthrough",
                      "-frames:v", last - first + 2, "-pix_fmt", "rgb24", "-f", "rawvideo", raw_edited, level="info")
        size = re.search(r" n:\s*0 .*? s:(\d+)x(\d+) ", info)
        if not size or [int(size[1]), int(size[2])] != manifest["dimensions"]:
            raise ValueError(f"{manifest['asset']}: 원본 영상 해상도를 유지하세요")
        if edited:
            detected = re.search(r"config in time_base: [^,]+, frame_rate: (\d+/[1-9]\d*)", info)
            if detected and abs(Fraction(detected[1]) - rate) > Fraction(1, 20):
                raise ValueError(f"{edited.name}: 원본과 같은 프레임 속도로 내보내세요 ({rate} FPS)")
        frame_size = manifest["dimensions"][0] * manifest["dimensions"][1] * 3
        count = last - first + 1
        if raw_original.stat().st_size != frame_size * count:
            raise ValueError(f"{manifest['asset']}: 디스크 영상의 타이밍을 원본 프레임 수와 대조하지 못했습니다")
        if raw_edited.stat().st_size != frame_size * count:
            raise ValueError(f"{edited.name if edited else subs.name}: 원본과 같은 {count}프레임으로 저장하세요")
        edits = scratch / "Edits"
        edits.mkdir()
        with raw_original.open("rb") as before, raw_edited.open("rb") as after:
            for n in range(first, last + 1):
                old, new = before.read(frame_size), after.read(frame_size)
                if old != new:
                    Image.frombytes("RGB", tuple(manifest["dimensions"]), new).save(edits / f"{n:06d}.png")
        if not any(edits.iterdir()):
            return bytearray(), 0
        try:
            return stage.prepare_patch(source, scratch, stage.DEFAULT_JPSXDEC, previous, manifest)
        except (ValueError, CalledProcessError) as exc:
            detail = str(exc)
            log = scratch / "replace.log"
            if isinstance(exc, CalledProcessError) and log.is_file():
                detail = "\n".join(log.read_text(encoding="utf-8", errors="replace").splitlines()[-6:]) or detail
            frame = re.search(r"frame (\d+)", detail, flags=re.IGNORECASE)
            location = f" {timecode(int(frame[1]) - manifest['first_header_frame'], rate)}" if frame else ""
            raise ValueError(f"{manifest['asset']}{location} · {detail}") from exc


def main():
    cli = argparse.ArgumentParser(description="FF7 원본 영상을 편집기용 MP4로 준비")
    cli.add_argument("--project", type=Path, default=stage.TOOLS.parents[1])
    cli.add_argument("--disc", type=int, choices=(1, 2, 3), default=1)
    cli.add_argument("--asset")
    cli.add_argument("--all", action="store_true", help="세 디스크의 모든 영상을 한 번에 준비")
    cli.add_argument("--start", type=int, default=0)
    cli.add_argument("--end", type=int)
    cli.add_argument("--out", type=Path)
    args = cli.parse_args()
    project = args.project.resolve()
    if args.all:
        try:
            prepare_all(project)
        except (OSError, KeyError, ValueError, CalledProcessError) as exc:
            cli.exit(1, f"{exc}\n")
        return
    interactive = args.asset is None
    if interactive:
        titles = [(n, asset) for n, asset, _, _ in stage.movie_inventory(project)]
        for index, (n, asset) in enumerate(titles, 1):
            print(f"{index:3}  디스크 {n}  {asset}")
        choice = input("준비할 영상 번호를 입력하세요 (Enter로 종료): ").strip()
        if not choice:
            return
        if not choice.isdecimal() or not 1 <= int(choice) <= len(titles):
            cli.error("목록에 있는 영상 번호를 선택하세요")
        args.disc, args.asset = titles[int(choice) - 1]
    asset = args.asset.upper()
    if not re.fullmatch(r"[A-Z0-9_]+\.(MOV|STR)", asset):
        cli.error("디스크의 MOV 또는 STR 파일명을 입력하세요")
    output = args.out or project / "Pipeline" / EDITED / "MOVIE" / asset / f"Disc{args.disc}"
    try:
        if not (interactive and (output / MANIFEST).is_file() and (output / REFERENCE).is_file()):
            prepare(project, args.disc, asset, args.start, args.end, output.resolve())
        manifest = json.loads((output / MANIFEST).read_text(encoding="utf-8"))
        prepare_japanese_reference(project, args.disc, asset, output, manifest)
        if interactive:
            startfile(output.resolve())
    except (OSError, KeyError, ValueError, CalledProcessError) as exc:
        cli.exit(1, f"{exc}\n")


if __name__ == "__main__":
    main()
