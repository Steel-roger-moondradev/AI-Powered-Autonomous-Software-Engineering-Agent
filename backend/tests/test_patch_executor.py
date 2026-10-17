
import subprocess
import sys

from pathlib import Path

import pytest

from app.agents.patch_executor import execute_patch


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


def test_empty_patch_is_rejected(git_repo: Path) -> None:
    with pytest.raises(ValueError, match="empty"):
        execute_patch(
            str(git_repo),
            "",
            [sys.executable, "-c", "print('ok')"],
        )


def test_invalid_repository_is_rejected(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="does not exist"):
        execute_patch(
            str(tmp_path / "missing"),
            "some diff",
            [sys.executable, "-c", "print('ok')"],
        )


def test_valid_patch_runs_tests_and_preserves_original(
    git_repo: Path,
) -> None:
    patch = (
        "diff --git a/hello.py b/hello.py\n"
        "--- a/hello.py\n"
        "+++ b/hello.py\n"
        "@@ -1,2 +1,2 @@\n"
        " def greet():\n"
        "-    return 'hello'\n"
        "+    return 'hello world'\n"
    )

    result = execute_patch(
        str(git_repo),
        patch,
        [
            sys.executable,
            "-c",
            "from pathlib import Path; "
            "assert 'hello world' in Path('hello.py').read_text()",
        ],
    )

    assert result["patch_applied"] is True
    assert result["tests_passed"] is True
    assert result["success"] is True

    # The original repository must not be modified.
    assert (git_repo / "hello.py").read_text(
        encoding="utf-8"
    ) == "def greet():\n    return 'hello'\n"


def test_failing_tests_return_failure(git_repo: Path) -> None:
    patch = (
        "diff --git a/hello.py b/hello.py\n"
        "--- a/hello.py\n"
        "+++ b/hello.py\n"
        "@@ -1,2 +1,2 @@\n"
        " def greet():\n"
        "-    return 'hello'\n"
        "+    return 'hello world'\n"
    )

    result = execute_patch(
        str(git_repo),
        patch,
        [sys.executable, "-c", "raise SystemExit(1)"],
    )

    assert result["patch_applied"] is True
    assert result["tests_passed"] is False
    assert result["success"] is False
