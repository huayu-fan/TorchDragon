import pandas as pd

from torchdragon.analysis.signals import evaluate_symbol


def frame(closes):
    return pd.DataFrame(
        {
            "date": [f"2026-01-{i + 1:02d}" for i in range(len(closes))],
            "close": [float(c) for c in closes],
        }
    )


def test_golden_cross_detected():
    closes = [10] * 25 + [11]
    result = evaluate_symbol(frame(closes))
    assert result["signal"] == "golden_cross"
    assert result["trend"] == "up"


def test_death_cross_detected():
    closes = [10] * 25 + [9]
    result = evaluate_symbol(frame(closes))
    assert result["signal"] == "death_cross"
    assert result["trend"] == "down"


def test_no_signal_on_flat_series():
    result = evaluate_symbol(frame([10] * 40))
    assert result["signal"] is None
    assert len(result["chart"]["close"]) == 40
