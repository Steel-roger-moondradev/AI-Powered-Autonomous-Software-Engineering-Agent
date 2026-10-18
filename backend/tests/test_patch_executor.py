
import subprocess
from pathlib import Path

import pytest

from app.agents import patch_executor
from app.agents.patch_executor import execute_patch
from app.services.sandbox import SandboxResult


@pytest.fixture
def git_repo(tmp_path: Path) -> Path:
    repo = tmp_path / "sample-repo"
    repo.mkdir()

    def git(*args: str) -> None:
        subprocess.run(
            ["git", *args],
            cwd=repo,
            check=True,
            capture_output=True,
            text=True,
        )

    git("init")
    git("config", "user.email", "patchpilot-test@example.com")
    git("config", "user.name", "PatchPilot Test")

    (repo / "hello.py").write_text(
        "def greet():\n    return 'hello'\n",
        encoding="utf-8",
    )

    git("add", "hello.py")
    git("commit", "-m", "initial commit")

    return repo


PATCH = (
    "diff --git a/hello.py b/hello.py\n"
    "--- a/hello.py\n"
    "+++ b/hello.py\n"
    "@@ -1,2 +1,2 @@\n"
    " def greet():\n"
    "-    return 'hello'\n"
    "+    return 'hello world'\n"
)


def test_empty_patch_is_rejected(git_repo: Path) -> None:
    with pytest.raises(ValueError, match="empty"):
        execute_patch(
            str(git_repo),
            "",
            "python -m pytest",
        )


def test_invalid_repository_is_rejected(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="does not exist"):
        execute_patch(
            str(tmp_path / "missing"),
            "some diff",
            "python -m pytest",
        )


def test_valid_patch_runs_tests_and_preserves_original(
    git_repo: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def fake_sandbox(
        *,
        workspace: Path,
        command: str,
        timeout_seconds: int,
    ) -> SandboxResult:
        assert command == "python -m pytest"
        assert timeout_seconds == 120
        assert "hello world" in (
            workspace / "hello.py"
        ).read_text(encoding="utf-8")

        return SandboxResult(
            status="passed",
            exit_code=0,
            stdout="Tests passed",
            stderr="",
            duration_ms=10,
        )

    monkeypatch.setattr(
        patch_executor,
        "run_docker_tests",
        fake_sandbox,
    )

    result = execute_patch(
        str(git_repo),
        PATCH,
        "python -m pytest",
    )

    assert result["patch_applied"] is True
    assert result["tests_passed"] is True
    assert result["success"] is True
    assert result["test_return_code"] == 0

    # The original repository must remain unchanged.
    assert (git_repo / "hello.py").read_text(
        encoding="utf-8"
    ) == "def greet():\n    return 'hello'\n"


def test_failing_tests_return_failure(
    git_repo: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def fake_sandbox(
        *,
        workspace: Path,
        command: str,
        timeout_seconds: int,
    ) -> SandboxResult:
        return SandboxResult(
            status="failed",
            exit_code=1,
            stdout="",
            stderr="Tests failed",
            duration_ms=10,
        )

    monkeypatch.setattr(
        patch_executor,
        "run_docker_tests",
        fake_sandbox,
    )

    result = execute_patch(
        str(git_repo),
        PATCH,
        "python -m pytest",
    )

    assert result["patch_applied"] is True
    assert result["tests_passed"] is False
    assert result["success"] is False
    assert result["test_return_code"] == 1


@pytest.mark.parametrize(
    "command",
    [
        "python -c print('unsafe')",
        "python -m pytest; whoami",
        "",
    ],
)
def test_untrusted_test_commands_are_rejected(
    git_repo: Path,
    command: str,
) -> None:
    with pytest.raises(ValueError, match="not allowed"):
        execute_patch(
            str(git_repo),
            "some diff",
            command,
        )


@pytest.mark.parametrize(
    "timeout",
    [0, -1, 301, True, 1.5],
)
def test_invalid_test_timeouts_are_rejected(
    git_repo: Path,
    timeout: int | float,
) -> None:
    with pytest.raises(ValueError, match="timeout"):
        execute_patch(
            str(git_repo),
            "some diff",
            "python -m pytest",
            test_timeout=timeout,
        )
