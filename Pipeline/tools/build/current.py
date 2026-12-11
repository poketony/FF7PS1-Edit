import json
import sqlite3
from collections import defaultdict
from os import replace
from os.path import relpath
from pathlib import Path
from tempfile import NamedTemporaryFile, mkdtemp

from build import stage
from build.cache import BuildCache, NAME, build_lock, inputs_snapshot, key, movie_tool_key
from build.log import build_log, phase
from common.disc import DATA_SECTOR, Disc, PatchedDisc, image_path
from common.paths import EDITED
from font.psx_pages import dialogue_source
from graphics.workspace import changed_manifests
from text.workspace import UNUSED_FIELD, field_paths


RELEASE = "빌드 결과"


def inputs(project):
    pipeline = project / "Pipeline"
    edited = pipeline / EDITED
    fields = field_paths(edited / "FIELD")
    unused = edited / "FIELD" / UNUSED_FIELD
    if unused.is_file():
        fields.append(unused)
    if not fields:
        raise ValueError(f"missing field dialogue inputs in {edited / 'FIELD'}")
    graphics = sorted(edited.rglob("edits.json"))
    graphics.extend(changed_manifests(edited))
    return {
        "reviewed_dialogue": True,
        "default_names": True,
        "field_edits": fields,
        "scene_edits": edited / "BATTLE" / "SCENE.BIN.json",
        "world_edits": edited / "WORLD" / "WORLD.BIN.json",
        "kernel_edits": edited / "INIT" / "KERNEL.BIN.json",
        "chocobo_edits": edited / "MINI" / "CHOCOBO.BIN.json",
        "graphics_edits": graphics,
        "font_source": dialogue_source(pipeline),
    }


def replace_file(path, data):
    with NamedTemporaryFile(dir=path.parent, prefix=f".{path.name}.", delete=False) as stream:
        pending = Path(stream.name)
        try:
            stream.write(data)
            stream.close()
            replace(pending, path)
        finally:
            stream.close()
            pending.unlink(missing_ok=True)


