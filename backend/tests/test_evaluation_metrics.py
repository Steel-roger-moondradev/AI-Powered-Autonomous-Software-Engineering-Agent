
import pytest

from app.evaluation.metrics import evaluate_runs, safe_rate


def test_safe_rate():
    assert safe_rate(3, 4) == pytest.approx(0.75)
    assert safe_rate(0, 0) == 0.0


def test_evaluate_runs():
    runs = [
        {
            "relevant_files": ["a.py", "b.py"],
            "retrieved_files": ["a.py", "c.py"],
            "patch_valid": True,
            "patch_applied": True,
            "tests_passed": True,
            "repair_succeeded": True,
            "false_approval": False,
            "duration_seconds": 2.0,
        },
        {
            "relevant_files": ["c.py"],
            "retrieved_files": ["c.py"],
            "patch_valid": False,
            "patch_applied": False,
            "tests_passed": False,
            "repair_succeeded": False,
            "false_approval": True,
            "duration_seconds": 4.0,
        },
    ]

    result = evaluate_runs(runs)

    assert result["runs"] == 2
    assert result["retrieval_precision"] == pytest.approx(2 / 3)
    assert result["retrieval_recall"] == pytest.approx(2 / 3)
    assert result["patch_validity_rate"] == pytest.approx(0.5)
    assert result["patch_application_rate"] == pytest.approx(0.5)
    assert result["test_pass_rate"] == pytest.approx(0.5)
    assert result["repair_success_rate"] == pytest.approx(0.5)
    assert result["false_approvals"] == 1
    assert result["mean_duration_seconds"] == pytest.approx(3.0)


def test_empty_runs():
    result = evaluate_runs([])

    assert result["runs"] == 0
    assert result["retrieval_precision"] == 0.0
    assert result["repair_success_rate"] == 0.0
    assert result["mean_duration_seconds"] == 0.0
