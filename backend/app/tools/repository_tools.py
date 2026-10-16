
from pydantic import BaseModel, ConfigDict, Field

from app.services.repository import (
    build_file_tree,
    clone_repository,
    read_file,
    search_code,
)
from app.tools.registry import Tool, ToolRegistry


class StrictInput(BaseModel):
    model_config = ConfigDict(extra="forbid")


class CloneRepositoryInput(StrictInput):
    url: str = Field(
        min_length=1,
        max_length=300,
        description="HTTPS URL of a GitHub repository",
    )


class RepositoryInput(StrictInput):
    owner: str = Field(min_length=1, max_length=100)
    repo: str = Field(min_length=1, max_length=100)


class SearchCodeInput(RepositoryInput):
    query: str = Field(min_length=1, max_length=200)
    limit: int = Field(default=20, ge=1, le=100)


class ReadFileInput(RepositoryInput):
    file_path: str = Field(min_length=1, max_length=500)
    start_line: int = Field(default=1, ge=1)
    end_line: int = Field(default=200, ge=1, le=400)


def build_tool_registry() -> ToolRegistry:
    registry = ToolRegistry()

    registry.register(
        Tool(
            name="clone_repository",
            description=(
                "Clone a public or accessible GitHub repository into "
                "PatchPilot's local workspace. Never execute its code."
            ),
            args_schema=CloneRepositoryInput,
            function=clone_repository,
        )
    )

    registry.register(
        Tool(
            name="get_repository_tree",
            description=(
                "List source files and summarize the languages in a "
                "repository that has already been cloned."
            ),
            args_schema=RepositoryInput,
            function=build_file_tree,
        )
    )

    registry.register(
        Tool(
            name="search_repository_code",
            description=(
                "Search source files in a cloned repository for an exact "
                "case-insensitive text substring."
            ),
            args_schema=SearchCodeInput,
            function=search_code,
        )
    )

    registry.register(
        Tool(
            name="read_repository_file",
            description=(
                "Read a bounded range of lines from an allowed source file "
                "in a cloned repository."
            ),
            args_schema=ReadFileInput,
            function=read_file,
        )
    )

    return registry


tool_registry = build_tool_registry()
