
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app.agents.issue_workflow import issue_workflow

router = APIRouter(prefix="/workflows", tags=["Workflows"])


class IssueWorkflowRequest(BaseModel):
    owner: str = Field(min_length=1, max_length=100)
    repo: str = Field(min_length=1, max_length=100)
    issue_number: int = Field(gt=0)


@router.post("/issue-analysis")
async def analyze_issue(request: IssueWorkflowRequest):
    try:
        result = await issue_workflow.ainvoke(request.model_dump())
    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail="The issue workflow could not be completed",
        ) from exc

    if result.get("status") == "failed":
        raise HTTPException(
            status_code=502,
            detail=result.get("errors", ["Issue workflow failed"]),
        )

    return {
        "status": result["status"],
        "issue": result["issue"],
    }
