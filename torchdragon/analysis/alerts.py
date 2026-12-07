"""Rule evaluation for the monitoring dashboard."""

from __future__ import annotations

from typing import Any


def evaluate_alerts(
    snapshots: list[dict[str, Any]], rules: list[dict[str, Any]]
) -> list[dict[str, Any]]:
    """Return triggered alerts.

    Each snapshot needs at least ``code`` and ``name``. Rules may reference
    ``pct_change`` or the moving-average ``signal`` produced by ``evaluate_symbol``.
    """
    triggered: list[dict[str, Any]] = []
    for rule in rules:
        kind = rule.get("type")
        threshold = rule.get("threshold")
        for item in snapshots:
            matched = False
            detail = ""
            if kind == "price_pct_above" and threshold is not None:
                value = item.get("pct_change")
                if value is not None and float(value) >= float(threshold):
                    matched = True
                    detail = f"涨跌幅 {float(value):+.2f}%"
            elif kind == "price_pct_below" and threshold is not None:
                value = item.get("pct_change")
                if value is not None and float(value) <= float(threshold):
                    matched = True
                    detail = f"涨跌幅 {float(value):+.2f}%"
            elif kind == "ma_golden_cross":
                if item.get("signal") == "golden_cross":
                    matched = True
                    detail = "MA 金叉"
            elif kind == "ma_death_cross":
                if item.get("signal") == "death_cross":
                    matched = True
                    detail = "MA 死叉"
            if matched:
                triggered.append(
                    {
                        "id": rule.get("id", kind),
                        "label": rule.get("label", kind),
                        "code": item.get("code"),
                        "name": item.get("name", item.get("code")),
                        "detail": detail,
                    }
                )
    return triggered
