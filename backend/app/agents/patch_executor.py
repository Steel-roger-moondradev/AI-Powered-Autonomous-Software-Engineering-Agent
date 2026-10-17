
import subprocess
import tempfile
from pathlib import Path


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
    test_command: list[str],
    test_timeout: int = 120,
) -> dict:
    """Apply a proposed diff and test it in a disposable Git worktree."""

    repo = Path(repo_path).resolve()

    if not repo.is_dir():
        raise ValueError("Repository path does not exist.")

    if not patch_diff.strip():
        raise ValueError("Patch diff is empty.")

    if not test_command or not all(
        isinstance(arg, str) and arg for arg in test_command
    ):
        raise ValueError("A trusted test command is required.")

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

    # git worktree add expects the destination not to exist.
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

        tests = _run(
            test_command,
            cwd=worktree,
            timeout=test_timeout,
        )
        result["test_return_code"] = tests.returncode
        result["test_stdout"] = tests.stdout[-12000:]
        result["test_stderr"] = tests.stderr[-12000:]
        result["tests_passed"] = tests.returncode == 0
        result["success"] = result["tests_passed"]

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
