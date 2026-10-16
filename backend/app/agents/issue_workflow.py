
from fastapi import HTTPException
from langgraph.graph import END, START, StateGraph

from app.agents.state import PatchPilotState
from app.services.github import get_issue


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


def build_issue_workflow():
    graph = StateGraph(PatchPilotState)

    graph.add_node("fetch_issue", fetch_issue_node)

    graph.add_edge(START, "fetch_issue")
    graph.add_edge("fetch_issue", END)

    return graph.compile()


issue_workflow = build_issue_workflow()
