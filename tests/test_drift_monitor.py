from src.telemetry.drift_monitor import DriftMonitor


def test_no_drift_identical():
    dm = DriftMonitor(threshold=0.7)
    dm.record("开灯 turn on lights", "turn on lights")
    assert dm.average_score >= 0.5  # "turn" overlaps


def test_records_stored():
    dm = DriftMonitor(threshold=0.7)
    dm.record("开灯", "关灯")
    assert len(dm.history) == 1


def test_history_limit():
    dm = DriftMonitor(threshold=0.7, max_history=3)
    for i in range(5):
        dm.record(f"input_{i}", f"output_{i}")
    assert len(dm.history) == 3
    assert dm.history[-1].user_intent == "input_4"


def test_drift_rate():
    dm = DriftMonitor(threshold=0.9, max_history=10)
    dm.record("hello world", "goodbye world")  # 0.33
    dm.record("same same", "same same")  # 1.0
    assert dm.drift_rate == 0.5  # 1 of 2 below 0.9
