
import pytest
from git import Repo

import app.services.repository as repository


@pytest.fixture
def sample_repo(tmp_path, monkeypatch):
    workspace = tmp_path / "repositories"
    monkeypatch.setattr(repository, "WORKSPACE_ROOT", workspace)

    root = workspace / "example" / "demo"
    root.mkdir(parents=True)

    (root / ".git").mkdir()
    (root / "main.py").write_text(
        "def login(email):\n"
        "    if not email:\n"
        "        raise ValueError('email required')\n",
        encoding="utf-8",
    )
    (root / "README.md").write_text(
        "# Demo\n",
        encoding="utf-8",
    )

    Repo.init(root)

    return root


def test_validate_github_url():
    assert repository.validate_github_url(
        "https://github.com/psf/requests"
    ) == ("psf", "requests")


@pytest.mark.parametrize(
    "url",
    [
        "http://github.com/psf/requests",
        "https://example.com/psf/requests",
        "https://github.com/psf",
        "https://github.com/../requests",
    ],
)
def test_reject_invalid_repository_urls(url):
    with pytest.raises(ValueError):
        repository.validate_github_url(url)


def test_file_tree(sample_repo):
    result = repository.build_file_tree("example", "demo")

    assert "main.py" in result["files"]
    assert "Python" in result["languages"]


def test_search_code(sample_repo):
    result = repository.search_code(
        "example",
        "demo",
        "ValueError",
    )

    assert len(result["matches"]) == 1
    assert result["matches"][0]["file"] == "main.py"
    assert result["matches"][0]["line"] == 3


def test_read_file_with_line_numbers(sample_repo):
    result = repository.read_file(
        "example",
        "demo",
        "main.py",
        1,
        2,
    )

    assert len(result["lines"]) == 2
    assert result["lines"][0]["line"] == 1
    assert "def login" in result["lines"][0]["text"]


def test_reject_path_traversal(sample_repo):
    with pytest.raises(ValueError):
        repository.read_file(
            "example",
            "demo",
            "../outside.py",
        )


def test_reject_excessive_line_range(sample_repo):
    with pytest.raises(ValueError):
        repository.read_file(
            "example",
            "demo",
            "main.py",
            1,
            500,
        )
