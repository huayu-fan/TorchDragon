import pandas as pd
import pytest

from torchdragon.analysis.indicators import macd, rsi, sma


def test_sma_leading_nan_and_value():
    series = pd.Series([1, 2, 3, 4, 5], dtype=float)
    result = sma(series, 3)
    assert pd.isna(result.iloc[0])
    assert pd.isna(result.iloc[1])
    assert result.iloc[2] == pytest.approx(2.0)
    assert result.iloc[4] == pytest.approx(4.0)


def test_rsi_constant_series_is_fifty():
    series = pd.Series([10.0] * 30)
    result = rsi(series, 14)
    assert result.iloc[-1] == pytest.approx(50.0)


def test_rsi_monotonic_up_is_one_hundred():
    series = pd.Series(range(1, 31), dtype=float)
    assert rsi(series, 14).iloc[-1] == pytest.approx(100.0)


def test_macd_frame_shape():
    series = pd.Series(range(1, 61), dtype=float)
    result = macd(series)
    assert list(result.columns) == ["dif", "dea", "macd"]
    assert len(result) == len(series)
