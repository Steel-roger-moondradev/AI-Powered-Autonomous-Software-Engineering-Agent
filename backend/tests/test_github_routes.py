
from fastapi.testclient import TestClient

from app.main import app
import app.api.github as github_api


client = TestClient(app)


def test_repository_endpoint(monkeypatch):
    async def fake_get_repository(owner, repo):
        return {
            "name": repo,
            "full_name": f"{owner}/{repo}",
            "default_branch": "main",
        }

    monkeypatch.setattr(
        github_api,
        "get_repository",
        fake_get_repository,
    )

    response = client.get("/api/v1/repos/example/demo")

    assert response.status_code == 200
    assert response.json()["full_name"] == "example/demo"


def test_issue_endpoint(monkeypatch):
    async def fake_get_issue(owner, repo, issue_number):
        return {
            "number": issue_number,
            "title": "Missing validation",
            "state": "open",
            "comments": [],
        }

    monkeypatch.setattr(
        github_api,
        "get_issue",
        fake_get_issue,
    )

    response = client.get(
        "/api/v1/repos/example/demo/issues/7"
    )

    assert response.status_code == 200
    assert response.json()["number"] == 7


def test_issue_number_must_be_positive():
    response = client.get(
        "/api/v1/repos/example/demo/issues/0"
    )

    assert response.status_code == 422
