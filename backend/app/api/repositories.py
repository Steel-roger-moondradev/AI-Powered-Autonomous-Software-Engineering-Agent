
from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field

from app.services.repository import (
    build_file_tree,
    clone_repository,
    read_file,
    search_code,
)


router = APIRouter(prefix="/repositories", tags=["Repositories"])


class CloneRequest(BaseModel):
    url: str = Field(min_length=1, max_length=300)


def execute(operation, *args, **kwargs):
    try:
        return operation(*args, **kwargs)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/clone")
def clone(request: CloneRequest):
    return execute(clone_repository, request.url)


@router.get("/{owner}/{repo}/tree")
def repository_tree(owner: str, repo: str):
    return execute(build_file_tree, owner, repo)


@router.get("/{owner}/{repo}/search")
def repository_search(
    owner: str,
    repo: str,
    q: str = Query(min_length=1, max_length=200),
    limit: int = Query(default=20, ge=1, le=100),
):
    return execute(search_code, owner, repo, q, limit)


@router.get("/{owner}/{repo}/file")
def repository_file(
    owner: str,
    repo: str,
    path: str = Query(min_length=1, max_length=500),
    start_line: int = Query(default=1, ge=1),
    end_line: int = Query(default=200, ge=1),
):
    return execute(
        read_file,
        owner,
        repo,
        path,
        start_line,
        end_line,
    )
