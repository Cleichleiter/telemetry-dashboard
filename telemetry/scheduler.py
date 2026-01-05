from __future__ import annotations

import time
from typing import Callable


def run_loop(interval_seconds: float, tick: Callable[[], None]) -> None:
    if interval_seconds <= 0:
        raise ValueError("interval_seconds must be > 0")

    next_run = time.time()
    while True:
        now = time.time()
        if now < next_run:
            time.sleep(min(0.25, next_run - now))
            continue

        start = time.time()
        tick()
        elapsed = time.time() - start

        next_run = next_run + interval_seconds
        # If we fell behind badly, reset to now to avoid runaway lag.
        if next_run < time.time() - interval_seconds:
            next_run = time.time() + max(0.0, interval_seconds - elapsed)
