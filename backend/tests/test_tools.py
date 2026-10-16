
import pytest

from app.tools.registry import Tool, ToolRegistry
from app.tools.repository_tools import (
    SearchCodeInput,
    build_tool_registry,
)


def test_registry_exposes_four_tools():
    registry = build_tool_registry()
    definitions = registry.definitions()

    names = {item["function"]["name"] for item in definitions}

    assert names == {
        "clone_repository",
        "get_repository_tree",
        "search_repository_code",
        "read_repository_file",
    }


def test_search_tool_validates_arguments():
    schema = SearchCodeInput(
        owner="psf",
        repo="requests",
        query="Session",
        limit=10,
    )

    assert schema.query == "Session"
    assert schema.limit == 10


def test_search_tool_rejects_invalid_limit():
    with pytest.raises(ValueError):
        SearchCodeInput(
            owner="psf",
            repo="requests",
            query="Session",
            limit=500,
        )


def test_unknown_tool_is_rejected():
    registry = ToolRegistry()

    result = registry.execute("run_arbitrary_code", {})

    assert result["ok"] is False
    assert "Unknown tool" in result["error"]


def test_invalid_json_is_rejected():
    registry = build_tool_registry()

    result = registry.execute(
        "search_repository_code",
        '{"owner": "psf", "repo": ',
    )

    assert result["ok"] is False


def test_tool_arguments_are_validated_before_execution():
    registry = build_tool_registry()

    result = registry.execute(
        "search_repository_code",
        {
            "owner": "psf",
            "repo": "requests",
            "query": "Session",
            "limit": 500,
        },
    )

    assert result["ok"] is False
    assert "error" in result
