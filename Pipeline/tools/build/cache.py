"""Verified intermediate assets for the local, incremental build."""
from collections import Counter
from concurrent.futures import Future
from contextlib import contextmanager
from functools import wraps
from hashlib import file_digest, sha256
from marshal import dumps, loads
import os
from pathlib import Path
from shutil import which
import sqlite3
from sys import version_info
from threading import RLock
from time import perf_counter
from uuid import uuid4
from zlib import ZLIB_RUNTIME_VERSION, compress, decompress, error as ZlibError

from PIL import __version__ as pillow_version

from common.disc import image_path, open_base
from common.paths import EDITED
from text.workspace import metadata_path


NAME = ".build-cache.sqlite3"
SCHEMA = 3

# Changes to an encoder or native loader propagate through its consumers.
# Standalone review and test commands are excluded. Shared helpers they provide are listed.
VIEW = ("text/workspace.py",)
DISC = ("common/disc.py",)
LZSS = ("common/lzss.py",)
CODE = ("text/review.py", "text/legacy_codebook.py", "text/translation_tables.py", "text/ff7tools/ff7text.py",
        "font/psx_pages.py", "font/stage.py", "font/name_keyboard.py", "font/brackets.py",
        "font/rasterize.py", "font/field_runtime.py", "font/disc_bank.py", "font/psx_test.py")
