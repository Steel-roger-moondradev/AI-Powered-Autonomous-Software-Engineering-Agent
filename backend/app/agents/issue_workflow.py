
from fastapi import HTTPException
from langgraph.graph import END, START, StateGraph

from app.agents.state import PatchPilotState
from app.services.github import get_issue
from app.agents.issue_analyst import analyze_issue
from app.agents.repair_controller import (
    prepare_repair,
    route_after_review,
)
from app.agents.sandbox_node import sandbox_tests_node
from app.tools.repository_explorer import (
    list_repository_files,
    search_repository,
    read_repository_file,
)
from app.agents.patch_node import generate_patch_node
from app.agents.reviewer import review_patch

async def fetch_issue_node(
    state: PatchPilotState,
) -> dict:
    """Fetch the issue and place its details in shared workflow state."""
    try:
        issue = await get_issue(
            state["owner"],
            state["repo"],
            state["issue_number"],
        )

        return {
            "issue": issue,
            "status": "issue_fetched",
            "errors": [],
        }

    except HTTPException as exc:
        return {
            "status": "failed",
            "errors": [str(exc.detail)],
        }

    except Exception:
        return {
            "status": "failed",
            "errors": ["Unexpected error while fetching the GitHub issue"],
        }
def route_after_fetch(state: PatchPilotState) -> str:
    """Decide whether the workflow should continue after fetching an issue."""

    if state.get("status") == "failed":
        return "end"

    # If no local repository path is provided, stop after fetching.
    if not state.get("repo_path"):
        return "end"

    return "analyze"



def route_after_fetch(state: PatchPilotState) -> str:
    if state.get("status") == "failed":
        return "end"

    if not state.get("repo_path"):
        return "end"

    return "analyze"


def route_after_analysis(state: PatchPilotState) -> str:
    if state.get("status") == "failed":
        return "end"

    return "explore"


def route_after_exploration(state: PatchPilotState) -> str:
    if state.get("status") == "failed":
        return "end"

    return "patch"


def route_after_repair(state: PatchPilotState) -> str:
    if state.get("status") in {
        "needs_human_review",
        "failed",
    }:
        return "human_review"

    return "generate_patch"


    return "patch_node"
def build_issue_workflow():
    graph = StateGraph(PatchPilotState)

    graph.add_node("fetch_issue", fetch_issue_node)
    graph.add_node("issue_analyst", issue_analyst_node)
    graph.add_node("repository_explorer", repository_explorer_node)
    graph.add_node("generate_patch", generate_patch_node)
    graph.add_node("sandbox_tests", sandbox_tests_node)
    graph.add_node("reviewer", review_patch)
    graph.add_node("prepare_repair", prepare_repair)

    graph.add_edge(START, "fetch_issue")

    graph.add_conditional_edges(
        "fetch_issue",
        route_after_fetch,
        {
            "end": END,
            "analyze": "issue_analyst",
        },
    )

    graph.add_conditional_edges(
        "issue_analyst",
        route_after_analysis,
        {
            "end": END,
            "explore": "repository_explorer",
        },
    )

    graph.add_conditional_edges(
        "repository_explorer",
        route_after_exploration,
        {
            "end": END,
            "patch": "generate_patch",
        },
    )

    graph.add_conditional_edges(
        "generate_patch",
        lambda state: (
            "end" if state.get("status") == "failed"
            else "test"
        ),
        {
            "end": END,
            "test": "sandbox_tests",
        },
    )

    graph.add_edge("sandbox_tests", "reviewer")

    graph.add_conditional_edges(
        "reviewer",
        route_after_review,
        {
            "passed_review": END,
            "repair": "prepare_repair",
            "human_review": END,
        },
    )

    graph.add_conditional_edges(
        "prepare_repair",
        route_after_repair,
        {
            "generate_patch": "generate_patch",
            "human_review": END,
        },
    )

    return graph.compile()




async def issue_analyst_node(state: PatchPilotState) -> dict:
    issue = state.get("issue")

    if not issue:
        return {
            "status": "failed",
            "errors": ["Cannot analyze an issue that was not fetched."],
        }

    try:
        analysis = await analyze_issue(issue)

        return {
            "analysis": analysis,
            "status": "analyzed",
        }
    except Exception as exc:
        return {
            "status": "failed",
            "errors": [
                f"Issue analysis failed: {type(exc).__name__}"
            ],
        }



async def repository_explorer_node(
    state: PatchPilotState,
) -> dict:
    repo_path = state.get("repo_path")
    analysis = state.get("analysis", {})

    if state.get("status") == "failed":
        return {}

    if not repo_path:
        return {
            "status": "failed",
            "errors": ["Repository path is missing."],
        }

    try:
        tree = list_repository_files(repo_path)

        terms = analysis.get("search_terms", [])
        if not terms:
            terms = [state.get("issue", {}).get("title", "")]

        terms = [term for term in terms if term.strip()]
        matches = search_repository(repo_path, terms)

        relevant_paths = list(dict.fromkeys(
            match["file"] for match in matches
        ))[:10]

        relevant_files = [
            read_repository_file(repo_path, path)
            for path in relevant_paths
        ]

        return {
            "repository_tree": tree,
            "search_results": matches,
            "relevant_files": relevant_files,
            "status": "completed",
        }

    except Exception as exc:
        return {
            "status": "failed",
            "errors": [
                f"Repository exploration failed: {type(exc).__name__}"
            ],
        }
issue_workflow = build_issue_workflow()
