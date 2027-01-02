"""
Unit tests for structured logging, request tracking, and CORS headers.
"""

import json
import logging
from fastapi.testclient import TestClient

from app.logging_config import JsonLogFormatter, configure_logging, log_event
from app.main import app


def test_configure_logging_no_duplicate_handlers():
    """Calling configure_logging repeatedly must not add duplicate handlers."""
    from app.config import is_development

    logger = configure_logging()
    initial_count = len(logger.handlers)
    configure_logging()
    configure_logging()
    assert len(logger.handlers) == initial_count
    assert logger.level == logging.INFO
    assert logger.propagate is is_development()


def test_json_log_formatter_emits_safe_fields():
    """JsonLogFormatter outputs valid single-line JSON with safe structured fields."""
    formatter = JsonLogFormatter()
    record = logging.LogRecord(
        name="wintersafe",
        level=logging.INFO,
        pathname=__file__,
        lineno=1,
        msg="GET /api/v1/health -> 200",
        args=(),
        exc_info=None,
    )
    record.event = "request_completed"
    record.request_id = "abc123"
    record.method = "GET"
    record.path = "/api/v1/health"
    record.status_code = 200
    record.duration_ms = 1.5

    payload = json.loads(formatter.format(record))
    assert payload["level"] == "INFO"
    assert payload["service"] == "wintersafe-ai"
    assert payload["event"] == "request_completed"
    assert payload["request_id"] == "abc123"
    assert payload["status_code"] == 200
    assert payload["duration_ms"] == 1.5
    assert "timestamp" in payload


def test_health_returns_request_id_header():
    """Every response includes an X-Request-ID header."""
    client = TestClient(app)
    resp = client.get("/api/v1/health")
    assert resp.status_code == 200
    assert "x-request-id" in resp.headers
    assert len(resp.headers["x-request-id"]) > 0


def test_request_id_propagates_from_client():
    """Client-supplied X-Request-ID header is echoed back."""
    client = TestClient(app)
    resp = client.get("/api/v1/health", headers={"X-Request-ID": "trace-001"})
    assert resp.status_code == 200
    assert resp.headers["x-request-id"] == "trace-001"


def test_cors_preflight_allows_post():
    """CORS preflight OPTIONS request succeeds for assistant POST."""
    client = TestClient(app)
    resp = client.options(
        "/api/v1/assistant",
        headers={
            "Origin": "http://localhost:5173",
            "Access-Control-Request-Method": "POST",
        },
    )
    assert resp.status_code in (200, 204)
    assert "access-control-allow-origin" in resp.headers


def test_log_event_ignores_unknown_extra_fields(caplog):
    """log_event emits structured logs without leaking arbitrary secret keys."""
    logger = configure_logging()
    with caplog.at_level(logging.INFO, logger=logger.name):
        log_event(
            "test_event",
            message="safe message",
            request_id="req-42",
            gemini_api_key="SHOULD_NOT_APPEAR",
        )
    assert any(r.getMessage() == "safe message" for r in caplog.records)
    for record in caplog.records:
        assert not hasattr(record, "gemini_api_key")
