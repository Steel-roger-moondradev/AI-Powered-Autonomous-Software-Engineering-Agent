
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.agents.issue_workflow import issue_workflow
from app.db.database import get_db
from app.db.models import WorkflowRun
from app.services.workflow_store import (
    create_workflow_run,
    get_workflow_run,
    update_workflow_run,
)

router = APIRouter(prefix="/workflows", tags=["Workflows"])


class IssueWorkflowRequest(BaseModel):
    owner: str = Field(min_length=1, max_length=100)
    repo: str = Field(min_length=1, max_length=100)
    issue_number: int = Field(gt=0)


def serialize_workflow_run(run: WorkflowRun) -> dict:
    return {
        "run_id": run.id,
        "owner": run.owner,
        "repo": run.repo,
        "issue_number": run.issue_number,
        "status": run.status,
        "issue": run.issue,
        "result": run.result,
        "error": run.error,
        "created_at": run.created_at.isoformat(),
        "updated_at": run.updated_at.isoformat(),
    }


@router.post("/issue-analysis")
async def analyze_issue(
    request: IssueWorkflowRequest,
    db: Session = Depends(get_db),
):
    run = create_workflow_run(
        db=db,
        owner=request.owner,
        repo=request.repo,
        issue_number=request.issue_number,
    )

    try:
        result = await issue_workflow.ainvoke(request.model_dump())
    except Exception as exc:
        error_message = "The issue workflow could not be completed"

        update_workflow_run(
            db=db,
            run_id=run.id,
            status="failed",
            result={"status": "failed"},
            error=error_message,
        )

        raise HTTPException(
            status_code=500,
            detail=error_message,
            headers={"X-Workflow-Run-ID": str(run.id)},
        ) from exc

    status = result.get("status", "unknown")
    issue = result.get("issue")
    errors = result.get("errors", [])

    if status == "failed":
        error_message = "; ".join(str(error) for error in errors)
        if not error_message:
            error_message = "Issue workflow failed"

        update_workflow_run(
            db=db,
            run_id=run.id,
            status="failed",
            issue=issue,
            result=result,
            error=error_message,
        )

        raise HTTPException(
            status_code=502,
            detail=errors or ["Issue workflow failed"],
            headers={"X-Workflow-Run-ID": str(run.id)},
        )

    update_workflow_run(
        db=db,
        run_id=run.id,
        status=status,
        issue=issue,
        result=result,
    )

    return {
        "run_id": run.id,
        "status": status,
        "issue": issue,
    }


@router.get("/runs/{run_id}")
def retrieve_workflow_run(
    run_id: int,
    db: Session = Depends(get_db),
):
    run = get_workflow_run(db, run_id)

    if run is None:
        raise HTTPException(
            status_code=404,
            detail="Workflow run not found",
        )

    return serialize_workflow_run(run)
