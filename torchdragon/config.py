"""Configuration loading for TorchDragon."""

from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CONFIG_PATH = PROJECT_ROOT / "config" / "settings.json"


@dataclass
class Settings:
    watchlist: list[str] = field(default_factory=list)
    indices: list[str] = field(default_factory=list)
    refresh_interval_seconds: int = 30
    cache_ttl_seconds: int = 30
    strategies: dict[str, Any] = field(default_factory=dict)
    alerts: list[dict[str, Any]] = field(default_factory=list)

    @classmethod
    def load(cls, path: str | Path | None = None) -> "Settings":
        config_path = Path(path) if path else Path(
            os.getenv("TORCHDRAGON_CONFIG", str(DEFAULT_CONFIG_PATH))
        )
        with config_path.open(encoding="utf-8") as fh:
            raw: dict[str, Any] = json.load(fh)
        known = {k: v for k, v in raw.items() if k in cls.__dataclass_fields__}
        return cls(**known)

    def to_dict(self) -> dict[str, Any]:
        return {
            "watchlist": list(self.watchlist),
            "indices": list(self.indices),
            "refresh_interval_seconds": self.refresh_interval_seconds,
            "cache_ttl_seconds": self.cache_ttl_seconds,
            "strategies": dict(self.strategies),
            "alerts": [dict(item) for item in self.alerts],
        }
