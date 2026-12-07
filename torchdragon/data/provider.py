"""Market data providers.

The AkShare provider is used when the library and network are available.
Every method degrades gracefully to deterministic demo data so the dashboard
is always runnable, including offline demos and CI.
"""

from __future__ import annotations

import hashlib
from abc import ABC, abstractmethod
from datetime import date, timedelta
from typing import Any

import numpy as np
import pandas as pd

INDEX_NAMES = {
    "000001": "上证指数",
    "399001": "深证成指",
    "399006": "创业板指",
    "000688": "科创50",
}
STOCK_NAMES = {
    "600519": "贵州茅台",
    "000858": "五粮液",
    "300750": "宁德时代",
    "002594": "比亚迪",
    "601318": "中国平安",
}


class MarketDataProvider(ABC):
    """Interface consumed by the API layer."""

    @property
    @abstractmethod
    def source(self) -> str:
        """Human-readable data source name."""

    @abstractmethod
    def market_overview(self, indices: list[str]) -> dict[str, Any]:
        """Index quotes plus market breadth."""

    @abstractmethod
    def history(self, symbol: str, days: int = 160) -> pd.DataFrame:
        """Daily OHLCV history with a ``close`` column."""

    @abstractmethod
    def quote(self, symbol: str) -> dict[str, Any]:
        """Latest quote for one symbol."""


def _seed(text: str) -> int:
    return int(hashlib.md5(text.encode("utf-8")).hexdigest()[:8], 16)


class DemoProvider(MarketDataProvider):
    """Deterministic synthetic data used for demos and fallback."""

    @property
    def source(self) -> str:
        return "demo"

    def history(self, symbol: str, days: int = 160) -> pd.DataFrame:
        days = max(30, int(days))
        rng = np.random.default_rng(_seed(symbol))
        dates = pd.bdate_range(end=date.today(), periods=days)
        drift = rng.normal(0.0004, 0.018, days)
        close = 20 + (_seed(symbol) % 120) + np.cumsum(drift) * 10
        close = np.maximum(close, 1.0)
        open_ = close * (1 + rng.normal(0, 0.004, days))
        high = np.maximum(open_, close) * (1 + np.abs(rng.normal(0, 0.006, days)))
        low = np.minimum(open_, close) * (1 - np.abs(rng.normal(0, 0.006, days)))
        volume = rng.integers(500_000, 5_000_000, days)
        return pd.DataFrame(
            {
                "date": dates.strftime("%Y-%m-%d"),
                "open": np.round(open_, 2),
                "high": np.round(high, 2),
                "low": np.round(low, 2),
                "close": np.round(close, 2),
                "volume": volume,
            }
        )

    def quote(self, symbol: str) -> dict[str, Any]:
        frame = self.history(symbol, 30)
        last = float(frame["close"].iloc[-1])
        prev = float(frame["close"].iloc[-2])
        change = last - prev
        return {
            "code": symbol,
            "name": STOCK_NAMES.get(symbol, INDEX_NAMES.get(symbol, f"演示-{symbol}")),
            "price": round(last, 2),
            "change": round(change, 2),
            "pct_change": round(change / prev * 100, 2) if prev else 0.0,
        }

    def market_overview(self, indices: list[str]) -> dict[str, Any]:
        seed = _seed("breadth")
        quotes = [self.quote(code) for code in indices]
        return {
            "indices": quotes,
            "breadth": {
                "up": 2800 + seed % 500,
                "down": 1900 + seed % 400,
                "flat": 180 + seed % 120,
            },
            "updated_at": pd.Timestamp.now().isoformat(timespec="seconds"),
            "source": self.source,
        }


