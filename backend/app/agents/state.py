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
    proposed_changes: list[dict[str, Any]]

    # Future workflow stages
    test_results: dict[str, Any]
    review: dict[str, Any]

    status: str
    errors: list[str]

    patch_proposal: dict
patch_diff: str
patch_validation: dict