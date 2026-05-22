from src.telemetry.loop_detector import LoopDetector


def test_no_loop():
    ld = LoopDetector(window_size=5)
    ld.check("a:1"); ld.check("b:2"); ld.check("a:3")
    assert not ld.check("c:4")


def test_loop_detected():
    ld = LoopDetector(window_size=5)
    ld.check("x:1"); ld.check("x:1"); ld.check("x:1")
    assert ld.check("x:1")  # 3+ identical = loop


def test_different_params_no_loop():
    ld = LoopDetector(window_size=5)
    ld.check("x:1"); ld.check("x:2"); ld.check("x:3"); ld.check("x:1")
    assert not ld.check("x:4")


def test_reset():
    ld = LoopDetector(window_size=5)
    ld.check("x:1"); ld.check("x:1"); ld.check("x:1")
    ld.reset()
    assert not ld.check("x:1")
