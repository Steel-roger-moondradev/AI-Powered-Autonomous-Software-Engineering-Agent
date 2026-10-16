
import re
import shutil
from pathlib import Path
from urllib.parse import urlparse

from git import Repo
from git.exc import GitCommandError


PROJECT_ROOT = Path(__file__).resolve().parents[3]
WORKSPACE_ROOT = PROJECT_ROOT / "data" / "repositories"

MAX_FILE_BYTES = 512 * 1024
MAX_SEARCH_FILES = 5000
MAX_RESULTS = 100
MAX_READ_LINES = 400
MAX_SEARCH_LINE_LENGTH = 1000

IGNORED_DIRS = {
    ".git",
    ".venv",
    "venv",
    "node_modules",
    "__pycache__",
    "dist",
    "build",
    ".next",
    "coverage",
}

LANGUAGE_EXTENSIONS = {
    ".py": "Python",
    ".js": "JavaScript",
    ".jsx": "JavaScript",
    ".ts": "TypeScript",
    ".tsx": "TypeScript",
    ".go": "Go",
    ".java": "Java",
    ".cpp": "C++",
    ".cc": "C++",
    ".c": "C",
    ".h": "C/C++",
    ".hpp": "C++",
    ".rs": "Rust",
    ".rb": "Ruby",
    ".php": "PHP",
    ".cs": "C#",
    ".sql": "SQL",
    ".html": "HTML",
    ".css": "CSS",
    ".json": "JSON",
    ".yml": "YAML",
    ".yaml": "YAML",
    ".md": "Markdown",
    ".sh": "Shell",
    ".toml": "TOML",
}


def get_repository_path(owner: str, repo: str) -> Path:
    """Create a deterministic local path from validated GitHub names."""
    for value in (owner, repo):
        if not re.fullmatch(r"[A-Za-z0-9_.-]{1,100}", value):
            raise ValueError("Invalid GitHub owner or repository name")
        if value in {".", ".."}:
            raise ValueError("Invalid GitHub owner or repository name")

    WORKSPACE_ROOT.mkdir(parents=True, exist_ok=True)

    path = (WORKSPACE_ROOT / owner / repo).resolve()

    if not path.is_relative_to(WORKSPACE_ROOT.resolve()):
        raise ValueError("Repository path escapes workspace")

    return path


def validate_github_url(url: str) -> tuple[str, str]:
    """Accept only canonical HTTPS GitHub repository URLs."""
    parsed = urlparse(url)

    if parsed.scheme != "https" or parsed.hostname != "github.com":
        raise ValueError("Only HTTPS github.com repository URLs are allowed")

    if parsed.port is not None or parsed.username or parsed.password:
        raise ValueError("Custom ports and URL credentials are not allowed")

    if parsed.query or parsed.fragment:
        raise ValueError("Query strings and fragments are not allowed")

    parts = parsed.path.strip("/").split("/")

    if len(parts) != 2:
        raise ValueError("URL must have the form https://github.com/owner/repo")

    owner, repo = parts
    repo = repo.removesuffix(".git")

    if not repo or repo in {".", ".."}:
        raise ValueError("Invalid repository name")

    # Validate and derive the safe local path.
    get_repository_path(owner, repo)

    return owner, repo


def clone_repository(url: str) -> dict:
    owner, repo_name = validate_github_url(url)
    target = get_repository_path(owner, repo_name)

    if target.exists():
        if (target / ".git").is_dir():
            return {
                "owner": owner,
                "repo": repo_name,
                "path": str(target),
                "already_cloned": True,
            }

        raise ValueError("Target path exists but is not a Git repository")

    target.parent.mkdir(parents=True, exist_ok=True)

    try:
        Repo.clone_from(
            url,
            str(target),
            depth=1,
            multi_options=["--no-tags", "--no-recurse-submodules"],
        )
    except GitCommandError as exc:
        shutil.rmtree(target, ignore_errors=True)
        raise ValueError(
            "Unable to clone repository. Check the URL, network, "
            "repository visibility, and Git installation."
        ) from exc

    return {
        "owner": owner,
        "repo": repo_name,
        "path": str(target),
        "already_cloned": False,
    }


def _get_file_paths(root: Path):
    """Yield eligible files while avoiding generated and binary files."""
    count = 0

    for current, dirs, files in __import__("os").walk(root, followlinks=False):
        current_path = Path(current)

        dirs[:] = [
            name
            for name in dirs
            if name not in IGNORED_DIRS
            and not (current_path / name).is_symlink()
        ]

        for name in files:
            path = current_path / name

            if path.is_symlink() or not path.is_file():
                continue

            if path.suffix.lower() not in LANGUAGE_EXTENSIONS and name not in {
                "Dockerfile",
                "Makefile",
                "Jenkinsfile",
            }:
                continue

            try:
                if path.stat().st_size > MAX_FILE_BYTES:
                    continue
            except OSError:
                continue

            count += 1
            if count > MAX_SEARCH_FILES:
                return

            yield path


