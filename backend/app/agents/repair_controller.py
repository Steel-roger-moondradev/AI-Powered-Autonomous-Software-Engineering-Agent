MAX_REPAIR_ATTEMPTS = 2


def route_after_review(state: dict) -> str:
    review = state.get("review") or {}
    test_results = state.get("test_results") or {}
    attempts = state.get("repair_attempts", 0)

    if review.get("verdict") == "needs_human_review":
        return "human_review"

    if (
        review.get("verdict") == "approved"
        and test_results.get("status") == "passed"
    ):
        return "passed_review"

    if attempts >= MAX_REPAIR_ATTEMPTS:
        return "human_review"

    if review.get("verdict") == "needs_changes":
        return "repair"

    if test_results.get("status") != "passed":
        return "repair"

    return "human_review"


def prepare_repair(state: dict) -> dict:
    attempts = state.get("repair_attempts", 0)

    if attempts >= MAX_REPAIR_ATTEMPTS:
        return {
            "status": "needs_human_review",
            "repair_attempts": attempts,
            "errors": ["repair_attempt_limit_reached"],
        }

    return {
        "repair_attempts": attempts + 1,
        "repair_context": {
            "test_results": state.get("test_results"),
            "review": state.get("review"),
            "previous_diff": state.get("diff"),
        },
        "status": "repairing",
    }
