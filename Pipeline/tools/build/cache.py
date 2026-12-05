"""Local cache of verified intermediate assets for the normal build."""
from collections import Counter
from hashlib import file_digest, sha256
from marshal import dumps, loads
from pathlib import Path
import sqlite3
from sys import version_info
from uuid import uuid4
from zlib import ZLIB_RUNTIME_VERSION, compress, decompress, error as ZlibError

from PIL import __version__ as pillow_version

from common.disc import image_path
from common.paths import EDITED
from font.psx_pages import dialogue_source
from text.workspace import metadata_path


NAME = ".build-cache.sqlite3"


def digest(path):
    if not path.is_file():
        return None
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").digest()


def key(*parts):
    return sha256(dumps(parts, 2)).digest()


def file_keys(paths):
    return tuple((path, digest(Path(path))) for path in sorted({str(p) for p in paths}))


def identity(path):
    stat = path.stat()
    # Windows may round the last 100 ns differently in separate processes.
    return (str(path), stat.st_size, stat.st_dev, stat.st_ino,
            stat.st_mtime_ns // 1000, stat.st_ctime_ns // 1000)


def source_keys(project):
    return tuple(identity(image_path(project / folder, n))
                 for folder in ("OriginalROM", "OriginalROM-JP") for n in (1, 2, 3))


def program_key(project):
    pipeline = project / "Pipeline"
    tools = pipeline / "tools"
    shared = pipeline / "원본자료"
    files = list(tools.rglob("*.py"))
    files.extend((tools / "font/metadata").glob("*.json"))
    files.extend((shared / "소형글꼴-참고").glob("*"))
    files.append(shared / "한글패치-인코딩/ff7K(PS).tbl")
    return key(tuple(version_info[:3]), pillow_version, ZLIB_RUNTIME_VERSION, file_keys(files))


def inputs_snapshot(project, settings):
    from video import media
    from video import stage as video_stage

    pipeline = project / "Pipeline"
    root = pipeline / EDITED
    inputs = [p for p in root.rglob("*") if p.is_file()
              and p.relative_to(root).parts[0] != "MOVIE"
              and not (p.parent == root / "FIELD" and p.name.endswith((".DAT.toml", ".DAT.json")))]
    inputs.extend(settings["field_edits"])
    inputs.extend(metadata_path(path) for path in
                  (*settings["field_edits"], settings["scene_edits"], settings["world_edits"],
                   settings["kernel_edits"], settings["chocobo_edits"]))
    inputs.extend((dialogue_source(pipeline) / name for name in ("glyphs.csv", "glyphs.2bpp", "widths.bin")))
    movies = root / "MOVIE"
    for manifest in movies.rglob("movie.json"):
        frames = sorted((manifest.parent / "Edits").glob("*.png"))
        if frames:
            inputs.extend((*frames, manifest, manifest.with_name("source.idx")))
    for manifest in movies.rglob(media.MANIFEST):
        edit, subtitles = media.inputs(manifest.parent)
        if edit or subtitles:
            inputs.extend(p for p in (manifest, edit, subtitles, manifest.with_name(media.REFERENCE)) if p)
    return key(file_keys(inputs), source_keys(project), movie_tool_key(media, video_stage))


def movie_tool_key(media, video_stage):
    from shutil import which

    binaries = (media.ffmpeg_path(), which("java"), video_stage.DEFAULT_JPSXDEC,
                video_stage.DEFAULT_JPSXDEC.with_name("jpsxdec-lib.jar"))
    return tuple(identity(Path(path)) if path and Path(path).is_file() else None for path in binaries)


class BuildCache:
    def __init__(self, project):
        self.path = project / "Pipeline" / NAME
        self.program = program_key(project)
        self.sources = source_keys(project)
        self.run = uuid4().hex
        self.hits = Counter()
        self.misses = Counter()

    def __enter__(self):
        self.db = sqlite3.connect(self.path, timeout=5)
        try:
            self.db.execute("BEGIN IMMEDIATE")
            self.db.execute("CREATE TABLE IF NOT EXISTS assets "
                            "(id BLOB PRIMARY KEY, data BLOB NOT NULL, run TEXT NOT NULL)")
            self.db.execute("CREATE TABLE IF NOT EXISTS release "
                            "(id INTEGER PRIMARY KEY CHECK(id=1), stamp BLOB NOT NULL, files BLOB NOT NULL)")
        except sqlite3.Error as exc:
            self.db.close()
            raise ValueError(f"{self.path.name}: 로컬 빌드 캐시를 열 수 없습니다 ({exc})") from exc
        return self

    def __exit__(self, exc_type, exc, trace):
        try:
            if exc_type is None:
                self.db.commit()
            else:
                self.db.rollback()
        finally:
            self.db.close()

    def remember(self, kind, item, version, build, *args, **kwargs):
        row_id = key(self.program, kind, item, version)
        row = self.db.execute("SELECT data FROM assets WHERE id=?", (row_id,)).fetchone()
        if row is not None:
            try:
                result = loads(decompress(row[0]))
            except (EOFError, ValueError, ZlibError):
                pass
            else:
                self.db.execute("UPDATE assets SET run=? WHERE id=? AND run<>?",
                                (self.run, row_id, self.run))
                self.hits[kind] += 1
                return result
        result = build(*args, **kwargs)
        self.db.execute("INSERT OR REPLACE INTO assets VALUES (?, ?, ?)",
                        (row_id, compress(dumps(result, 2), 1), self.run))
        self.misses[kind] += 1
        return result

    def is_current(self, stamp, output):
        row = self.db.execute("SELECT stamp, files FROM release WHERE id=1").fetchone()
        if not row or row[0] != key(self.program, stamp):
            return False
        try:
            files = loads(row[1])
        except (EOFError, ValueError):
            return False
        return bool(files) and all(expected is not None and digest(output / name) == expected
                                   for name, expected in files)

    def published(self, stamp, output, names):
        files = tuple((name, digest(output / name)) for name in names)
        self.db.execute("INSERT OR REPLACE INTO release VALUES (1, ?, ?)",
                        (key(self.program, stamp), dumps(files, 2)))
        self.db.execute("DELETE FROM assets WHERE run<>?", (self.run,))


def remember(cache, kind, item, version, build, *args, **kwargs):
    if cache is None:
        return build(*args, **kwargs)
    return cache.remember(kind, item, version, build, *args, **kwargs)
