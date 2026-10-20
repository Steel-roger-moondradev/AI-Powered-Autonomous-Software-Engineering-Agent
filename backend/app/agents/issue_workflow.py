
import asyncio
import re
import traceback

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
from app.services.repository import clone_repository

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

async def prepare_repository_node(state: PatchPilotState) -> dict:
    """Clone the GitHub repository and store its local path."""
    owner = state.get("owner")
    repo = state.get("repo")

    if not owner or not repo:
        return {
            "status": "failed",
            "errors": ["GitHub owner or repository name is missing."],
        }

    try:
        repository = await asyncio.to_thread(
            clone_repository,
            f"https://github.com/{owner}/{repo}.git",
        )

        return {
            "repo_path": repository["path"],
            "status": "repository_ready",
        }

    except Exception as exc:
        return {
            "status": "failed",
            "errors": [
                f"Repository preparation failed: {type(exc).__name__}: {exc}"
            ],
        }

def route_after_fetch(state: PatchPilotState) -> str:
    if state.get("status") == "failed":
        return "end"

    return "prepare_repository"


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


def build_issue_workflow():
    graph = StateGraph(PatchPilotState)

    graph.add_node("fetch_issue", fetch_issue_node)
    graph.add_node("issue_analyst", issue_analyst_node)
    graph.add_node("repository_explorer", repository_explorer_node)
    graph.add_node("generate_patch", generate_patch_node)
    graph.add_node("sandbox_tests", sandbox_tests_node)
    graph.add_node("reviewer", review_patch)
    graph.add_node("prepare_repair", prepare_repair)
    graph.add_node("prepare_repository", prepare_repository_node)

    graph.add_edge(START, "fetch_issue")

    graph.add_conditional_edges(
    "fetch_issue",
    route_after_fetch,
    {
        "end": END,
        "prepare_repository": "prepare_repository",
    },
)

    graph.add_conditional_edges(
        "prepare_repository",
        lambda state: (
            "analyze"
            if state.get("status") == "repository_ready"
            else "end"
        ),
        {
            "analyze": "issue_analyst",
            "end": END,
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
        import traceback

        traceback.print_exc()

        return {
            "status": "failed",
            "errors": [
                f"Issue analysis failed: {type(exc).__name__}: {exc}"
            ],
        }







async def repository_explorer_node(
    state: PatchPilotState,
) -> dict:
    """Find and read repository files relevant to the GitHub issue."""
    if state.get("status") == "failed":
        return {}

    repo_path = state.get("repo_path")
    analysis = state.get("analysis") or {}
    issue = state.get("issue") or {}

    if not repo_path:
        return {
            "status": "failed",
            "errors": ["Repository path is missing."],
        }

    try:
        tree = list_repository_files(repo_path)

        issue_text = (
            f"{issue.get('title', '')} "
            f"{issue.get('body') or ''}"
        ).lower()

        analysis_terms = analysis.get("search_terms", [])
        if not isinstance(analysis_terms, list):
            analysis_terms = []

        stopwords = {
            "this", "that", "with", "from", "have", "will",
            "would", "could", "should", "there", "their",
            "they", "them", "then", "than", "into", "when",
            "what", "where", "which", "please", "remove",
            "change", "make", "issue", "need", "want", "also",
            "only", "adding", "feature", "bottom",
        }

        issue_terms = [
            word
            for word in re.findall(r"[a-zA-Z_]{3,}", issue_text)
            if word not in stopwords
        ]

        # Search each strategy independently. A few irrelevant matches
        # from one strategy should not block the other strategies.
        search_groups = [
            [
                str(term).strip()
                for term in analysis_terms
                if str(term).strip()
            ],
            [
                "status bar",
                "statusbar",
                "StatusBar",
                "footer",
                "bottom bar",
                "EditorPage",
                "editor layout",
            ],
            list(dict.fromkeys(issue_terms))[:20],
        ]

        matches_by_path = {}

        for search_terms in search_groups:
            if not search_terms:
                continue

            results = search_repository(repo_path, search_terms)

            print("Search terms:", search_terms)
            print("Matches found:", len(results))

            for match in results:
                path = match.get("file")
                if not isinstance(path, str) or not path:
                    continue

                # Keep the first result for each path.
                if path not in matches_by_path:
                    matches_by_path[path] = match

        # Use path names as additional evidence when the issue concerns
        # a visible UI element such as an editor status bar.
        path_hints = (
            "editor",
            "status",
            "footer",
            "layout",
            "app.tsx",
        )

        hinted_paths = [
            path
            for path in tree
            if isinstance(path, str)
            and any(hint in path.lower() for hint in path_hints)
        ]

        for path in hinted_paths:
            if path not in matches_by_path:
                matches_by_path[path] = {
                    "file": path,
                    "score": 0,
                    "source": "path_hint",
                }

        # Prioritize paths likely to render the affected UI.
        def relevance_score(match: dict) -> int:
            path = match["file"].lower()
            score = 0

            if "editorpage" in path or "editor_page" in path:
                score += 10
            if "statusbar" in path or "status_bar" in path:
                score += 10
            if "footer" in path:
                score += 7
            if "editor" in path:
                score += 5
            if "layout" in path or "app.tsx" in path:
                score += 3
            if "test" in path or "node_modules" in path:
                score -= 10

            return score

        ranked_matches = sorted(
            matches_by_path.values(),
            key=relevance_score,
            reverse=True,
        )

        relevant_paths = [
            match["file"]
            for match in ranked_matches[:10]
        ]

        relevant_files = []

        for path in relevant_paths:
            try:
                item = read_repository_file(repo_path, path)

                if (
                    isinstance(item, dict)
                    and isinstance(item.get("file"), str)
                    and isinstance(item.get("content"), str)
                ):
                    relevant_files.append(item)
                else:
                    print("Skipping invalid file evidence:", path)

            except Exception as exc:
                print(
                    f"Could not read repository file {path}: "
                    f"{type(exc).__name__}: {exc}"
                )

        print("\n========== REPOSITORY EXPLORER DEBUG ==========")
        print("Repository path:", repo_path)
        print("Issue title:", issue.get("title"))
        print("Relevant paths:", relevant_paths)
        print("Relevant file count:", len(relevant_files))

        for item in relevant_files:
            print(
                "File:",
                item["file"],
                "| Characters:",
                len(item["content"]),
            )

        print("===============================================\n")

        if not relevant_files:
            return {
                "status": "failed",
                "errors": [
                    "Repository exploration found no readable source files. "
                    "Check the repository tree and search implementation."
                ],
                "repository_tree": tree,
                "search_results": list(matches_by_path.values()),
                "relevant_files": [],
            }

        return {
            "repository_tree": tree,
            "search_results": ranked_matches,
            "relevant_files": relevant_files,
            "status": "completed",
            "errors": [],
        }

    except Exception as exc:
        traceback.print_exc()

        return {
            "status": "failed",
            "errors": [
                f"Repository exploration failed: "
                f"{type(exc).__name__}: {exc}"
            ],
        }


issue_workflow = build_issue_workflow()
