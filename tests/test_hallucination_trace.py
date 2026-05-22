from src.telemetry.hallucination_trace import HallucinationTracer


def test_capture_accurate():
    ht = HallucinationTracer()
    record = ht.capture(
        tool_name="set_device_state",
        tool_args={"device": "light", "action": "on"},
        tool_raw_output={"success": True, "device": "light", "action": "on"},
        llm_interpretation="light has been turned on successfully",
    )
    assert record.is_accurate


def test_capture_inaccurate_missing():
    ht = HallucinationTracer()
    record = ht.capture(
        tool_name="set_temp",
        tool_args={"device": "ac", "temp": 24},
        tool_raw_output={"success": True, "temperature": 24},
        llm_interpretation="AC set to 24 degrees",  # "success" and "temperature" missing
    )
    # "success" and "24" are in raw but not mentioned
    assert not record.is_accurate


def test_accuracy_rate():
    ht = HallucinationTracer()
    ht.capture("t", {}, {"result": "ok"}, "ok result processed")
    ht.capture("t", {}, {"result": "ok"}, "completely wrong summary")
    assert ht.accuracy_rate == 0.5


def test_max_records():
    ht = HallucinationTracer(max_records=3)
    for i in range(5):
        ht.capture("t", {}, {"i": i}, f"result {i}")
    assert len(ht.records) == 3
