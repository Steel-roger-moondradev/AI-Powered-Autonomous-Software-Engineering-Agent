from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.agents.issue_analyst import analyze_issue


@pytest.mark.asyncio
async def test_analyze_issue_returns_validated_data():
    payload = {
        "summary": "Login fails for valid users",
        "issue_type": "bug",
        "severity": "high",
        "expected_behavior": "User can log in",
        "actual_behavior": "Login returns an error",
        "root_cause_hypotheses": ["Session validation failure"],
        "search_terms": ["login", "session", "authentication"],
        "suspected_files": ["src/auth.py"],
        "investigation_steps": ["Inspect session validation"],
    }

    mock_response = MagicMock()
    mock_response.choices[0].message.content = (
        __import__("json").dumps(payload)
    )

    mock_client = MagicMock()
    mock_client.chat.completions.create = AsyncMock(
        return_value=mock_response
    )

    with (
        patch(
            "app.agents.issue_analyst.get_llm_client",
            return_value=mock_client,
        ),
        patch(
            "app.agents.issue_analyst.get_settings",
            return_value=MagicMock(llm_model="test-model"),
        ),
    ):
        result = await analyze_issue({
            "title": "Login fails",
            "body": "Valid users cannot log in.",
        })

    assert result["issue_type"] == "bug"
    assert result["severity"] == "high"
    assert "login" in result["search_terms"]
    assert result["suspected_files"] == ["src/auth.py"]