"""One UTF-8 log for the latest user-started build."""
from contextlib import contextmanager, redirect_stderr, redirect_stdout
from datetime import datetime
from shutil import get_terminal_size
from threading import RLock
import sys
from time import perf_counter
from traceback import print_exception
from unicodedata import east_asian_width


def columns(text, limit):
    """Clip without letting a wide Korean glyph wrap the status line."""
    width = 0
    for index, char in enumerate(text):
        width += 2 if east_asian_width(char) in ("W", "F", "A") else 1
        if width > limit:
            return text[:index], width - (2 if east_asian_width(char) in ("W", "F", "A") else 1)
    return text, width


class ProgressLine:
    def __init__(self, console):
        self.console = console
        self.tty = console.isatty()
        self.width = 0
        self.last = float("-inf")
        self.kind = None
        self.lock = RLock()

    def update(self, kind, item, *, cached):
        with self.lock:
            self._update(kind, item, cached=cached)

    def _update(self, kind, item, *, cached):
        now = perf_counter()
        if self.kind == kind:
            if not self.tty and now - self.last < 5:
                return
            if self.tty and cached and now - self.last < 0.1:
                return
        self.last, self.kind = now, kind
        if isinstance(item, tuple) and item and isinstance(item[0], int) and 1 <= item[0] <= 3:
            detail = f"Disc {item[0]} | " + " / ".join(map(str, item[1:]))
        else:
            detail = str(item)
        action = "재사용 읽는 중" if cached else "생성 중"
        status = f"{action} | {kind} | {detail}".replace("\r", " ").replace("\n", " ")
        if self.tty:
            available = max(1, get_terminal_size().columns - 1)
            text, width = columns(status, available)
            padding = max(0, min(self.width, available) - width)
            self.console.write("\r" + text + " " * padding + "\r")
            self.width = width
        else:
            self.console.write(status + "\n")
        self.console.flush()

    def clear(self):
        if self.width:
            self.console.write("\r" + " " * self.width + "\r")
            self.width = 0


class ConsoleLog:
    def __init__(self, console, file, progress_line=None):
        self.console = console
        self.file = file
        self.progress_line = progress_line

    def progress(self, kind, item, *, cached):
        if self.progress_line is not None:
            self.progress_line.update(kind, item, cached=cached)

    def write(self, text):
        if self.progress_line is None:
            self.file.write(text)
            return self.console.write(text)
        with self.progress_line.lock:
            if text:
                self.progress_line.clear()
            self.file.write(text)
            return self.console.write(text)

    def flush(self):
        if self.progress_line is None:
            self.file.flush()
            self.console.flush()
            return
        with self.progress_line.lock:
            self.file.flush()
            self.console.flush()


def timestamp():
    return datetime.now().astimezone().isoformat(timespec="seconds")


@contextmanager
def phase(label):
    start = perf_counter()
    print(f"시작 | {label}", flush=True)
    try:
        yield
    finally:
        print(f"종료 | {label} ({perf_counter() - start:.2f}초)", flush=True)


@contextmanager
def build_log(pipeline, full):
    directory = pipeline / "검수·보관"
    directory.mkdir(exist_ok=True)
    start = perf_counter()
    with (directory / "빌드.log").open("w", encoding="utf-8", newline="\n", buffering=1) as log:
        progress_line = ProgressLine(sys.stdout)
        with (redirect_stdout(ConsoleLog(sys.stdout, log, progress_line)),
              redirect_stderr(ConsoleLog(sys.stderr, log, progress_line))):
            status = "완료"
            print(f"{timestamp()} | 빌드 시작 | {'전체' if full else '일반'}", flush=True)
            try:
                yield log
            except BaseException as error:
                status = "중단" if isinstance(error, KeyboardInterrupt) else "실패"
                print(f"{status} | {type(error).__name__}: {error}", flush=True)
                print_exception(error, file=log)
                raise
            finally:
                print(f"{timestamp()} | 빌드 {status} ({perf_counter() - start:.2f}초)", flush=True)
