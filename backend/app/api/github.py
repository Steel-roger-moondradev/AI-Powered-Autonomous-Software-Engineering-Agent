
from fastapi import APIRouter, Path

from app.services.github import get_issue, get_repository


router = APIRouter(tags=["GitHub"])


@router.get("/repos/{owner}/{repo}")
async def repository_details(
    owner: str,
    repo: str,
):
    return await get_repository(owner, repo)


@router.get("/repos/{owner}/{repo}/issues/{issue_number}")
async def issue_details(
    owner: str,
    repo: str,
    issue_number: int = Path(gt=0),
):
    return await get_issue(owner, repo, issue_number)
