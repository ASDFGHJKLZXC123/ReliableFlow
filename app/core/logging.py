import json
import logging
import sys
from datetime import datetime, timezone
from typing import Any

from app.core.request_context import get_request_id


# Field names that must never appear in structured log output.
_REDACTED_FIELDS = frozenset(
    {
        "api_key",
        "authorization",
        "secret",
        "token",
        "payload",
        "request_body",
        "body",
        "password",
    }
)

# Attributes set by logging itself; "message"/"asctime" are also rejected by
# logging when supplied via extra=, so reuse this set to avoid collisions.
_LOGRECORD_ATTRS = frozenset(
    {
        "name",
        "msg",
        "args",
        "levelname",
        "levelno",
        "pathname",
        "filename",
        "module",
        "exc_info",
        "exc_text",
        "stack_info",
        "lineno",
        "funcName",
        "created",
        "msecs",
        "relativeCreated",
        "thread",
        "threadName",
        "processName",
        "process",
        "taskName",
        "message",
        "asctime",
    }
)

# Keys handled explicitly by the formatter, kept out of the extra fields dict.
_HANDLED_ATTRS = _LOGRECORD_ATTRS | {"event", "request_id"}


def _collect_fields(record: logging.LogRecord) -> dict[str, Any]:
    """Return user-supplied extra fields, dropping reserved and unsafe keys."""
    fields: dict[str, Any] = {}
    for key, value in record.__dict__.items():
        if key in _HANDLED_ATTRS or key in _REDACTED_FIELDS:
            continue
        if key.startswith("_"):
            continue
        fields[key] = value
    return fields


class JsonFormatter(logging.Formatter):
    """Render log records as a single line of JSON."""

    def format(self, record: logging.LogRecord) -> str:
        log: dict[str, Any] = {
            "timestamp": datetime.fromtimestamp(record.created, tz=timezone.utc).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }

        event = getattr(record, "event", None)
        if event is not None:
            log["event"] = event

        request_id = getattr(record, "request_id", None) or get_request_id()
        if request_id is not None:
            log["request_id"] = request_id

        fields = _collect_fields(record)
        if fields:
            log["fields"] = fields

        if record.exc_info:
            log["exc_info"] = self.formatException(record.exc_info)

        return json.dumps(log, default=str)


def configure_logging(level: int = logging.INFO) -> None:
    """Configure the root logger to emit JsonFormatter records to stdout."""
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(JsonFormatter())

    root = logging.getLogger()
    root.handlers.clear()
    root.addHandler(handler)
    root.setLevel(level)


def log_event(
    logger: logging.Logger,
    event: str,
    *,
    level: int = logging.INFO,
    **fields: Any,
) -> None:
    """Log an event with structured fields, dropping reserved/unsafe keys."""
    extra: dict[str, Any] = {"event": event}
    for key, value in fields.items():
        if key in _REDACTED_FIELDS or key in _LOGRECORD_ATTRS or key == "event":
            continue
        extra[key] = value
    logger.log(level, event, extra=extra)
