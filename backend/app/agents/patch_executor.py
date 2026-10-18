
import subprocess
import tempfile
from pathlib import Path

from app.services.sandbox import (
    ALLOWED_TEST_COMMANDS,
    run_docker_tests,
)


MAX_TEST_TIMEOUT_SECONDS = 300


def _run(
    command: list[str],
    *,
    cwd: Path,
    timeout: int = 30,
    input_text: str | None = None,
) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        command,
        cwd=cwd,
        input=input_text,
        capture_output=True,
        text=True,
        timeout=timeout,
        shell=False,
        check=False,
    )


def execute_patch(
    repo_path: str,
    patch_diff: str,
    test_command: str = "python -m pytest",
    test_timeout: int = 120,
) -> dict:
    """Apply a proposed diff and test it inside the Docker sandbox."""

    repo = Path(repo_path).resolve()

    if not repo.is_dir():
        raise ValueError("Repository path does not exist.")

    if not patch_diff.strip():
        raise ValueError("Patch diff is empty.")

    if (
        not isinstance(test_command, str)
        or test_command not in ALLOWED_TEST_COMMANDS
    ):
        raise ValueError("Test command is not allowed.")

    if (
        isinstance(test_timeout, bool)
        or not isinstance(test_timeout, int)
        or not 1 <= test_timeout <= MAX_TEST_TIMEOUT_SECONDS
    ):
        raise ValueError("Test timeout must be between 1 and 300 seconds.")

    root_result = _run(
        ["git", "rev-parse", "--show-toplevel"],
        cwd=repo,
    )
    if root_result.returncode != 0:
        raise ValueError("The target path is not inside a Git repository.")

    repo = Path(root_result.stdout.strip()).resolve()

    status = _run(["git", "status", "--porcelain"], cwd=repo)
    if status.returncode != 0:
        raise RuntimeError("Could not inspect Git working-tree status.")

    if status.stdout.strip():
        raise ValueError(
            "Repository has uncommitted changes. Commit or stash them "
            "before running isolated patch execution."
        )

    worktree = Path(
        tempfile.mkdtemp(prefix="patchpilot-worktree-")
    ).resolve()
    worktree.rmdir()

    result = {
        "success": False,
        "patch_applied": False,
        "tests_passed": False,
        "test_return_code": None,
        "test_stdout": "",
        "test_stderr": "",
        "error": None,
    }

    try:
        created = _run(
            ["git", "worktree", "add", "--detach", str(worktree), "HEAD"],
            cwd=repo,
            timeout=60,
        )
        if created.returncode != 0:
            raise RuntimeError(
                f"Could not create temporary worktree: {created.stderr}"
            )

        check = _run(
            ["git", "apply", "--check", "--"],
            cwd=worktree,
            input_text=patch_diff,
        )
        if check.returncode != 0:
            raise ValueError(
                f"Patch does not apply cleanly: {check.stderr}"
            )

        applied = _run(
            ["git", "apply", "--"],
            cwd=worktree,
            input_text=patch_diff,
        )
        if applied.returncode != 0:
            raise RuntimeError(
                f"Patch application failed: {applied.stderr}"
            )

        result["patch_applied"] = True

        # Never execute proposed test commands directly on the host.
        tests = run_docker_tests(
            workspace=worktree,
            command=test_command,
            timeout_seconds=test_timeout,
        )

        result["test_return_code"] = tests.exit_code
        result["test_stdout"] = tests.stdout[-12000:]
        result["test_stderr"] = tests.stderr[-12000:]
        result["tests_passed"] = (
            tests.status == "passed"
            and tests.exit_code == 0
            and not tests.timed_out
            and tests.error is None
        )
        result["success"] = result["tests_passed"]

        if tests.error:
            result["error"] = tests.error

    except subprocess.TimeoutExpired as exc:
        result["error"] = (
            f"Operation timed out after {exc.timeout} seconds."
        )
    except (ValueError, RuntimeError) as exc:
        result["error"] = str(exc)
    finally:
        # Remove only the temporary worktree created by this function.
        if worktree.exists():
            _run(
                [
                    "git",
                    "worktree",
                    "remove",
                    "--force",
                    str(worktree),
                ],
                cwd=repo,
                timeout=30,
            )

    return result
