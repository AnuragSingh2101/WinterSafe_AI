"""
Structured JSON logging configuration for WinterSafe AI.

Uses Python's standard logging library only (zero extra dependencies).
Outputs single-line JSON logs to stdout in production so AWS Lambda /
CloudWatch Logs (and Docker logs locally) can parse them cleanly.
"""

import json
import logging
import os
import sys
from datetime import datetime, timezone
from typing import Any

from .config import is_development

SERVICE_NAME = "wintersafe-ai"
LOGGER_NAME = "wintersafe"

_SAFE_EXTRA_FIELDS = (
    "event",
    "request_id",
    "method",
    "path",
    "status_code",
    "duration_ms",
    "provider",
    "error_code",
    "error_category",
)


class JsonLogFormatter(logging.Formatter):
    """Format log records as single-line JSON with safe structured fields."""

    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, Any] = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "level": record.levelname,
            "service": SERVICE_NAME,
            "environment": os.getenv("ENVIRONMENT", "development"),
            "logger": record.name,
            "message": record.getMessage(),
        }
        for field in _SAFE_EXTRA_FIELDS:
            value = getattr(record, field, None)
            if value is not None:
                payload[field] = value
        return json.dumps(payload, default=str)


def configure_logging() -> logging.Logger:
    """Configure the shared application logger idempotently.

    Prevents duplicate handlers during Lambda warm invocations or repeated imports.
    """
    logger = logging.getLogger(LOGGER_NAME)
    logger.setLevel(logging.INFO)
    logger.propagate = is_development()

    if not logger.handlers:
        handler = logging.StreamHandler(sys.stdout)
        handler.setLevel(logging.INFO)
        if is_development():
            handler.setFormatter(
                logging.Formatter(
                    "%(asctime)s | %(levelname)s | %(name)s | %(message)s",
                    datefmt="%Y-%m-%dT%H:%M:%S%z",
                )
            )
        else:
            handler.setFormatter(JsonLogFormatter())
        logger.addHandler(handler)

    return logger


def get_logger() -> logging.Logger:
    """Return the configured WinterSafe application logger."""
    return configure_logging()


def log_event(event: str, level: int = logging.INFO, message: str = "", **fields: Any) -> None:
    """Emit a structured log event with explicit safe fields."""
    logger = get_logger()
    extra = {k: v for k, v in fields.items() if k in _SAFE_EXTRA_FIELDS}
    extra["event"] = event
    logger.log(level, message or event, extra=extra)
