
from collections.abc import Iterable, Mapping
from statistics import mean
from typing import Any


def safe_rate(numerator: int, denominator: int) -> float:
    """Return a rate between 0 and 1, or 0 when no samples exist."""
    if denominator <= 0:
        return 0.0
    return numerator / denominator


def evaluate_runs(
    runs: Iterable[Mapping[str, Any]],
) -> dict[str, float | int]:
    """
    Each run may contain:
      relevant_files, retrieved_files, patch_valid, patch_applied,
      tests_passed, repair_succeeded, false_approval, duration_seconds.
    """
    records = list(runs)
    count = len(records)

    relevant_total = sum(
        len(set(run.get("relevant_files", []))) for run in records
    )
    retrieved_total = sum(
        len(set(run.get("retrieved_files", []))) for run in records
    )
    relevant_retrieved = sum(
        len(
            set(run.get("relevant_files", []))
            & set(run.get("retrieved_files", []))
        )
        for run in records
    )

    durations = [
        float(run["duration_seconds"])
        for run in records
        if run.get("duration_seconds") is not None
    ]

    return {
        "runs": count,
        "retrieval_precision": safe_rate(
            relevant_retrieved, retrieved_total
        ),
        "retrieval_recall": safe_rate(
            relevant_retrieved, relevant_total
        ),
        "patch_validity_rate": safe_rate(
            sum(bool(run.get("patch_valid")) for run in records), count
        ),
        "patch_application_rate": safe_rate(
            sum(bool(run.get("patch_applied")) for run in records), count
        ),
        "test_pass_rate": safe_rate(
            sum(bool(run.get("tests_passed")) for run in records), count
        ),
        "repair_success_rate": safe_rate(
            sum(bool(run.get("repair_succeeded")) for run in records), count
        ),
        "false_approvals": sum(
            bool(run.get("false_approval")) for run in records
        ),
        "mean_duration_seconds": mean(durations) if durations else 0.0,
    }
