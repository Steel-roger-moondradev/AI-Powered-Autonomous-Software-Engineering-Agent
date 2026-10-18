
import json
import logging
import re
from datetime import datetime, timezone
from typing import Any


_SECRET_PATTERNS = [
    re.compile(r"(?i)(api[_-]?key|access[_-]?token|password|secret)(\s*[:=]\s*)([^\s,;]+)"),
    re.compile(r"(?i)\bBearer\s+[A-Za-z0-9._~+/=-]+"),
]


def redact(value: str) -> str:
    """Redact common secret formats before they reach application logs."""
    value = _SECRET_PATTERNS[0].sub(r"\1\2[REDACTED]", value)
    value = _SECRET_PATTERNS[1].sub("Bearer [REDACTED]", value)
    return value[:2000]


def log_event(
    logger: logging.Logger,
    *,
    workflow_id: str,
    node: str,
    status: str,
    duration_ms: float | None = None,
    error_category: str | None = None,
) -> None:
    """Emit a bounded JSON log event with explicit, safe fields."""
    event: dict[str, Any] = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "workflow_id": redact(workflow_id),
        "node": redact(node),
        "status": redact(status),
    }

    if duration_ms is not None:
        event["duration_ms"] = max(0.0, float(duration_ms))

    if error_category:
        event["error_category"] = redact(error_category)

    logger.info(json.dumps(event, separators=(",", ":")))
