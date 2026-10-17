import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.db.database import Base
from app.db.models import WorkflowRun
from app.services.workflow_store import (
    create_workflow_run,
    get_workflow_run,
    update_workflow_run,
)


@pytest.fixture
def db_session():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)

    TestingSessionLocal = sessionmaker(
        bind=engine,
        autocommit=False,
        autoflush=False,
    )

    with TestingSessionLocal() as session:
        yield session

    Base.metadata.drop_all(bind=engine)
    engine.dispose()


def test_create_workflow_run(db_session):
    run = create_workflow_run(
        db_session,
        owner="example",
        repo="demo",
        issue_number=42,
    )

    assert run.id is not None
    assert run.owner == "example"
    assert run.repo == "demo"
    assert run.issue_number == 42
    assert run.status == "pending"


def test_update_and_retrieve_workflow_run(db_session):
    run = create_workflow_run(
        db_session,
        owner="example",
        repo="demo",
        issue_number=42,
    )

    updated = update_workflow_run(
        db_session,
        run.id,
        status="issue_fetched",
        issue={
            "number": 42,
            "title": "Handle connection timeout",
            "state": "open",
        },
        result={"status": "issue_fetched"},
    )

    assert updated is not None
    assert updated.status == "issue_fetched"

    fetched = get_workflow_run(db_session, run.id)

    assert fetched is not None
    assert fetched.issue["title"] == "Handle connection timeout"
    assert fetched.result["status"] == "issue_fetched"


def test_get_nonexistent_workflow_run(db_session):
    assert get_workflow_run(db_session, 9999) is None


def test_update_nonexistent_workflow_run(db_session):
    assert update_workflow_run(
        db_session,
        run_id=9999,
        status="failed",
        error="Workflow not found",
    ) is None
