from pathlib import Path

import pytest

from app.tools.repository_explorer import (
    list_repository_files,
    search_repository,
    read_repository_file,
)


def test_list_repository_files(tmp_path: Path):
    (tmp_path / "main.py").write_text(
        "def main(): pass",
        encoding="utf-8",
    )

    files = list_repository_files(str(tmp_path))

    assert "main.py" in files


def test_search_repository(tmp_path: Path):
    (tmp_path / "auth.py").write_text(
        "def login():\n    return authenticate()\n",
        encoding="utf-8",
    )

    results = search_repository(
        str(tmp_path),
        ["authenticate"],
    )

    assert len(results) == 1
    assert results[0]["file"] == "auth.py"
    assert results[0]["line"] == 2


def test_read_repository_file(tmp_path: Path):
    (tmp_path / "app.py").write_text(
        "print('hello')",
        encoding="utf-8",
    )

    result = read_repository_file(str(tmp_path), "app.py")

    assert result["content"] == "print('hello')"


def test_reject_path_traversal(tmp_path: Path):
    with pytest.raises(ValueError):
        read_repository_file(str(tmp_path), "../outside.txt")