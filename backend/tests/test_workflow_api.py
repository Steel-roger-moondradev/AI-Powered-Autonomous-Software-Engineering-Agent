import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.db.database import get_db
from app.api import workflows as workflow_api
from app.services.workflow_store import create_workflow_run


@pytest.fixture
def client():
    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker
    from sqlalchemy.pool import StaticPool
    from app.db.database import Base

    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    TestingSessionLocal = sessionmaker(bind=engine)

    def override_get_db():
        with TestingSessionLocal() as db:
            yield db

    app.dependency_overrides[get_db] = override_get_db

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()
    Base.metadata.drop_all(bind=engine)
    engine.dispose()


def test_issue_analysis_persists_result(client, monkeypatch):
    async def fake_invoke(payload):
        return {
            "status": "issue_fetched",
            "issue": {
                "number": payload["issue_number"],
                "title": "Handle connection timeout",
                "state": "open",
            },
            "errors": [],
        }

    monkeypatch.setattr(workflow_api.issue_workflow, "ainvoke", fake_invoke)
    monkeypatch.setattr(
    workflow_api,
    "clone_repository",
    lambda url: {
        "owner": "example",
        "repo": "demo",
        "path": "/tmp/example/demo",
        "already_cloned": True,
    },
)
    response = client.post(
        "/api/v1/workflows/issue-analysis",
        json={"owner": "example", "repo": "demo", "issue_number": 42},
    )

    assert response.status_code == 200
    data = response.json()
    assert data["run_id"] > 0
    assert data["status"] == "issue_fetched"

    saved = client.get(f"/api/v1/workflows/runs/{data['run_id']}")
    assert saved.status_code == 200
    assert saved.json()["issue"]["title"] == "Handle connection timeout"


def test_issue_analysis_persists_failure(client, monkeypatch):
    async def fake_invoke(payload):
        return {
            "status": "failed",
            "issue": None,
            "errors": ["Issue not found"],
        }

    monkeypatch.setattr(workflow_api.issue_workflow, "ainvoke", fake_invoke)
    monkeypatch.setattr(
    workflow_api,
    "clone_repository",
    lambda url: {
        "owner": "example",
        "repo": "demo",
        "path": "/tmp/example/demo",
        "already_cloned": True,
    },
)
    response = client.post(
        "/api/v1/workflows/issue-analysis",
        json={"owner": "example", "repo": "demo", "issue_number": 42},
    )

    assert response.status_code == 502
    run_id = int(response.headers["X-Workflow-Run-ID"])

    saved = client.get(f"/api/v1/workflows/runs/{run_id}")
    assert saved.status_code == 200
    assert saved.json()["status"] == "failed"
    assert "Issue not found" in saved.json()["error"]


def test_retrieve_unknown_run_returns_404(client):
    response = client.get("/api/v1/workflows/runs/99999")
    assert response.status_code == 404
