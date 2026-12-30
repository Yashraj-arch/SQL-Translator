"""Structured security event logger and bounded in-memory audit buffer."""

from collections import deque
from datetime import datetime, timezone
import json
import logging
from threading import Lock
from typing import Any

security_logger = logging.getLogger("sqltranslator.security")
if not security_logger.handlers:
    handler = logging.StreamHandler()
    handler.setFormatter(logging.Formatter("%(message)s"))
    security_logger.addHandler(handler)
security_logger.setLevel(logging.INFO)

_EVENT_LOCK = Lock()
_RECENT_EVENTS: deque[dict[str, Any]] = deque(maxlen=200)


def log_security_event(
    event_type: str,
    client_ip: str = "unknown",
    path: str = "",
    detail: str = "",
    severity: str = "WARNING",
) -> None:
    """Record a security event without ever including raw secrets or credentials."""
    entry = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "event_type": event_type,
        "severity": severity,
        "client_ip": client_ip,
        "path": path,
        "detail": detail[:300],
    }
    with _EVENT_LOCK:
        _RECENT_EVENTS.appendleft(entry)
    security_logger.warning(json.dumps(entry))


def get_recent_security_events(limit: int = 50) -> list[dict[str, Any]]:
    """Return the most recent recorded security events (bounded)."""
    capped = max(1, min(limit, 200))
    with _EVENT_LOCK:
        return list(_RECENT_EVENTS)[:capped]


def clear_security_events() -> None:
    """Clear in-memory security event buffer (for isolated unit tests)."""
    with _EVENT_LOCK:
        _RECENT_EVENTS.clear()
