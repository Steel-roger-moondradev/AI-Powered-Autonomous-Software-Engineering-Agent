
import pytest
from fastapi import HTTPException

import app.agents.issue_workflow as workflow


@pytest.mark.asyncio
async def test_workflow_fetches_issue(monkeypatch):
    async def fake_get_issue(owner, repo, issue_number):
        return {
            "number": issue_number,
            "title": "Handle connection timeout",
            "state": "open",
        }

    monkeypatch.setattr(workflow, "get_issue", fake_get_issue)

    result = await workflow.issue_workflow.ainvoke(
        {
            "owner": "example",
            "repo": "demo",
            "issue_number": 42,
        }
    )

    assert result["status"] == "issue_fetched"
    assert result["issue"]["number"] == 42
    assert result["issue"]["title"] == "Handle connection timeout"


@pytest.mark.asyncio
async def test_workflow_handles_github_error(monkeypatch):
    async def fake_get_issue(owner, repo, issue_number):
        raise HTTPException(status_code=404, detail="Issue not found")

    monkeypatch.setattr(workflow, "get_issue", fake_get_issue)

    result = await workflow.issue_workflow.ainvoke(
        {
            "owner": "example",
            "repo": "demo",
            "issue_number": 42,
        }
    )
    print("WORKFLOW RESULT:", result)

    assert result["status"] == "failed"
    assert "Issue not found" in result["errors"][0]
