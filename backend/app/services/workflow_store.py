from sqlalchemy.orm import Session

from app.db.models import WorkflowRun


def create_workflow_run(
    db: Session,
    owner: str,
    repo: str,
    issue_number: int,
) -> WorkflowRun:
    run = WorkflowRun(
        owner=owner,
        repo=repo,
        issue_number=issue_number,
        status="pending",
    )

    db.add(run)
    db.commit()
    db.refresh(run)

    return run


def update_workflow_run(
    db: Session,
    run_id: int,
    status: str,
    issue: dict | None = None,
    result: dict | None = None,
    error: str | None = None,
) -> WorkflowRun | None:
    run = db.get(WorkflowRun, run_id)

    if run is None:
        return None

    run.status = status
    run.issue = issue
    run.result = result
    run.error = error

    db.commit()
    db.refresh(run)

    return run


def get_workflow_run(
    db: Session,
    run_id: int,
) -> WorkflowRun | None:
    return db.get(WorkflowRun, run_id)
