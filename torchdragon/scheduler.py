"""Lightweight background refresh loop (no external dependency required)."""

from __future__ import annotations

import threading
from typing import Callable


def start_refresh_loop(interval_seconds: int, refresh: Callable[[], None]) -> Callable[[], None]:
    """Start a daemon thread that periodically calls ``refresh``.

    Returns a stop function suitable for application shutdown hooks.
    """
    interval = max(1, int(interval_seconds))
    stopped = threading.Event()

    def run() -> None:
        while not stopped.wait(interval):
            try:
                refresh()
            except Exception:  # noqa: BLE001 - a failed refresh must not kill the loop
                continue

    thread = threading.Thread(target=run, name="torchdragon-refresh", daemon=True)
    thread.start()

    def stop() -> None:
        stopped.set()

    return stop