FIELD_OPS = LZSS + ("common/field.py", "text/ff7tools/field.py")
KERNEL_CODES = ("font/name_runtime.py", "font/small_font_codebook.py", "text/kernel.py")
WINDOW = CODE + ("font/dialogue.py", "font/small_latin.py", "text/command_font.py")
TOOL_FILES = {
    "공용 글꼴 입력": ("font/psx_pages.py", "font/rasterize.py"),
    "FIELD 편집 읽기": VIEW + CODE + ("build/stage.py", "text/field_edits.py", "text/tutorial.py"),
    "필드 창 안내": ("build/current.py", "text/field_notes.py"),
    "PPF 검증": DISC + ("build/current.py",),
    "비필드 편집 읽기": VIEW + ("build/stage.py", "text/scene.py", "text/kernel.py", "text/world.py", "text/chocobo.py"),
    "오프닝": DISC + FIELD_OPS + CODE + ("build/stage.py", "opening/stage.py", "text/approved.py", "text/legacy.py"),
    "FIELD 대사": DISC + CODE + FIELD_OPS + VIEW + (
        "text/field_edits.py", "text/field_layout.py", "text/line_layout.py", "text/tutorial.py"),
    # The ASK index depends on the field parser and prepared source. The
    # spacing policy itself is a dependency only of affected dialogue rows.
    "FIELD 선택지 참조": DISC + CODE + FIELD_OPS + ("text/field_edits.py",),
    "FIELD 선택지 여백": ("text/choice_spacing.py",),
    "FIELD 문단 정렬": DISC + CODE + FIELD_OPS + ("text/line_layout.py", "text/field_layout.py", "font/stage.py"),
    "FIELD 로더": DISC + LZSS + ("font/field_runtime.py", "font/name_runtime.py", "font/psx_test.py",
                           "font/cache_probe.py", "font/menu_test.py", "font/field_names.py", "font/dialogue.py"),
    "FIELD 로더 길이": DISC + LZSS + ("font/field_runtime.py",),
    "배경 로더 길이": DISC + LZSS + ("graphics/field_background.py", "font/field_runtime.py"),
    "기본 이름": DISC + CODE + KERNEL_CODES + ("text/default_names.py",),
    "SCENE": DISC + CODE + KERNEL_CODES + ("text/scene.py", "common/scene_data.py"),
    "KERNEL": DISC + CODE + KERNEL_CODES + ("text/default_names.py", "text/kernel_ui.py", "text/command_ui.py",
                                        "text/menu_catalog.py", "text/metadata/executable_tables.json", "text/menu_ui.py", "text/field_edits.py"),
    "WORLD": DISC + CODE + LZSS + ("text/world.py", "text/line_layout.py"),
    "초코보": DISC + CODE + KERNEL_CODES + ("text/field_edits.py", "text/chocobo.py"),
    "WINDOW": DISC + WINDOW + KERNEL_CODES + ("build/stage.py",),
    "메뉴": DISC + WINDOW + ("text/menu_ui.py", "text/menu_catalog.py", "text/metadata/executable_tables.json", "text/field_edits.py"),
    "이름·메뉴 런타임": DISC + LZSS + WINDOW + KERNEL_CODES + ("text/battle_title.py",
        "build/relocate.py", "font/name_build.py", "font/name_keyboard_ext.py",
        "font/name_mode.py", "font/name_render.py", "font/name_save.py", "font/world_names.py",
        "font/small_render.py", "font/small_resource.py", "font/small_runtime.py", "font/small_png.py",
        "text/default_names.py", "text/kernel_ui.py", "text/command_ui.py", "text/menu_ui.py",
        "text/menu_catalog.py", "text/metadata/executable_tables.json", "text/scene.py", "common/scene_data.py", "text/field_edits.py"),
    "공용 전투 명령": DISC + VIEW + KERNEL_CODES + ("text/command_ui.py",),
    "공유 글꼴 자원": DISC + WINDOW + LZSS + KERNEL_CODES + (
        "font/name_build.py", "font/small_resource.py", "font/small_png.py",
        "text/kernel_ui.py", "text/command_ui.py", "text/menu_catalog.py", "text/metadata/executable_tables.json", "text/field_edits.py"),
    "KERNEL 본문 정리": KERNEL_CODES + ("font/small_runtime.py",),
    "SCENE 사용 글리프": KERNEL_CODES + ("text/scene.py", "common/scene_data.py"),
    "KERNEL 사용 글리프": KERNEL_CODES,
    "KERNEL 런타임 주소": KERNEL_CODES + ("text/battle_title.py", "font/name_render.py", "font/name_mode.py", "font/name_save.py",
                                         "font/small_runtime.py", "font/small_render.py", "text/menu_catalog.py", "text/metadata/executable_tables.json",
                                         "font/psx_test.py", "font/field_names.py"),
    "KERNEL 상주 코드": KERNEL_CODES + LZSS + ("text/battle_title.py", "font/name_build.py", "font/name_runtime.py",
                                               "font/small_runtime.py", "font/field_runtime.py"),
    "ROOT 렌더러": ("font/name_build.py", "font/name_render.py", "font/psx_test.py"),
    "ROOT 이름 연결": ("font/name_build.py", "font/name_mode.py", "font/small_runtime.py",
                        "font/field_names.py", "font/psx_test.py"),
    "저장 메뉴 이름": ("font/name_save.py", "font/psx_test.py"),
    "WORLD 이름 출력": ("font/world_names.py",),
    "이름 키보드": ("font/name_keyboard_ext.py", "font/name_keyboard.py", "font/name_menu.py", "font/psx_test.py"),
    "전투 명령 출력": ("text/command_ui.py",),
    "메뉴 편집 읽기": ("font/name_build.py", "text/menu_catalog.py"),
    "메뉴 최종": DISC + WINDOW + KERNEL_CODES + ("text/menu_catalog.py", "text/metadata/executable_tables.json", "text/menu_ui.py",
                                                 "text/kernel_ui.py", "text/command_ui.py", "font/name_build.py"),
    "공유 글꼴 트랙": DISC + LZSS + ("font/name_runtime.py", "font/disc_bank.py"),
    "KERNEL 재배치": DISC + ("build/relocate.py",),
    "FIELD 재배치": DISC + ("build/relocate.py", "build/stage.py"),
    "그래픽": DISC + LZSS + ("graphics/stage.py", "graphics/workspace.py", "graphics/textures.py",
                            "graphics/honeybee.py", "graphics/field_background.py", "text/ff7tools/field.py"),
    "영상": DISC + ("build/current.py", "video/media.py", "video/stage.py"),
    "PPF 섹터": DISC,
    "발행": DISC + ("build/current.py", "build/stage.py", "build/cache.py"),
}


NAME_STAGES = ("공용 전투 명령", "공유 글꼴 자원", "KERNEL 본문 정리", "SCENE 사용 글리프", "KERNEL 사용 글리프",
               "KERNEL 런타임 주소", "KERNEL 상주 코드", "WORLD 이름 출력", "메뉴 편집 읽기", "메뉴 최종",
               "공유 글꼴 트랙", "KERNEL 재배치", "ROOT 렌더러", "ROOT 이름 연결", "저장 메뉴 이름",
               "이름 키보드", "전투 명령 출력")
SEVEN_ZIP_STAGES = {"FIELD 로더", "FIELD 로더 길이", "배경 로더 길이", "KERNEL 상주 코드"}


def seven_zip_path():
    programs = Path(os.environ.get("ProgramFiles", r"C:\Program Files"))
    return Path(which("7z") or programs / "7-Zip" / "7z.exe")


def digest(path):
    if not path.is_file():
        return None
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").digest()


def key(*parts):
    return sha256(dumps(parts, 2)).digest()


