
import hashlib
import json

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.agents.issue_workflow import issue_workflow
from app.agents.patch_models import PatchProposal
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


class RejectPatchRequest(BaseModel):
    reason: str = Field(
        default="Rejected by user",
        min_length=1,
        max_length=1000,
    )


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
        "approval_status": run.approval_status,
        "approved_patch_hash": run.approved_patch_hash,
        "pull_request_url": run.pull_request_url,
        "created_at": run.created_at.isoformat(),
        "updated_at": run.updated_at.isoformat(),
    }


def get_validated_proposal(run: WorkflowRun) -> PatchProposal:
    if not isinstance(run.result, dict):
        raise HTTPException(
            status_code=409,
            detail="This workflow has no stored result.",
        )

    raw_proposal = run.result.get("patch_proposal")

    if not isinstance(raw_proposal, dict):
        raise HTTPException(
            status_code=409,
            detail="No patch proposal is available for approval.",
        )

    # Fail closed: a proposal must have successful validation evidence.
    validation = run.result.get("patch_validation")

    if not isinstance(validation, dict):
        raise HTTPException(
            status_code=409,
            detail="Patch validation evidence is missing.",
        )

    validation_passed = (
        validation.get("valid") is True
        or validation.get("is_valid") is True
        or validation.get("status") in {"valid", "passed", "success"}
    )

    if not validation_passed or validation.get("errors"):
        raise HTTPException(
            status_code=409,
            detail="The patch has not passed validation.",
        )

    try:
        return PatchProposal.model_validate(raw_proposal)
    except Exception as exc:
        raise HTTPException(
            status_code=409,
            detail="The stored patch proposal is invalid.",
        ) from exc


def calculate_patch_hash(proposal: PatchProposal) -> str:
    canonical_proposal = json.dumps(
        proposal.model_dump(mode="json"),
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    )

    return hashlib.sha256(
        canonical_proposal.encode("utf-8")
    ).hexdigest()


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


@router.post("/runs/{run_id}/approve")
def approve_patch(
    run_id: int,
    db: Session = Depends(get_db),
):
    run = get_workflow_run(db, run_id)

    if run is None:
        raise HTTPException(
            status_code=404,
            detail="Workflow run not found",
        )

    if run.approval_status != "pending":
        raise HTTPException(
            status_code=409,
            detail=f"Patch is already {run.approval_status}.",
        )

    proposal = get_validated_proposal(run)
    patch_hash = calculate_patch_hash(proposal)

    run.approval_status = "approved"
    run.approved_patch_hash = patch_hash

    db.commit()
    db.refresh(run)

    return {
        "run_id": run.id,
        "approval_status": run.approval_status,
        "approved_patch_hash": run.approved_patch_hash,
        "message": "Patch approved. No pull request has been created yet.",
    }


@router.post("/runs/{run_id}/reject")
def reject_patch(
    run_id: int,
    request: RejectPatchRequest,
    db: Session = Depends(get_db),
):
    run = get_workflow_run(db, run_id)

    if run is None:
        raise HTTPException(
            status_code=404,
            detail="Workflow run not found",
        )

    if run.approval_status != "pending":
        raise HTTPException(
            status_code=409,
            detail=f"Patch is already {run.approval_status}.",
        )

    run.approval_status = "rejected"
    run.approved_patch_hash = None

    # Preserve the existing workflow error, if any.
    rejection = {"reason": request.reason}

    if not isinstance(run.result, dict):
        run.result = {}

    run.result = {
        **run.result,
        "approval_rejection": rejection,
    }

    db.commit()
    db.refresh(run)

    return {
        "run_id": run.id,
        "approval_status": run.approval_status,
        "message": "Patch rejected.",
        "reason": request.reason,
    }
