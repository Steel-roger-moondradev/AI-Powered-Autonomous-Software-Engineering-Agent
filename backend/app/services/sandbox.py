
import subprocess
import time
from pathlib import Path
from dataclasses import dataclass
from typing import Protocol


MAX_OUTPUT_CHARS = 20_000
MAX_SANDBOX_TIMEOUT_SECONDS = 300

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


def run_docker_tests(
    workspace: Path,
    command: str = "python -m pytest",
    timeout_seconds: int = 60,
) -> SandboxResult:
    """Run an allowlisted test command inside an isolated Docker container."""

    
    if (
        isinstance(timeout_seconds, bool)
        or not isinstance(timeout_seconds, int)
        or not 1 <= timeout_seconds <= MAX_SANDBOX_TIMEOUT_SECONDS
    ):
        return SandboxResult(
            status="rejected",
            exit_code=None,
            stdout="",
            stderr="Timeout must be between 1 and 300 seconds.",
            duration_ms=0,
            error="invalid_timeout",
        )


    if command not in ALLOWED_TEST_COMMANDS:
        return SandboxResult(
            status="rejected",
            exit_code=None,
            stdout="",
            stderr="Test command is not allowed.",
            duration_ms=0,
            error="disallowed_test_command",
        )

    workspace = Path(workspace).resolve()

    if not workspace.is_dir():
        return SandboxResult(
            status="failed",
            exit_code=None,
            stdout="",
            stderr="Workspace directory does not exist.",
            duration_ms=0,
            error="workspace_not_found",
        )

    docker_command = [
        "docker",
        "run",
        "--rm",
        "--network", "none",
        "--memory", "512m",
        "--cpus", "1",
        "--pids-limit", "128",
        "--read-only",
        "--tmpfs", "/tmp:rw,noexec,nosuid,size=64m",
        "--mount",
        f"type=bind,source={workspace},target=/workspace,readonly",
        "--workdir", "/workspace",
        "patchpilot-sandbox:day9",
        "sh", "-lc", command,
    ]

    started = time.monotonic()

    try:
        result = subprocess.run(
            docker_command,
            capture_output=True,
            text=True,
            timeout=timeout_seconds,
            check=False,
        )

        duration_ms = int((time.monotonic() - started) * 1000)

        stdout = truncate_output(result.stdout or "")
        stderr = truncate_output(result.stderr or "")

        return SandboxResult(
            status="passed" if result.returncode == 0 else "failed",
            exit_code=result.returncode,
            stdout=stdout,
            stderr=stderr,
            duration_ms=duration_ms,
            test_summary=(
                "Tests passed"
                if result.returncode == 0
                else "Tests failed"
            ),
        )

    except subprocess.TimeoutExpired as exc:
        duration_ms = int((time.monotonic() - started) * 1000)

        stdout = exc.stdout or ""
        stderr = exc.stderr or ""

        if isinstance(stdout, bytes):
            stdout = stdout.decode("utf-8", errors="replace")
        if isinstance(stderr, bytes):
            stderr = stderr.decode("utf-8", errors="replace")

        return SandboxResult(
            status="timeout",
            exit_code=None,
            stdout=truncate_output(stdout),
            stderr=truncate_output(stderr),
            duration_ms=duration_ms,
            timed_out=True,
            test_summary="Test execution timed out",
            error="timeout",
        )

    except OSError as exc:
        duration_ms = int((time.monotonic() - started) * 1000)

        return SandboxResult(
            status="failed",
            exit_code=None,
            stdout="",
            stderr=f"Docker execution failed: {type(exc).__name__}",
            duration_ms=duration_ms,
            test_summary="Docker execution failed",
            error="docker_execution_error",
        )
