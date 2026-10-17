
import shutil
import tempfile
from pathlib import Path
from typing import Any

from app.services.sandbox import run_docker_tests
from app.tools.patch_validator import validate_patch


IGNORED_DIRECTORIES = {
    ".git",
    ".venv",
    "venv",
    "node_modules",
    "__pycache__",
    ".pytest_cache",
}


def _ignore_repository_files(
    directory: str,
    names: list[str],
) -> set[str]:
    ignored = {
        name for name in names
        if name in IGNORED_DIRECTORIES or name == ".env"
    }

    return ignored


def _apply_patch_to_workspace(
    workspace: Path,
    proposal: dict[str, Any],
) -> None:
    root = workspace.resolve()

    for change in proposal["changes"]:
        relative_path = Path(change["path"])
        target = (root / relative_path).resolve()

        if not target.is_relative_to(root):
            raise ValueError("Patch path escapes the sandbox workspace.")

        if change["operation"] == "modify":
            if not target.is_file():
                raise ValueError(
                    f"File to modify does not exist: {change['path']}"
                )

            current_content = target.read_text(encoding="utf-8")

            if current_content != change["original_content"]:
                raise ValueError(
                    f"File changed before patch application: {change['path']}"
                )

        elif change["operation"] == "create":
            if target.exists():
                raise ValueError(
                    f"File to create already exists: {change['path']}"
                )

            if not target.parent.is_dir():
                raise ValueError(
                    f"Parent directory does not exist: {change['path']}"
                )

        else:
            raise ValueError(
                f"Unsupported patch operation: {change['operation']}"
            )

        if target.is_symlink():
            raise ValueError("Symlink targets cannot be modified.")

        target.write_text(
            change["updated_content"],
            encoding="utf-8",
        )


def sandbox_tests_node(state: dict) -> dict:
    """Validate and test a patch inside a disposable Docker workspace."""

    if state.get("status") == "failed":
        return {}

    repo_path = state.get("repo_path")
    proposal = state.get("patch_proposal")

    if not repo_path or not proposal:
        return {
            "status": "failed",
            "test_results": {
                "status": "failed",
                "exit_code": None,
                "stdout": "",
                "stderr": "Repository path or patch proposal is missing.",
            },
            "errors": ["Sandbox requires a repository and patch proposal."],
        }

    try:
        repo = Path(repo_path).resolve(strict=True)

        if not repo.is_dir():
            raise ValueError("Repository path is not a directory.")

        # Revalidate against the original repository to detect stale patches.
        validated_proposal = validate_patch(
            repo_path=str(repo),
            proposal=proposal,
        )

        with tempfile.TemporaryDirectory(
            prefix="patchpilot-sandbox-"
        ) as temporary_directory:
            workspace = Path(temporary_directory) / "workspace"

            shutil.copytree(
                repo,
                workspace,
                ignore=_ignore_repository_files,
                symlinks=True,
            )

            _apply_patch_to_workspace(
                workspace,
                validated_proposal,
            )

            result = run_docker_tests(
                workspace=workspace,
                command="python -m pytest",
                timeout_seconds=60,
            )

            test_results = {
                "status": result.status,
                "exit_code": result.exit_code,
                "stdout": result.stdout,
                "stderr": result.stderr,
                "timed_out": result.timed_out,
            }

            if result.status == "passed":
                return {
                    "test_results": test_results,
                    "status": "tests_passed",
                    "errors": [],
                }

            return {
                "test_results": test_results,
                "status": "tests_failed",
                "errors": [
                    "Sandbox tests did not pass. "
                    "Review the test output before attempting repair."
                ],
            }

    except Exception as exc:
        return {
            "status": "failed",
            "test_results": {
                "status": "failed",
                "exit_code": None,
                "stdout": "",
                "stderr": (
                    f"Sandbox execution error: {type(exc).__name__}"
                ),
            },
            "errors": [
                f"Sandbox execution failed: {type(exc).__name__}"
            ],
        }