class AkShareProvider(MarketDataProvider):
    """Live A-share data via AkShare, with demo fallback on any failure."""

    def __init__(self) -> None:
        self._ak: Any | None = None
        self._demo = DemoProvider()

    @property
    def source(self) -> str:
        return "akshare" if self._ak is not None else "akshare(lazy)"

    def _client(self) -> Any:
        if self._ak is None:
            try:
                import akshare as ak
            except ImportError as exc:  # pragma: no cover - depends on environment
                raise RuntimeError("akshare is not installed") from exc
            self._ak = ak
        return self._ak

    def history(self, symbol: str, days: int = 160) -> pd.DataFrame:
        days = max(30, int(days))
        try:
            ak = self._client()
            end = date.today()
            start = end - timedelta(days=days * 2 + 30)
            raw = ak.stock_zh_a_hist(
                symbol=symbol,
                period="daily",
                start_date=start.strftime("%Y%m%d"),
                end_date=end.strftime("%Y%m%d"),
                adjust="qfq",
            )
            if raw is None or raw.empty:
                return self._demo.history(symbol, days)
            rename = {
                "日期": "date",
                "开盘": "open",
                "收盘": "close",
                "最高": "high",
                "最低": "low",
                "成交量": "volume",
            }
            frame = raw.rename(columns=rename)
            columns = ["date", "open", "high", "low", "close", "volume"]
            missing = [c for c in columns if c not in frame.columns]
            if missing:
                return self._demo.history(symbol, days)
            frame = frame[columns].copy()
            frame["date"] = frame["date"].astype(str)
            for col in ["open", "high", "low", "close", "volume"]:
                frame[col] = pd.to_numeric(frame[col], errors="coerce")
            return frame.tail(days).reset_index(drop=True)
        except Exception:  # noqa: BLE001 - any upstream failure should degrade
            return self._demo.history(symbol, days)

    def quote(self, symbol: str) -> dict[str, Any]:
        frame = self.history(symbol, 30)
        if len(frame) < 2:
            return self._demo.quote(symbol)
        last = float(frame["close"].iloc[-1])
        prev = float(frame["close"].iloc[-2])
        change = last - prev
        return {
            "code": symbol,
            "name": STOCK_NAMES.get(symbol, INDEX_NAMES.get(symbol, symbol)),
            "price": round(last, 2),
            "change": round(change, 2),
            "pct_change": round(change / prev * 100, 2) if prev else 0.0,
        }

    def market_overview(self, indices: list[str]) -> dict[str, Any]:
        try:
            ak = self._client()
            spot = ak.stock_zh_a_spot_em()
            pct = pd.to_numeric(spot["涨跌幅"], errors="coerce")
            breadth = {
                "up": int((pct > 0).sum()),
                "down": int((pct < 0).sum()),
                "flat": int((pct == 0).sum()),
            }
            frames = []
            for name_arg in ("上证系列指数", "深证系列指数"):
                try:
                    frames.append(ak.stock_zh_index_spot_em(symbol=name_arg))
                except Exception:  # noqa: BLE001 - partial index data is acceptable
                    continue
            index_quotes: list[dict[str, Any]] = []
            if frames:
                index_spot = pd.concat(frames, ignore_index=True)
                for code in indices:
                    row = index_spot[index_spot["代码"].astype(str) == str(code)]
                    if row.empty:
                        index_quotes.append(self._demo.quote(code))
                        continue
                    record = row.iloc[0]
                    index_quotes.append(
                        {
                            "code": code,
                            "name": INDEX_NAMES.get(code, str(record.get("名称", code))),
                            "price": round(float(record.get("最新价", 0) or 0), 2),
                            "change": round(float(record.get("涨跌额", 0) or 0), 2),
                            "pct_change": round(float(record.get("涨跌幅", 0) or 0), 2),
                        }
                    )
            else:
                index_quotes = [self.quote(code) for code in indices]
            return {
                "indices": index_quotes,
                "breadth": breadth,
                "updated_at": pd.Timestamp.now().isoformat(timespec="seconds"),
                "source": "akshare",
            }
        except Exception:  # noqa: BLE001
            result = self._demo.market_overview(indices)
            result["source"] = "demo-fallback"
            return result


def get_provider(prefer_live: bool = True) -> MarketDataProvider:
    """Return the configured data provider."""
    return AkShareProvider() if prefer_live else DemoProvider()
