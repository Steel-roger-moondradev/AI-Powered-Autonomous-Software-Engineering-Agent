
from typing import Any, TypedDict


class PatchPilotState(TypedDict, total=False):
    # Input
    owner: str
    repo: str
    issue_number: int

    # GitHub issue
    issue: dict[str, Any]

    # Repository analysis (populated in later days)
    repository_tree: dict[str, Any]
    relevant_files: list[dict[str, Any]]
    search_results: list[dict[str, Any]]

    # Future agent outputs
    analysis: dict[str, Any]
    proposed_changes: list[dict[str, Any]]
    test_results: dict[str, Any]
    review: dict[str, Any]

    # Workflow tracking
    status: str
    errors: list[str]
