import json
from os import replace
from os.path import relpath
from pathlib import Path
from tempfile import NamedTemporaryFile

from build import stage
from common.disc import Disc, PatchedDisc, image_path
from common.paths import EDITED
from font.psx_pages import dialogue_source
from graphics.workspace import changed_manifests


RELEASE = "빌드 결과"


def inputs(project):
    pipeline = project / "Pipeline"
    edited = pipeline / EDITED
    fields = sorted((edited / "FIELD").glob("*.DAT.json"))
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


def publish(prepared, output):
    files = {}
    playlist = []
    if getattr(prepared, "font_track", b""):
        from font.name_build import FONT_FILE
        files[FONT_FILE] = prepared.font_track
    for number, (source, records) in prepared.items():
        stem = f"{stage.STEM}-Disc{number}"
        overlay = stage.PPF_HEADER + records
        with source.open("rb") as stream:
            disc = PatchedDisc(stream, overlay)
            for lba in disc.changes:
                disc.sector(lba)
            stage.opening.verify_output(disc.file("FIELD", stage.opening.NAME)[1])
        cue = f'FILE "{relpath(source.resolve(), output.resolve())}" BINARY\n  TRACK 01 MODE2/2352\n    INDEX 01 00:00:00\n'
        if getattr(prepared, "font_track", b""):
            from font.name_build import cue_tail
            cue += cue_tail(source)
        files[f"{stem}.ppf"] = overlay
        files[f"{stem}.cue"] = cue.encode("utf-8")
        playlist.append(f"{stem}.cue")
    m3u = f"{stage.STEM}.m3u"
    files[m3u] = ("\n".join(playlist) + "\n").encode("utf-8")
    output.mkdir(parents=True, exist_ok=True)
    for filename, data in files.items():
        replace_file(output / filename, data)
    stage.verify(prepared, output, ppf=True)
    if getattr(prepared, "name_metadata", []):
        project = next(iter(prepared.values()))[0].parent.parent
        report = project / "Pipeline" / "검수·보관" / "2350자-자판-빌드-검증.json"
        replace_file(report, (json.dumps({"published": True, "discs": prepared.name_metadata},
                                        ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
    return output / m3u


def prepare(project):
    prepared = stage.prepare(project, **inputs(project))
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
        delta, frames = prepare_patch(source, work, DEFAULT_JPSXDEC, stage.PPF_HEADER + records, manifest)
        records.extend(delta)
        print(f"Disc {disc} {manifest['asset']}: {frames} edited frames")
    from video import media

    for path in sorted((pipeline / EDITED / "MOVIE").rglob(media.MANIFEST)):
        work = path.parent
        if not any(media.inputs(work)):
            continue
        manifest = json.loads(path.read_text(encoding="utf-8"))
        disc = manifest["disc"]
        source, records = prepared[disc]
        delta, frames = media.patch(source, work, stage.PPF_HEADER + records, manifest)
        records.extend(delta)
        print(f"Disc {disc} {manifest['asset']}: {frames} edited frames")
    return prepared


def build(project):
    return publish(prepare(project), project / RELEASE)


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