def verify_overlay(source, overlay, number, cache=None):
    with (cache.open_source(source, number) if cache else source.open("rb")) as stream:
        disc = PatchedDisc(stream, overlay)
        if cache is None:
            for lba in disc.changes:
                disc.sector(lba)
        else:
            # Each cached check covers these exact patch bytes on this exact source.
            # PatchedDisc still verifies relocated sectors when it opens the disc.
            groups = defaultdict(list)
            for lba, changes in disc.changes.items():
                if lba not in disc.converted:
                    groups[lba // 64].append((lba, changes))

            def verify_sectors(sectors):
                for lba, _ in sectors:
                    disc.sector(lba)

            for group, sectors in groups.items():
                stamp = key(cache.sources[number - 1], sectors)
                cache.remember("PPF 검증", (number, group), stamp, verify_sectors, sectors)
        stage.opening.verify_output(disc.file("FIELD", stage.opening.NAME)[1])


def publish(prepared, output, *, before_commit=None, cache=None):
    files = {}
    playlist = []
    if getattr(prepared, "font_track", b""):
        from font.name_build import FONT_FILE
        files[FONT_FILE] = prepared.font_track
    for number, (source, records) in prepared.items():
        stem = f"{stage.STEM}-Disc{number}"
        overlay = stage.PPF_HEADER + records
        verify_overlay(source, overlay, number, cache)
        cue = f'FILE "{relpath(source.resolve(), output.resolve())}" BINARY\n  TRACK 01 MODE2/2352\n    INDEX 01 00:00:00\n'
        if getattr(prepared, "font_track", b""):
            from font.name_build import cue_tail
            cue += cue_tail(source)
        files[f"{stem}.ppf"] = overlay
        files[f"{stem}.cue"] = cue.encode("utf-8")
        playlist.append(f"{stem}.cue")
    m3u = f"{stage.STEM}.m3u"
    files[m3u] = ("\n".join(playlist) + "\n").encode("utf-8")
    commit_release(prepared, output, files, before_commit=before_commit)
    if getattr(prepared, "name_metadata", []):
        project = next(iter(prepared.values()))[0].parent.parent
        report = project / "Pipeline" / "검수·보관" / "2350자-자판-빌드-검증.json"
        try:
            replace_file(report, (json.dumps({"published": True, "discs": prepared.name_metadata},
                                            ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
        except OSError as error:
            print(f"경고 | 실행판 교체 완료 후 검증 기록을 저장하지 못했습니다: {error}", flush=True)
    return output / m3u



def commit_release(prepared, output, files, *, before_commit=None, populate=None):
    """Verify the staged files at the same directory depth, then install with rollback."""
    output.parent.mkdir(parents=True, exist_ok=True)
    staging = Path(mkdtemp(prefix=".ff7-publish-", dir=output.parent))
    backups = staging / "previous"
    replaced = []
    retained = False
    had_output = output.exists()
    try:
        if populate is None:
            for filename, data in files.items():
                (staging / filename).write_bytes(data)
            stage.verify(prepared, staging, ppf=True)
        else:
            populate(staging)  # Writes and verifies complete images before installation.
        if before_commit is not None:
            before_commit()
        output.mkdir(exist_ok=True)
        backups.mkdir()
        try:
            for filename in files:
                pending = staging / filename
                target = output / filename
                backup = backups / filename
                had_target = target.exists()
                if had_target and populate is None and target.read_bytes() == files[filename]:
                    continue
                replaced.append((target, backup, had_target))
                if had_target:
                    replace(target, backup)
                replace(pending, target)
        except BaseException:
            try:
                for target, backup, had_target in reversed(replaced):
                    if backup.is_file():
                        replace(backup, target)
                    elif not had_target:
                        target.unlink(missing_ok=True)
                if not had_output:
                    output.rmdir()
            except OSError as rollback_error:
                retained = True
                raise ValueError(f"이전 실행판 복구가 중단됐습니다. 보관 위치: {backups}") from rollback_error
            raise
    finally:
        if not retained:
            for filename in files:
                (staging / filename).unlink(missing_ok=True)
                (backups / filename).unlink(missing_ok=True)
            if backups.is_dir():
                backups.rmdir()
            staging.rmdir()


def prepare(project, settings=None, *, cache=None, jobs=1):
    prepared = stage.prepare(project, **(settings if settings is not None else inputs(project)), cache=cache, jobs=jobs)
    pipeline = project / "Pipeline"
    movies = sorted((pipeline / EDITED / "MOVIE").rglob("movie.json"))
    for path in movies:
        work = path.parent
        if not any((work / "Edits").glob("*.png")):
            continue
        from video.stage import DEFAULT_JPSXDEC, prepare_patch

        manifest = json.loads(path.read_text(encoding="utf-8"))
        disc = manifest["disc"]
        source, records = prepared[disc]
        sources = [path, work / "source.idx", *(work / "Edits").glob("*.png")]
        delta, frames = movie_records(cache, path, source, records, manifest, sources,
                                      prepare_patch, source, work, DEFAULT_JPSXDEC,
                                      stage.PPF_HEADER + records, manifest)
        records.extend(delta)
        print(f"Disc {disc} {manifest['asset']}: {frames} edited frames")
    from video import media

    for path in sorted((pipeline / EDITED / "MOVIE").rglob(media.MANIFEST)):
        work = path.parent
        edits = tuple(p for p in media.inputs(work) if p)
        if not edits:
            continue
        manifest = json.loads(path.read_text(encoding="utf-8"))
        disc = manifest["disc"]
        source, records = prepared[disc]
        sources = [path, work / media.REFERENCE, *edits]
        delta, frames = movie_records(cache, path, source, records, manifest, sources,
                                      media.patch, source, work, stage.PPF_HEADER + records, manifest)
        records.extend(delta)
        print(f"Disc {disc} {manifest['asset']}: {frames} edited frames")
    return prepared


def movie_records(cache, path, source, records, manifest, sources, build, *args):
    if cache is None:
        return build(*args)
    from video import media
    from video import stage as video_stage

    # Even a cached movie must not overlap a patch already queued for its extent.
    asset, number = manifest["asset"], manifest["disc"]
    with source.open("rb") as stream:
        start, size = video_stage.movie_entries(Disc(stream))[asset]
        occupied = PatchedDisc(stream, stage.PPF_HEADER + records).changes
    if start != manifest["lba"] or any(start <= lba < start + size // DATA_SECTOR for lba in occupied):
        raise ValueError(f"{asset}: the original movie extent changed or is already patched")
    version = key(cache.sources[number - 1], movie_tool_key(media, video_stage), cache.files(sources))
    return cache.remember("영상", str(path), version, build, *args)


def build(project, *, full=False, jobs=1):
    pipeline = project / "Pipeline"
    output = project / RELEASE
    with build_lock(pipeline / (NAME + ".lock")), build_log(pipeline, full) as log:
        with BuildCache(project, full=full, log=log) as cache:
            with phase("입력 확인"):
                settings = inputs(project)
                stamp = inputs_snapshot(project, settings, cache)
                cache.changed_inputs(stamp)
            if not full and cache.is_current(stamp, output):
                print("변경된 빌드 입력이 없습니다. 기존 실행판을 사용합니다.")
                return output / f"{stage.STEM}.m3u"
            with phase("자산 생성과 디스크 조립"):
                if jobs > 1:
                    print(f"디스크 병렬 작업 | 최대 {jobs}장", flush=True)
                prepared = prepare(project, settings, cache=cache, jobs=jobs)
            def verify_current_inputs():
                if stamp != inputs_snapshot(project, inputs(project), cache) or not cache.stable():
                    raise ValueError("빌드 중 편집 파일이 바뀌었습니다. 저장을 마친 뒤 다시 빌드하세요.")

            with phase("실행판 검증과 교체"):
                result = publish(prepared, output, before_commit=verify_current_inputs, cache=cache)
            from font.name_build import FONT_FILE
            from text.field_notes import refresh_build_sizes

            try:
                updated = refresh_build_sizes(settings["field_edits"], getattr(prepared, "window_sizing", {}), cache)
                if updated:
                    print(f"대사창 크기 안내 갱신: {updated}개 파일")
                    if cache.stable():
                        stamp = inputs_snapshot(project, settings, cache)
            except (OSError, ValueError) as error:
                print(f"경고 | 실행판 교체 후 대사창 크기 안내를 갱신하지 못했습니다: {error}", flush=True)

            names = [FONT_FILE, result.name]
            names.extend(f"{stage.STEM}-Disc{number}.{extension}"
                         for number in prepared for extension in ("cue", "ppf"))
            try:
                if cache.stable():
                    cache.published(stamp, output, names)
            except (OSError, sqlite3.Error) as error:
                print(f"경고 | 실행판 교체 완료 후 캐시 배포 기록을 저장하지 못했습니다: {error}", flush=True)
            for kind in sorted(cache.hits.keys() | cache.misses.keys()):
                print(f"{kind}: 새로 처리 {cache.misses[kind]}, 재사용 {cache.hits[kind]}")
            for kind, count in sorted(cache.shared_hits.items()):
                print(f"{kind}: 이번 실행의 동일 입력 재사용 {count}건")
            for reason, count in cache.reasons.items():
                print(f"  {reason}: {count}")
            return result


def extract_original(project, number, name, japanese):
    path = Path(name.upper().replace("\\", "/"))
    parts = path.parts
    if path.is_absolute() or len(parts) not in (1, 2) or ".." in parts or any(":" in part for part in parts):
        raise ValueError("use a disc path such as FIELD/MD1_1.DAT")
    directory = None if len(parts) == 1 or parts[0] == "ROOT" else parts[0]
    folder = "OriginalROM-JP" if japanese else "OriginalROM"
    with image_path(project / folder, number).open("rb") as stream:
        disc = Disc(stream)
        if directory == "MOVIE" and path.suffix in (".MOV", ".STR"):
            from video.stage import movie_data

            _, contents = movie_data(disc, parts[-1])
        else:
            _, contents = disc.file(directory, parts[-1])
    output = project / "Pipeline" / "원본자료" / ("일판" if japanese else "기존한글판") / f"Disc{number}" / (directory or "ROOT") / parts[-1]
    if output.exists():
        if output.read_bytes() != contents:
            raise ValueError(f"existing source copy differs: {output}")
    else:
        output.parent.mkdir(parents=True, exist_ok=True)
        with output.open("xb") as stream:
            stream.write(contents)
    return output
