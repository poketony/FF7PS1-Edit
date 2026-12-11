"""Coordinate independent discs without sharing SQLite with worker processes."""
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from contextlib import redirect_stderr, redirect_stdout
from contextvars import ContextVar
from io import StringIO
from multiprocessing import get_context


_pool = ContextVar("ff7_cpu_pool", default=None)


def _captured(function, args, kwargs):
    output = StringIO()
    # Worker processes never write the build log or production cache.
    with redirect_stdout(output), redirect_stderr(output):
        result = function(*args, **kwargs)
    return result, output.getvalue()


def cpu_bound(function, *args, **kwargs):
    pool = _pool.get()
    if pool is None:
        return function(*args, **kwargs)
    result, output = pool.submit(_captured, function, args, kwargs).result()
    if output:
        print(output, end="", flush=True)
    return result


def run_discs(build_disc, jobs):
    if jobs not in (1, 2, 3):
        raise ValueError("FF7 디스크 병렬 수는 1~3이어야 합니다.")
    if jobs == 1:
        return [build_disc(number) for number in (1, 2, 3)]
    with ProcessPoolExecutor(jobs, mp_context=get_context("spawn")) as cpu:
        def one_disc(number):
            token = _pool.set(cpu)
            try:
                return build_disc(number)
            finally:
                _pool.reset(token)

        with ThreadPoolExecutor(jobs, thread_name_prefix="ff7-disc") as discs:
            # Consume results in disc order regardless of finishing order.
            return list(discs.map(one_disc, (1, 2, 3)))
