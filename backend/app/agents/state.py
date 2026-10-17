
from typing import Any
from typing_extensions import TypedDict


class PatchPilotState(TypedDict, total=False):
    owner: str
    repo: str
    issue_number: int

    # Repository access
    repo_path: str
    repository_tree: list[str]
    relevant_files: list[dict[str, Any]]
    search_results: list[dict[str, Any]]

    # Issue analysis
    issue: dict[str, Any]
    analysis: dict[str, Any]

    # Patch generation and validation
    proposed_changes: list[dict[str, Any]]
    patch_proposal: dict[str, Any]
    patch_validation: dict[str, Any]
    patch_diff: str
    diff: str

    # Sandbox and review
    test_results: dict[str, Any]
    review: dict[str, Any]

    # Bounded repair loop
    repair_attempts: int
    repair_context: dict[str, Any]

    # Workflow tracking
    status: str
    errors: list[str]