def identity(path):
    stat = path.stat()
    # Keep high-resolution times. Both replacement and in-place edits must invalidate this stamp.
    return (stat.st_size, stat.st_dev, stat.st_ino, stat.st_mtime_ns, stat.st_ctime_ns)


def maybe_identity(path):
    try:
        return identity(path)
    except FileNotFoundError:
        return None


def source_keys(project):
    return tuple((str(path), identity(path))
                 for folder in ("OriginalROM", "OriginalROM-JP") for n in (1, 2, 3)
                 for path in (image_path(project / folder, n),))


def inputs_snapshot(project, settings, cache):
    from video import media
    from video import stage as video_stage

    pipeline = project / "Pipeline"
    root = pipeline / EDITED
    inputs = [*settings["field_edits"], settings["scene_edits"], settings["world_edits"],
              settings["kernel_edits"], settings["chocobo_edits"]]
    inputs.extend(metadata_path(path) for path in tuple(inputs))
    inputs.extend(settings["font_source"] / name for name in ("glyphs.csv", "glyphs.2bpp", "widths.bin"))
    inputs.extend(cache.font_inputs)
    inputs.extend([*root.joinpath("MENU").glob("*.json"), root / "ROOT/SLPS.json",
                   root / "INIT/기본 이름.json", root / "BATTLE/BATTLE.X.json",
                   *root.joinpath("INIT/WINDOW.BIN").rglob("*.png")])
    for manifest in settings["graphics_edits"]:
        inputs.extend((manifest, *manifest.parent.rglob("*.png")))
    movies = root / "MOVIE"
    movie_inputs = []
    for manifest in movies.rglob("movie.json"):
        frames = sorted((manifest.parent / "Edits").glob("*.png"))
        if frames:
            movie_inputs.extend((*frames, manifest, manifest.with_name("source.idx")))
    for manifest in movies.rglob(media.MANIFEST):
        edit, subtitles = media.inputs(manifest.parent)
        if edit or subtitles:
            movie_inputs.extend(p for p in (manifest, edit, subtitles, manifest.with_name(media.REFERENCE)) if p)
    # An unused encoder cannot affect a release composed solely from source movie tracks.
    details = dict(cache.files((*inputs, *movie_inputs)))
    details.update((f"도구/{kind}", cache.tool(kind)) for kind in TOOL_FILES if kind != "영상" or movie_inputs)
    details.update((path, state) for path, state in source_keys(project))
    if movie_inputs:
        details["영상 변환기"] = movie_tool_key(media, video_stage)
    return tuple(sorted(details.items()))


def movie_tool_key(media, video_stage):
    paths = (media.ffmpeg_path(), which("java"), video_stage.DEFAULT_JPSXDEC,
             video_stage.DEFAULT_JPSXDEC.with_name("jpsxdec-lib.jar"))
    return tuple((str(path), maybe_identity(Path(path))) if path else None for path in paths)


@contextmanager
def build_lock(path):
    # The lock is independent of SQLite so completed stages can commit immediately.
    import msvcrt

    with path.open("a+b") as stream:
        stream.seek(0)
        try:
            msvcrt.locking(stream.fileno(), msvcrt.LK_NBLCK, 1)
        except OSError as exc:
            raise ValueError("이 프로젝트에서 다른 빌드가 이미 진행 중입니다.") from exc
        try:
            yield
        finally:
            stream.seek(0)
            msvcrt.locking(stream.fileno(), msvcrt.LK_UNLCK, 1)


def cache_locked(method):
    @wraps(method)
    def run(self, *args, **kwargs):
        with self._lock:
            return method(self, *args, **kwargs)
    return run


