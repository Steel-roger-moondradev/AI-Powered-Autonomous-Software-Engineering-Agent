
from pathlib import Path
import re


IGNORED_DIRS = {
    ".git",
    ".venv",
    "node_modules",
    "__pycache__",
    "dist",
    "build",
    ".next",
}

MAX_FILE_BYTES = 200_000
MAX_MATCHES = 50


def _safe_path(root: Path, relative_path: str) -> Path:
    root = root.resolve()
    target = (root / relative_path).resolve()

    if not target.is_relative_to(root):
        raise ValueError("Path escapes the repository root.")

    return target


def list_repository_files(
    repo_path: str,
    max_files: int = 2000,
) -> list[str]:
    root = Path(repo_path).resolve()

    if not root.is_dir():
        raise ValueError("Repository directory does not exist.")

    results = []

    for path in root.rglob("*"):
        if any(part in IGNORED_DIRS for part in path.parts):
            continue

        if path.is_file():
            results.append(path.relative_to(root).as_posix())

            if len(results) >= max_files:
                break

    return sorted(results)


def search_repository(
    repo_path: str,
    terms: list[str],
) -> list[dict]:
    root = Path(repo_path).resolve()
    results = []

    files = list_repository_files(repo_path)

    for relative_path in files:
        path = _safe_path(root, relative_path)

        try:
            if path.stat().st_size > MAX_FILE_BYTES:
                continue

            content = path.read_text(
                encoding="utf-8",
                errors="replace",
            )
        except (OSError, ValueError):
            continue

        for line_number, line in enumerate(
            content.splitlines(), start=1
        ):
            if any(
                term.lower() in line.lower()
                for term in terms
                if term.strip()
            ):
                results.append({
                    "file": relative_path,
                    "line": line_number,
                    "text": line.strip()[:500],
                })

                if len(results) >= MAX_MATCHES:
                    return results

    return results


def read_repository_file(
    repo_path: str,
    relative_path: str,
) -> dict:
    root = Path(repo_path).resolve()
    target = _safe_path(root, relative_path)

    if not target.is_file():
        raise ValueError("File does not exist.")

    if target.stat().st_size > MAX_FILE_BYTES:
        raise ValueError("File exceeds the configured size limit.")

    content = target.read_text(
        encoding="utf-8",
        errors="replace",
    )

    return {
        "file": target.relative_to(root).as_posix(),
        "content": content,
    }
