from pathlib import Path

import pytest

from app.services.sandbox import (
    SandboxResult,
    truncate_output,
)


def test_truncate_output():
    output = "x" * 25_000

    result = truncate_output(output)

    assert len(result) < len(output)
    assert result.endswith("[output truncated]")


def test_success_result():
    result = SandboxResult(
        status="passed",
        exit_code=0,
        stdout="2 passed",
        stderr="",
        duration_ms=120,
        timed_out=False,
        test_summary="2 tests passed",
    )

    assert result.status == "passed"
    assert result.exit_code == 0


def test_failed_result():
    result = SandboxResult(
        status="failed",
        exit_code=1,
        stdout="",
        stderr="AssertionError",
        duration_ms=100,
        timed_out=False,
        test_summary="Tests failed",
    )

    assert result.status == "failed"
    assert result.exit_code != 0