
import json
from dataclasses import dataclass
from typing import Any, Callable

from pydantic import BaseModel, ValidationError


@dataclass
class Tool:
    name: str
    description: str
    args_schema: type[BaseModel]
    function: Callable[..., Any]

    def definition(self) -> dict[str, Any]:
        """Return a function definition suitable for an LLM tool-calling API."""
        return {
            "type": "function",
            "function": {
                "name": self.name,
                "description": self.description,
                "parameters": self.args_schema.model_json_schema(),
            },
        }


class ToolRegistry:
    def __init__(self) -> None:
        self._tools: dict[str, Tool] = {}

    def register(self, tool: Tool) -> None:
        if tool.name in self._tools:
            raise ValueError(f"Tool already registered: {tool.name}")
        self._tools[tool.name] = tool

    def definitions(self) -> list[dict[str, Any]]:
        return [tool.definition() for tool in self._tools.values()]

    def execute(self, name: str, arguments: str | dict[str, Any]) -> dict[str, Any]:
        """Validate arguments, run an allowlisted tool, and return JSON-safe output."""
        tool = self._tools.get(name)
        if tool is None:
            return {"ok": False, "error": f"Unknown tool: {name}"}

        try:
            if isinstance(arguments, str):
                arguments = json.loads(arguments)

            if not isinstance(arguments, dict):
                return {
                    "ok": False,
                    "error": "Tool arguments must be a JSON object",
                }

            validated = tool.args_schema.model_validate(arguments)
            result = tool.function(**validated.model_dump())

            # Ensure the result can be safely passed back to an LLM.
            json.dumps(result)

            return {"ok": True, "tool": name, "result": result}

        except (ValidationError, json.JSONDecodeError, TypeError, ValueError) as exc:
            return {"ok": False, "tool": name, "error": str(exc)}
        except Exception:
            # Avoid leaking internal paths, tokens, or stack traces to the model.
            return {
                "ok": False,
                "tool": name,
                "error": "Tool execution failed unexpectedly",
            }