class BuildCache:
    def __init__(self, project, *, full=False, log=None):
        self.path = project / "Pipeline" / NAME
        self.tools = self.path.parent / "tools"
        shared = self.path.parent / "원본자료"
        self.codebook = shared / "한글패치-인코딩/ff7K(PS).tbl"
        self.font_inputs = [self.codebook, self.tools / "font/metadata/small_png.json",
                            *sorted((shared / "소형글꼴-참고").glob("*"))]
        self.sources = source_keys(project)
        self.full = full
        self.run = uuid4().hex
        self.hits = Counter()
        self.shared_hits = Counter()
        self.shared_results = {}
        self._lock = RLock()
        self._asset_locks = {}
        self.misses = Counter()
        self.reasons = Counter()
        self.seen_files = {}
        self.file_keys = {}
        self.tool_keys = {}
        self.log = log

    def __enter__(self):
        try:
            self.db = sqlite3.connect(self.path, timeout=5, check_same_thread=False)
            self.db.execute("PRAGMA journal_mode=WAL")
            self.db.execute("PRAGMA synchronous=NORMAL")
            with self.db:
                if self.db.execute("PRAGMA user_version").fetchone()[0] != SCHEMA:
                    self.db.executescript("""
                        BEGIN IMMEDIATE;
                        DROP TABLE IF EXISTS assets;
                        DROP TABLE IF EXISTS release;
                        DROP TABLE IF EXISTS fingerprints;
                        CREATE TABLE assets (id BLOB PRIMARY KEY, version BLOB NOT NULL, data BLOB NOT NULL, run TEXT NOT NULL);
                        CREATE TABLE release (id INTEGER PRIMARY KEY CHECK(id=1), stamp BLOB NOT NULL, files BLOB NOT NULL, inputs BLOB NOT NULL);
                        CREATE TABLE fingerprints (name TEXT PRIMARY KEY, identity BLOB NOT NULL, sha BLOB NOT NULL);
                        PRAGMA user_version = 3;
                    """)
        except BaseException:
            if hasattr(self, "db"):
                self.db.close()
            raise
        return self

    def __exit__(self, exc_type, exc, trace):
        try:
            if not self.stable():
                with self.db:
                    self.db.execute("DELETE FROM assets WHERE run=?", (self.run,))
        finally:
            self.db.close()

    @cache_locked
    def stable(self):
        return (all(maybe_identity(p) == original for p, original in self.seen_files.items())
                and all(maybe_identity(Path(p)) == original for p, original in self.sources))

    @cache_locked
    def files(self, paths, *, track=True):
        result = []
        for path in sorted({Path(path) for path in paths if path is not None}):
            state = maybe_identity(path)
            if track:
                self.seen_files.setdefault(path, state)
            if path in self.file_keys and self.file_keys[path][0] == state:
                result.append((str(path), self.file_keys[path][1]))
                continue
            if state is None:
                result.append((str(path), None))
                continue
            stored = self.db.execute("SELECT identity, sha FROM fingerprints WHERE name=?", (str(path),)).fetchone()
            stamp = dumps(state, 2)
            if stored and stored[0] == stamp:
                value = stored[1]
            else:
                value = digest(path)
                if value is None or maybe_identity(path) != state:
                    raise ValueError(f"{path.name}: 내용을 읽는 동안 파일이 변경됐습니다.")
                with self.db:
                    self.db.execute("INSERT OR REPLACE INTO fingerprints VALUES (?, ?, ?)", (str(path), stamp, value))
            self.file_keys[path] = (state, value)
            result.append((str(path), value))
        return tuple(result)

    @cache_locked
    def tool(self, kind):
        if kind not in self.tool_keys:
            tools = [self.tools / name for name in TOOL_FILES[kind]]
            if kind in SEVEN_ZIP_STAGES:
                tools.append(seven_zip_path())
            child_keys = tuple(self.tool(child) for child in NAME_STAGES) if kind == "이름·메뉴 런타임" else ()
            self.tool_keys[kind] = key(tuple(version_info[:2]), pillow_version, ZLIB_RUNTIME_VERSION,
                                       self.files(tools), child_keys)
        return self.tool_keys[kind]

    @cache_locked
    def open_source(self, path, number):
        expected = self.sources[number - 1]
        if (str(path), identity(path)) != expected:
            raise ValueError(f"Disc {number}: 빌드 중 원본 디스크가 변경됐습니다.")
        name = "source:" + str(path)
        stamp = dumps(expected, 2)
        row = self.db.execute("SELECT identity FROM fingerprints WHERE name=?", (name,)).fetchone()
        if row and row[0] == stamp:
            stream = path.open("rb")
            stream._verified_ff7_disc = number
            return stream
        stream = open_base(path, number)
        try:
            if identity(path) != expected[1]:
                raise ValueError(f"Disc {number}: 판본을 확인하는 동안 원본 디스크가 변경됐습니다.")
            with self.db:
                self.db.execute("INSERT OR REPLACE INTO fingerprints VALUES (?, ?, ?)", (name, stamp, b""))
        except BaseException:
            stream.close()
            raise
        return stream

    def disc_version(self, number):
        return key(self.sources[number - 1], self.sources[number + 2])

    @cache_locked
    def write_log(self, text):
        if self.log is not None:
            from sys import stdout

            progress = getattr(stdout, "progress_line", None)
            if progress is None:
                print(text, file=self.log, flush=True)
            else:
                with progress.lock:
                    print(text, file=self.log, flush=True)

    @cache_locked
    def changed_inputs(self, stamp):
        row = self.db.execute("SELECT inputs FROM release WHERE id=1").fetchone()
        try:
            before = dict(loads(row[0])) if row else {}
        except (EOFError, ValueError, TypeError):
            before = {}
        after = dict(stamp)
        changes = {k for k in before.keys() | after.keys() if before.get(k) != after.get(k)}
        print(f"변경 입력·도구 {len(changes)}개", flush=True)
        for name in sorted(changes):
            state = "추가" if name not in before else "제거" if name not in after else "변경"
            self.write_log(f"입력 {state} | {name}")

    def reuse_in_run(self, kind, item, content, build):
        """Reuse only a result produced successfully with these inputs during this build."""
        stamp = key(kind, content)
        with self._lock:
            pending = self.shared_results.get(stamp)
            owner = pending is None
            if owner:
                pending = self.shared_results[stamp] = Future()
            else:
                self.shared_hits[kind] += 1
                self.write_log(f"재사용 | {kind} {item} | 이번 실행의 동일 입력")
        if not owner:
            return pending.result()
        try:
            result = build()
        except BaseException as exc:
            with self._lock:
                self.shared_results.pop(stamp, None)
                pending.set_exception(exc)
            raise
        pending.set_result(result)
        return result

    def remember(self, kind, item, version, build, *args, **kwargs):
        row_id = key(kind, item)
        with self._lock:
            if row_id not in self._asset_locks:
                self._asset_locks[row_id] = RLock()
            asset_lock = self._asset_locks[row_id]
        # A shared font or menu input can be requested by another disc before
        # the first request is stored. Serialize this asset, not the whole build.
        with asset_lock:
            return self._remember(row_id, kind, item, version, build, *args, **kwargs)

    def _remember(self, row_id, kind, item, version, build, *args, **kwargs):
        from sys import stdout

        progress = getattr(stdout, "progress", None)
        started = perf_counter()
        fingerprint = key(self.tool(kind), version)
        with self._lock:
            row = self.db.execute("SELECT version, data, run FROM assets WHERE id=?", (row_id,)).fetchone()
        if row and row[0] == fingerprint and (not self.full or row[2] == self.run):
            if progress:
                progress(kind, item, cached=True)
            try:
                value = loads(decompress(row[1]))
            except (EOFError, ValueError, TypeError, ZlibError):
                reason = "손상된 캐시"
            else:
                with self._lock:
                    self.hits[kind] += 1
                self.write_log(f"재사용 | {kind} {item} | 입력·도구·의존 자산 동일 ({perf_counter() - started:.3f}초)")
                return value
        else:
            reason = "전체 모드" if self.full else "처음 또는 누락" if row is None else "입력·도구·의존 자산 변경"
        self.write_log(f"생성 시작 | {kind} {item} | {reason}")
        if progress:
            progress(kind, item, cached=False)
        try:
            value = build(*args, **kwargs)
            encoded = compress(dumps(value, 2), 1)
            with self._lock, self.db:
                self.db.execute("INSERT OR REPLACE INTO assets VALUES (?, ?, ?, ?)",
                                (row_id, fingerprint, encoded, self.run))
        except BaseException as exc:
            status = "중단" if isinstance(exc, KeyboardInterrupt) else "실패"
            self.write_log(f"자산 {status} | {kind} {item} | {type(exc).__name__}: {exc} ({perf_counter() - started:.3f}초)")
            raise
        with self._lock:
            self.misses[kind] += 1
            self.reasons[reason] += 1
        self.write_log(f"생성 완료 | {kind} {item} | {reason} ({perf_counter() - started:.3f}초)")
        return value

    @cache_locked
    def is_current(self, stamp, output):
        row = self.db.execute("SELECT stamp, files FROM release WHERE id=1").fetchone()
        if not row or row[0] != key(stamp):
            return False
        try:
            files = loads(row[1])
        except (EOFError, ValueError):
            return False
        actual = dict(self.files((output / name for name, _ in files), track=False))
        return bool(files) and all(expected is not None and actual[str(output / name)] == expected
                                   for name, expected in files)

    @cache_locked
    def published(self, stamp, output, names):
        files = tuple((Path(path).name, value) for path, value in self.files((output / name for name in names), track=False))
        with self.db:
            self.db.execute("INSERT OR REPLACE INTO release VALUES (1, ?, ?, ?)",
                            (key(stamp), dumps(files, 2), dumps(stamp, 2)))


def remember(cache, kind, item, version, build, *args, **kwargs):
    if cache is None:
        return build(*args, **kwargs)
    return cache.remember(kind, item, version, build, *args, **kwargs)