def build_file_tree(owner: str, repo: str) -> dict:
    root = get_repository_path(owner, repo)

    if not (root / ".git").is_dir():
        raise FileNotFoundError("Repository has not been cloned")

    files = []
    language_counts = {}
    truncated = False

    for path in _get_file_paths(root):
        if len(files) >= MAX_SEARCH_FILES:
            truncated = True
            break

        relative = path.relative_to(root).as_posix()
        files.append(relative)

        language = LANGUAGE_EXTENSIONS.get(path.suffix.lower())
        if language:
            language_counts[language] = language_counts.get(language, 0) + 1

    return {
        "owner": owner,
        "repo": repo,
        "file_count": len(files),
        "truncated": truncated,
        "languages": dict(
            sorted(language_counts.items(), key=lambda item: item[1], reverse=True)
        ),
        "files": files,
    }


def search_code(
    owner: str,
    repo: str,
    query: str,
    limit: int = 20,
) -> dict:
    if not query or len(query) > 200:
        raise ValueError("Query must contain between 1 and 200 characters")

    if not 1 <= limit <= MAX_RESULTS:
        raise ValueError(f"Limit must be between 1 and {MAX_RESULTS}")

    root = get_repository_path(owner, repo)

    if not (root / ".git").is_dir():
        raise FileNotFoundError("Repository has not been cloned")

    matches = []
    files_scanned = 0
    truncated = False
    query_lower = query.casefold()

    for path in _get_file_paths(root):
        files_scanned += 1

        if files_scanned > MAX_SEARCH_FILES:
            truncated = True
            break

        try:
            with path.open("r", encoding="utf-8") as file:
                for line_number, line in enumerate(file, start=1):
                    if query_lower in line.casefold():
                        matches.append({
                            "file": path.relative_to(root).as_posix(),
                            "line": line_number,
                            "text": line.rstrip("\r\n")[
                                :MAX_SEARCH_LINE_LENGTH
                            ],
                        })

                        if len(matches) >= limit:
                            truncated = True
                            break
        except (UnicodeDecodeError, OSError):
            continue

        if len(matches) >= limit:
            break

    return {
        "query": query,
        "files_scanned": min(files_scanned, MAX_SEARCH_FILES),
        "truncated": truncated,
        "matches": matches,
    }


def read_file(
    owner: str,
    repo: str,
    file_path: str,
    start_line: int = 1,
    end_line: int = 200,
) -> dict:
    if not file_path or len(file_path) > 500:
        raise ValueError("Invalid file path")

    if not 1 <= start_line <= end_line:
        raise ValueError("Invalid line range")

    if end_line - start_line + 1 > MAX_READ_LINES:
        raise ValueError(f"At most {MAX_READ_LINES} lines can be read")

    root = get_repository_path(owner, repo)

    if not (root / ".git").is_dir():
        raise FileNotFoundError("Repository has not been cloned")

    requested = Path(file_path)

    if requested.is_absolute() or ".." in requested.parts:
        raise ValueError("Path traversal is not allowed")

    target = (root / requested).resolve()

    if not target.is_relative_to(root.resolve()):
        raise ValueError("File path escapes repository workspace")

    if target.is_symlink() or not target.is_file():
        raise FileNotFoundError("File not found")

    if target.suffix.lower() not in LANGUAGE_EXTENSIONS and target.name not in {
        "Dockerfile",
        "Makefile",
        "Jenkinsfile",
    }:
        raise ValueError("File type is not supported for source analysis")

    if target.stat().st_size > MAX_FILE_BYTES:
        raise ValueError("File exceeds the maximum readable size")

    try:
        with target.open("r", encoding="utf-8") as file:
            selected_lines = []
            for line_number, line in enumerate(file, start=1):
                if line_number > end_line:
                    break

                if line_number >= start_line:
                    selected_lines.append({
                        "line": line_number,
                        "text": line.rstrip("\r\n"),
                    })
    except UnicodeDecodeError as exc:
        raise ValueError("File is not valid UTF-8 text") from exc

    return {
        "file": target.relative_to(root).as_posix(),
        "start_line": start_line,
        "end_line": end_line,
        "lines": selected_lines,
    }
