from torchdragon.data import DemoProvider


def test_demo_history_shape_and_determinism():
    provider = DemoProvider()
    first = provider.history("600519", 60)
    second = provider.history("600519", 60)
    assert list(first.columns) == ["date", "open", "high", "low", "close", "volume"]
    assert len(first) == 60
    assert first["close"].tolist() == second["close"].tolist()


def test_demo_overview_contains_indices_and_breadth():
    overview = DemoProvider().market_overview(["000001", "399001"])
    assert overview["source"] == "demo"
    assert len(overview["indices"]) == 2
    assert set(overview["breadth"]) == {"up", "down", "flat"}
