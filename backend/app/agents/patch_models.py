
from typing import Literal

from pydantic import BaseModel, Field


class FileChange(BaseModel):
    path: str = Field(
        min_length=1,
        max_length=300,
        description="Repository-relative file path",
    )
    operation: Literal["modify", "create"]
    rationale: str = Field(max_length=2000)
    original_content: str | None = None
    updated_content: str = Field(max_length=100_000)


class PatchProposal(BaseModel):
    summary: str = Field(min_length=1, max_length=1000)
    changes: list[FileChange] = Field(
        min_length=1,
        max_length=10,
    )
    assumptions: list[str] = Field(default_factory=list)
    risks: list[str] = Field(default_factory=list)
    tests_to_run: list[str] = Field(default_factory=list)
