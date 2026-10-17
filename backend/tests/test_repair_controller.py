from app.agents.repair_controller import (
    MAX_REPAIR_ATTEMPTS,
    prepare_repair,
    route_after_review,
)


def test_passed_review_is_terminal():
    state = {
        "review": {"verdict": "approved"},
        "test_results": {"status": "passed"},
        "repair_attempts": 0,
    }

    assert route_after_review(state) == "passed_review"


def test_failed_tests_allow_repair():
    state = {
        "review": {"verdict": "needs_changes"},
        "test_results": {"status": "failed"},
        "repair_attempts": 0,
    }

    assert route_after_review(state) == "repair"


def test_maximum_attempts_require_human_review():
    state = {
        "review": {"verdict": "needs_changes"},
        "test_results": {"status": "failed"},
        "repair_attempts": MAX_REPAIR_ATTEMPTS,
    }

    assert route_after_review(state) == "human_review"


def test_reviewer_uncertainty_requires_human_review():
    state = {
        "review": {"verdict": "needs_human_review"},
        "test_results": {"status": "passed"},
        "repair_attempts": 0,
    }

    assert route_after_review(state) == "human_review"


def test_prepare_repair_increments_attempt_count():
    state = {
        "repair_attempts": 0,
        "test_results": {"status": "failed"},
        "review": {"verdict": "needs_changes"},
        "diff": "old diff",
    }

    result = prepare_repair(state)

    assert result["repair_attempts"] == 1
    assert result["status"] == "repairing"
    assert result["repair_context"]["previous_diff"] == "old diff"


def test_prepare_repair_does_not_exceed_limit():
    state = {
        "repair_attempts": MAX_REPAIR_ATTEMPTS,
        "test_results": {"status": "failed"},
        "review": {"verdict": "needs_changes"},
        "diff": "old diff",
    }

    result = prepare_repair(state)

    assert result["status"] == "needs_human_review"
    assert result["repair_attempts"] == MAX_REPAIR_ATTEMPTS