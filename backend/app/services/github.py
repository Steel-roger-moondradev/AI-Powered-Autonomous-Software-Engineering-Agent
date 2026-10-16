
import httpx
from fastapi import HTTPException

from app.config import get_settings


GITHUB_API = "https://api.github.com"


def get_headers() -> dict[str, str]:
    settings = get_settings()

    headers = {
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
    }

    if settings.github_token:
        headers["Authorization"] = (
            f"Bearer {settings.github_token.get_secret_value()}"
        )

    return headers


async def github_get(path: str) -> dict | list:
    url = f"{GITHUB_API}{path}"

    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            response = await client.get(url, headers=get_headers())

    except httpx.TimeoutException as exc:
        raise HTTPException(
            status_code=504,
            detail="GitHub API request timed out",
        ) from exc

    except httpx.RequestError as exc:
        raise HTTPException(
            status_code=502,
            detail="Unable to connect to GitHub",
        ) from exc

    if response.status_code == 404:
        raise HTTPException(
            status_code=404,
            detail="GitHub resource not found or inaccessible",
        )

    if response.status_code == 401:
        raise HTTPException(
            status_code=502,
            detail="GitHub authentication failed; check server configuration",
        )

    if response.status_code == 403:
        if response.headers.get("X-RateLimit-Remaining") == "0":
            raise HTTPException(
                status_code=429,
                detail="GitHub API rate limit exceeded",
            )

        raise HTTPException(
            status_code=502,
            detail="GitHub denied the API request; check token permissions",
        )

    if response.status_code >= 400:
        raise HTTPException(
            status_code=502,
            detail=f"GitHub API returned status {response.status_code}",
        )

    return response.json()


async def get_repository(owner: str, repo: str) -> dict:
    data = await github_get(f"/repos/{owner}/{repo}")

    return {
        "id": data["id"],
        "name": data["name"],
        "full_name": data["full_name"],
        "description": data.get("description"),
        "default_branch": data["default_branch"],
        "html_url": data["html_url"],
        "language": data.get("language"),
        "private": data["private"],
        "open_issues_count": data["open_issues_count"],
    }


async def get_issue(
    owner: str,
    repo: str,
    issue_number: int,
) -> dict:
    issue = await github_get(
        f"/repos/{owner}/{repo}/issues/{issue_number}"
    )

    # GitHub's issues endpoint also returns pull requests.
    if "pull_request" in issue:
        raise HTTPException(
            status_code=422,
            detail="The specified number refers to a pull request, not an issue",
        )

    comments = await github_get(
        f"/repos/{owner}/{repo}/issues/{issue_number}/comments?per_page=100"
    )

    return {
        "number": issue["number"],
        "title": issue["title"],
        "body": issue.get("body"),
        "state": issue["state"],
        "html_url": issue["html_url"],
        "created_at": issue["created_at"],
        "updated_at": issue["updated_at"],
        "user": issue["user"]["login"],
        "labels": [label["name"] for label in issue.get("labels", [])],
        "comments_count": issue["comments"],
        "comments": [
            {
                "user": comment["user"]["login"],
                "body": comment["body"],
                "created_at": comment["created_at"],
            }
            for comment in comments
        ],
    }
