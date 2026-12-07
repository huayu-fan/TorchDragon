from torchdragon.analysis.alerts import evaluate_alerts


SNAPSHOTS = [
    {"code": "600519", "name": "贵州茅台", "pct_change": 4.2, "signal": "golden_cross"},
    {"code": "000858", "name": "五粮液", "pct_change": -3.5, "signal": "death_cross"},
    {"code": "300750", "name": "宁德时代", "pct_change": 0.4, "signal": None},
]


def test_price_threshold_alerts():
    rules = [
        {"id": "up", "type": "price_pct_above", "threshold": 3.0, "label": "大涨"},
        {"id": "down", "type": "price_pct_below", "threshold": -3.0, "label": "大跌"},
    ]
    alerts = evaluate_alerts(SNAPSHOTS, rules)
    assert [a["code"] for a in alerts] == ["600519", "000858"]


def test_cross_alerts():
    rules = [
        {"id": "gold", "type": "ma_golden_cross", "label": "金叉"},
        {"id": "death", "type": "ma_death_cross", "label": "死叉"},
    ]
    alerts = evaluate_alerts(SNAPSHOTS, rules)
    assert [a["id"] for a in alerts] == ["gold", "death"]


def test_no_rules_returns_empty():
    assert evaluate_alerts(SNAPSHOTS, []) == []
