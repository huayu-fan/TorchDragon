"""Small TTL cache shared by API endpoints."""

from __future__ import annotations

import time
from typing import Any, Callable


class MarketCache:
    def __init__(self, ttl_seconds: int = 30) -> None:
        self.ttl = max(0, int(ttl_seconds))
        self._store: dict[str, tuple[float, Any]] = {}

    def get_or_set(self, key: str, factory: Callable[[], Any]) -> Any:
        now = time.monotonic()
        hit = self._store.get(key)
        if hit and now - hit[0] < self.ttl:
            return hit[1]
        value = factory()
        self._store[key] = (now, value)
        return value

    def clear(self) -> None:
        self._store.clear()
