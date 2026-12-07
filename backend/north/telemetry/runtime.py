"""Python runtime metrics (semantic conventions), from the standard library only."""

from __future__ import annotations

import gc
import os
import resource
import threading

from opentelemetry.metrics import CallbackOptions, Meter, Observation

_PAGE = os.sysconf("SC_PAGE_SIZE") if hasattr(os, "sysconf") else 4096


def _cpu(options: CallbackOptions) -> list[Observation]:
    t = os.times()
    return [Observation(t.user, {"cpu.mode": "user"}),
            Observation(t.system, {"cpu.mode": "system"})]


def _memory(options: CallbackOptions) -> list[Observation]:
    try:
        with open("/proc/self/statm") as f:
            rss = int(f.read().split()[1]) * _PAGE
    except (OSError, ValueError, IndexError):
        rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * 1024
    return [Observation(rss)]


def _threads(options: CallbackOptions) -> list[Observation]:
    return [Observation(threading.active_count())]


def _gc(options: CallbackOptions) -> list[Observation]:
    return [Observation(s["collections"], {"cpython.gc.generation": i})
            for i, s in enumerate(gc.get_stats())]


def register(m: Meter) -> None:
    m.create_observable_counter("process.cpu.time", callbacks=[_cpu], unit="s",
                                description="CPU time used by the process.")
    m.create_observable_up_down_counter("process.memory.usage", callbacks=[_memory],
                                        unit="By", description="Resident memory.")
    m.create_observable_up_down_counter("process.thread.count", callbacks=[_threads],
                                        unit="{thread}", description="Live threads.")
    m.create_observable_counter("cpython.gc.collections", callbacks=[_gc],
                                unit="{collection}",
                                description="Garbage collections, by generation.")
