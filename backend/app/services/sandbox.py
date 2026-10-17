import subprocess
import time
from pathlib import Path
from pathlib import Path
import tempfile
from typing import Protocol
from dataclasses import dataclass

MAX_OUTPUT_CHARS = 20_000

ALLOWED_TEST_COMMANDS = {
    "python -m pytest -q",
    "python -m pytest",
}


def truncate_output(value: str) -> str:
    if len(value) <= MAX_OUTPUT_CHARS:
        return value
    return value[:MAX_OUTPUT_CHARS] + "\n[output truncated]"




@dataclass
class SandboxResult:
    status: str
    exit_code: int | None
    stdout: str
    stderr: str
    duration_ms: int
    timed_out: bool = False
    test_summary: str | None = None
    error: str | None = None


class SandboxRunner(Protocol):
    def run_tests(
        self,
        workspace: Path,
        command: str,
        timeout_seconds: int = 60,
    ) -> SandboxResult:
        ...
with tempfile.TemporaryDirectory(prefix="patchpilot-") as tmp:
    workspace = Path(tmp) / "repo"
