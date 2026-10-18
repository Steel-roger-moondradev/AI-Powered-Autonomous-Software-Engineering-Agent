
from pathlib import Path

from app.agents.patch_models import PatchProposal


MAX_PATCH_BYTES = 500_000
PROTECTED_NAMES = {".env", ".venv", "venv", "node_modules"}


def validate_patch(
    repo_path: str,
    proposal: dict,
) -> dict:
    root = Path(repo_path).resolve(strict=True)

    if not root.is_dir():
        raise ValueError("Repository root is not a directory.")

    patch = PatchProposal.model_validate(proposal)
    seen_paths: set[str] = set()
    total_bytes = 0
    validated_changes = []

    for change in patch.changes:
        relative = Path(change.path)

        if relative.is_absolute():
            raise ValueError("Absolute file paths are not allowed.")

        if ".." in relative.parts:
            raise ValueError("Path traversal is not allowed.")

        if "\\" in change.path:
            raise ValueError("Use normalized POSIX-style paths.")

        
        # Normalize paths for case-insensitive security checks.
        normalized_path = change.path.casefold()
        normalized_parts = {part.casefold() for part in relative.parts}

        # Reject duplicate paths, including case variations such as app.py / APP.PY.
        if normalized_path in seen_paths:
            raise ValueError("Duplicate file changes are not allowed.")

        seen_paths.add(normalized_path)

        # Prevent modifications to Git metadata.
        if ".git" in normalized_parts:
            raise ValueError("Git metadata cannot be modified.")

        # Protect sensitive files and dependency/environment directories.
        protected_names = {".env", ".venv", "venv", "node_modules"}

        if normalized_parts & PROTECTED_NAMES:
            raise ValueError("Protected paths cannot be modified.")


        target = (root / relative).resolve(strict=False)

        if not target.is_relative_to(root):
            raise ValueError("Path escapes the repository root.")

        # Reject symlinks in existing path components.
        current = root
        for part in relative.parts:
            current = current / part
            if current.is_symlink():
                raise ValueError("Symlink paths are not permitted.")

        exists = target.exists()

        if change.operation == "modify":
            if not exists or not target.is_file():
                raise ValueError(
                    f"Modified file does not exist: {change.path}"
                )

            if change.original_content is None:
                raise ValueError(
                    "Modified files require original_content."
                )

            actual = target.read_text(encoding="utf-8")

            if actual != change.original_content:
                raise ValueError(
                    f"Stale original content: {change.path}"
                )

        elif change.operation == "create":
            if exists:
                raise ValueError(
                    f"New file already exists: {change.path}"
                )

            if change.original_content is not None:
                raise ValueError(
                    "Created files must have null original_content."
                )

            # Require the parent directory to exist.
            if not target.parent.is_dir():
                raise ValueError(
                    f"Parent directory does not exist: {change.path}"
                )

        if "\x00" in change.updated_content:
            raise ValueError("Binary content is not permitted.")

        total_bytes += len(change.updated_content.encode("utf-8"))

        if total_bytes > MAX_PATCH_BYTES:
            raise ValueError("Proposed patch exceeds the size limit.")

        validated_changes.append(change.model_dump())

    return {
        "summary": patch.summary,
        "changes": validated_changes,
        "assumptions": patch.assumptions,
        "risks": patch.risks,
        "tests_to_run": patch.tests_to_run,
        "validation_status": "passed",
    }
