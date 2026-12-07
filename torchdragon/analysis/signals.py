"""Turn price history into a compact, UI-friendly signal snapshot."""

from __future__ import annotations

import math
from typing import Any

import pandas as pd

from .indicators import macd, rsi, sma


def _number(value: Any) -> float | None:
    """Convert numpy/pandas scalars to JSON-safe floats."""
    if value is None or pd.isna(value):
        return None
    try:
        result = float(value)
    except (TypeError, ValueError):
        return None
    return result if math.isfinite(result) else None


def evaluate_symbol(
    history: pd.DataFrame,
    params: dict[str, Any] | None = None,
    chart_points: int = 60,
) -> dict[str, Any]:
    """Evaluate one symbol.

    ``history`` must contain a ``close`` column and ideally a ``date`` column.
    Returns the latest indicator values, a cross signal and chart-ready series.
    """
    params = params or {}
    fast_window = int(params.get("ma_fast", 5))
    slow_window = int(params.get("ma_slow", 20))
    rsi_period = int(params.get("rsi_period", 14))

    close = history["close"].astype(float)
    fast = sma(close, fast_window)
    slow = sma(close, slow_window)
    rsi_series = rsi(close, rsi_period)
    macd_frame = macd(close)

    signal = None
    if len(close) >= slow_window + 1:
        prev_fast, prev_slow = fast.iloc[-2], slow.iloc[-2]
        curr_fast, curr_slow = fast.iloc[-1], slow.iloc[-1]
        if pd.notna(prev_fast) and pd.notna(prev_slow):
            if prev_fast <= prev_slow and curr_fast > curr_slow:
                signal = "golden_cross"
            elif prev_fast >= prev_slow and curr_fast < curr_slow:
                signal = "death_cross"

    last_close = _number(close.iloc[-1]) if len(close) else None
    last_slow = _number(slow.iloc[-1])
    if last_close is None or last_slow is None:
        trend = "unknown"
    elif last_close > last_slow:
        trend = "up"
    elif last_close < last_slow:
        trend = "down"
    else:
        trend = "flat"

    dates = (
        history["date"].astype(str).tolist()
        if "date" in history.columns
        else [str(i) for i in range(len(history))]
    )
    tail = min(chart_points, len(history))
    chart = {
        "date": dates[-tail:],
        "close": [_number(v) for v in close.iloc[-tail:]],
        "ma_fast": [_number(v) for v in fast.iloc[-tail:]],
        "ma_slow": [_number(v) for v in slow.iloc[-tail:]],
    }

    return {
        "close": last_close,
        "ma_fast": _number(fast.iloc[-1]) if len(fast) else None,
        "ma_slow": last_slow,
        "rsi": _number(rsi_series.iloc[-1]) if len(rsi_series) else None,
        "dif": _number(macd_frame["dif"].iloc[-1]) if len(macd_frame) else None,
        "dea": _number(macd_frame["dea"].iloc[-1]) if len(macd_frame) else None,
        "macd": _number(macd_frame["macd"].iloc[-1]) if len(macd_frame) else None,
        "signal": signal,
        "trend": trend,
        "chart": chart,
    }
