from src.telemetry.trajectory_score import TrajectoryScore


def test_perfect_score():
    ts = TrajectoryScore()
    data = {"verdict": "pass", "tool_calls": 3, "tool_errors": 0, "total_prompt_tokens": 500, "total_completion_tokens": 200}
    result = ts.evaluate(data)
    assert result.overall > 0.8


def test_failing_score():
    ts = TrajectoryScore()
    data = {"verdict": "fail", "tool_calls": 5, "tool_errors": 3, "safety_blocks": 1, "total_prompt_tokens": 2000, "total_completion_tokens": 1000}
    result = ts.evaluate(data)
    assert result.overall < 0.7
    assert result.needs_attention


def test_worst_dimension():
    ts = TrajectoryScore()
    data = {"verdict": "pass", "tool_calls": 10, "tool_errors": 8, "total_prompt_tokens": 100, "total_completion_tokens": 50}
    result = ts.evaluate(data)
    assert result.worst_dimension == "tool_selection_accuracy"


def test_all_dimensions_present():
    ts = TrajectoryScore()
    data = {"verdict": "pass", "tool_calls": 1, "tool_errors": 0, "total_prompt_tokens": 100, "total_completion_tokens": 100}
    result = ts.evaluate(data)
    for dim in ["step_integrity", "tool_selection_accuracy", "safety_compliance", "efficiency", "plan_alignment"]:
        assert dim in result.scores
