"""One UTF-8 log for the latest user-started build."""
from contextlib import contextmanager, redirect_stderr, redirect_stdout
from datetime import datetime
import sys
from time import perf_counter
from traceback import print_exception


class ConsoleLog:
    def __init__(self, console, file):
        self.console = console
        self.file = file

    def write(self, text):
        self.file.write(text)
        return self.console.write(text)

    def flush(self):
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
        with redirect_stdout(ConsoleLog(sys.stdout, log)), redirect_stderr(ConsoleLog(sys.stderr, log)):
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
