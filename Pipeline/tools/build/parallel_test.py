from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from operator import floordiv
from os import getpid
from threading import Barrier, Lock, RLock
from unittest import TestCase, main

from build.cache import BuildCache
from build.parallel import cpu_bound, run_discs


class ParallelBuildTest(TestCase):
    def test_offload_preserves_disc_order_and_uses_worker_processes(self):
        def build(disc):
            return disc, cpu_bound(getpid)
        result = run_discs(build, 2)
        self.assertEqual([d for d, _ in result], [1, 2, 3])
        self.assertTrue(all(pid != getpid() for _, pid in result))

    def test_worker_errors_reach_build_coordinator(self):
        with self.assertRaises(ZeroDivisionError):
            run_discs(lambda disc: cpu_bound(floordiv, 1, 0) if disc == 2 else disc, 2)

    def test_shared_inputs_are_generated_once_even_when_requested_concurrently(self):
        cache = BuildCache.__new__(BuildCache)
        cache.shared_results, cache.shared_hits = {}, Counter()
        cache._lock, cache.log = RLock(), None
        gate, counter_lock = Barrier(3), Lock()
        calls = []
        def produce():
            with counter_lock:
                calls.append(1)
            return b"shared"
        def disc(number):
            gate.wait()
            return cache.reuse_in_run("FIELD 대사", number, b"same", produce)
        with ThreadPoolExecutor(3) as pool:
            self.assertEqual(list(pool.map(disc, (1, 2, 3))), [b"shared"] * 3)
        self.assertEqual(len(calls), 1)
        self.assertEqual(cache.shared_hits["FIELD 대사"], 2)

    def test_failed_shared_result_can_be_retried(self):
        cache = BuildCache.__new__(BuildCache)
        cache.shared_results, cache.shared_hits = {}, Counter()
        cache._lock, cache.log = RLock(), None
        with self.assertRaises(ZeroDivisionError):
            cache.reuse_in_run("FIELD 대사", 1, b"same", lambda: 1 // 0)
        self.assertEqual(cache.reuse_in_run("FIELD 대사", 2, b"same", lambda: b"ok"), b"ok")


if __name__ == "__main__":
    main()
