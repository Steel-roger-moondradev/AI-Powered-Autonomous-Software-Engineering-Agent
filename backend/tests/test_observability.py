import json
import logging

from app.observability.logging import log_event, redact


def test_redact_api_key_and_bearer_token():
    value = "api_key=abc123 Authorization: Bearer abc.def.ghi"
    result = redact(value)

    assert "abc123" not in result
    assert "abc.def.ghi" not in result
    assert "[REDACTED]" in result


def test_log_event_emits_structured_json(caplog):
    logger = logging.getLogger("patchpilot.test")

    with caplog.at_level(logging.INFO, logger="patchpilot.test"):
        log_event(
            logger,
            workflow_id="workflow-123",
            node="patch_generator",
            status="failed",
            duration_ms=120.5,
            error_category="llm_error",
        )

    event = json.loads(caplog.records[-1].message)

    assert event["workflow_id"] == "workflow-123"
    assert event["node"] == "patch_generator"
    assert event["status"] == "failed"
    assert event["duration_ms"] == 120.5
    assert event["error_category"] == "llm_error"
    assert "timestamp" in event


def test_log_event_does_not_include_unprovided_fields(caplog):
    logger = logging.getLogger("patchpilot.test")

    with caplog.at_level(logging.INFO, logger="patchpilot.test"):
        log_event(
            logger,
            workflow_id="workflow-456",
            node="sandbox",
            status="success",
        )

    event = json.loads(caplog.records[-1].message)

    assert "duration_ms" not in event
    assert "error_category" not in event