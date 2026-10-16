
from pathlib import Path

import pytest

from app.tools.patch_validator import validate_patch
from app.tools.diff_generator import generate_unified_diff


def make_proposal(path, original, updated):
    return {
        "summary": "Fix the issue",
        "changes": [{
            "path": path,
            "operation": "modify",
            "rationale": "Correct the behavior",
            "original_content": original,
            "updated_content": updated,
        }],
        "assumptions": [],
        "risks": [],
        "tests_to_run": ["pytest"],
    }


def test_valid_patch_passes(tmp_path: Path):
    file = tmp_path / "app.py"
    file.write_text("x = 1\n", encoding="utf-8")

    proposal = make_proposal(
        "app.py",
        "x = 1\n",
        "x = 2\n",
    )

    result = validate_patch(str(tmp_path), proposal)

    assert result["validation_status"] == "passed"


def test_stale_original_is_rejected(tmp_path: Path):
    (tmp_path / "app.py").write_text(
        "x = 2\n",
        encoding="utf-8",
    )

    proposal = make_proposal(
        "app.py",
        "x = 1\n",
        "x = 3\n",
    )

    with pytest.raises(ValueError, match="Stale original"):
        validate_patch(str(tmp_path), proposal)


def test_path_traversal_is_rejected(tmp_path: Path):
    proposal = make_proposal(
        "../outside.py",
        "x = 1\n",
        "x = 2\n",
    )

    with pytest.raises(ValueError):
        validate_patch(str(tmp_path), proposal)


def test_diff_contains_changed_content():
    proposal = make_proposal(
        "app.py",
        "x = 1\n",
        "x = 2\n",
    )

    diff = generate_unified_diff(proposal)

    assert "--- a/app.py" in diff
    assert "+++ b/app.py" in diff
    assert "-x = 1" in diff
    assert "+x = 2" in diff


def test_new_file_creation(tmp_path: Path):
    proposal = {
        "summary": "Add a new module",
        "changes": [{
            "path": "new_module.py",
            "operation": "create",
            "rationale": "Required module",
            "original_content": None,
            "updated_content": "VALUE = 1\n",
        }],
        "assumptions": [],
        "risks": [],
        "tests_to_run": [],
    }

    result = validate_patch(str(tmp_path), proposal)

    assert result["validation_status"] == "passed"
    assert not (tmp_path / "new_module.py").exists()
