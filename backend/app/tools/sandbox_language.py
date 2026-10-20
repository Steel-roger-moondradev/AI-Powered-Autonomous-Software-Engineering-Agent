
import json
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class ValidationPlan:
    language: str
    strategy: str
    changed_files: list[str]


EXTENSION_LANGUAGES = {
    ".py": "python",
    ".js": "javascript",
    ".mjs": "javascript",
    ".cjs": "javascript",
    ".ts": "typescript",
    ".tsx": "typescript",
    ".java": "java",
}


def _has_npm_test_script(workspace: Path) -> bool:
    package_json = workspace / "package.json"

    if not package_json.is_file() or package_json.is_symlink():
        return False

    try:
        package = json.loads(package_json.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError):
        return False

    scripts = package.get("scripts", {}) if isinstance(package, dict) else {}
    return isinstance(scripts, dict) and isinstance(scripts.get("test"), str)


def detect_validation_plan(
    workspace: Path,
    changed_files: list[str],
) -> ValidationPlan:
    """Choose a supported language and predefined validation strategy."""

    workspace = workspace.resolve(strict=True)

    if not workspace.is_dir():
        raise ValueError("Repository workspace is not a directory.")

    if not changed_files:
        raise ValueError("No changed files were provided for validation.")

    normalized_files = []
    detected_languages = set()

    for filename in changed_files:
        relative = Path(filename)

        if (
            relative.is_absolute()
            or not relative.parts
            or ".." in relative.parts
            or "." in relative.parts
        ):
            raise ValueError("Invalid changed-file path.")

        normalized_files.append(relative.as_posix())

        language = EXTENSION_LANGUAGES.get(relative.suffix.lower())
        if language:
            detected_languages.add(language)

    if len(detected_languages) > 1:
        raise ValueError(
            "This sandbox version validates one language per patch. "
            "The patch contains files from multiple languages."
        )

    if detected_languages:
        language = next(iter(detected_languages))
    elif (workspace / "tsconfig.json").is_file():
        language = "typescript"
    elif (workspace / "pom.xml").is_file():
        language = "java"
    elif any(
        (workspace / marker).is_file()
        for marker in (
            "pyproject.toml",
            "pytest.ini",
            "setup.cfg",
            "requirements.txt",
        )
    ):
        language = "python"
    elif (workspace / "package.json").is_file():
        language = "javascript"
    else:
        raise ValueError(
            "Could not identify a supported language from the patch "
            "or repository manifests."
        )

    if language == "python":
        has_tests = any(
            (workspace / marker).is_file()
            for marker in ("pytest.ini", "tox.ini")
        ) or any(
            (workspace / marker).is_file()
            for marker in ("pyproject.toml", "setup.cfg")
        ) or any(
            Path(filename).name.startswith("test_")
            or Path(filename).name.endswith("_test.py")
            for filename in normalized_files
        )

        strategy = "pytest" if has_tests else "python_syntax"

    elif language == "javascript":
        strategy = (
            "node_tests" if _has_npm_test_script(workspace)
            else "node_syntax"
        )

    elif language == "typescript":
        if _has_npm_test_script(workspace):
            strategy = "node_tests"
        elif (workspace / "tsconfig.json").is_file():
            strategy = "typescript_check"
        else:
            raise ValueError(
                "TypeScript validation requires a tsconfig.json "
                "or a configured npm test script."
            )

    elif language == "java":
        if (workspace / "pom.xml").is_file():
            strategy = "maven_tests"
        elif any(
            (workspace / name).is_file()
            for name in ("build.gradle", "build.gradle.kts")
        ):
            raise ValueError(
                "Gradle projects are not supported by the current "
                "sandbox runner. Maven projects are supported."
            )
        else:
            raise ValueError(
                "Java validation currently requires a Maven pom.xml."
            )

    else:
        raise ValueError("Unsupported language.")

    return ValidationPlan(
        language=language,
        strategy=strategy,
        changed_files=normalized_files,
    )
