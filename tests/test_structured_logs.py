"""Tests for JSON-lines structured logging."""

from __future__ import annotations

import io
import json
import logging

from forge_app.jsonlog import JsonFormatter


def test_formatter_emits_one_valid_json_object_per_line():
    stream = io.StringIO()
    handler = logging.StreamHandler(stream)
    handler.setFormatter(JsonFormatter("9.9.9"))

    logger = logging.getLogger("forge.test.logs")
    logger.handlers[:] = [handler]
    logger.propagate = False
    logger.setLevel(logging.INFO)

    logger.info(
        "http_request",
        extra={
            "event": "http_request",
            "request_id": "req-1",
            "http_method": "GET",
            "http_path": "/healthz",
            "http_status": 200,
            "duration_ms": 1.5,
        },
    )

    line = stream.getvalue().strip()
    assert "\n" not in line
    payload = json.loads(line)
    assert payload["msg"] == "http_request"
    assert payload["event"] == "http_request"
    assert payload["request_id"] == "req-1"
    assert payload["http_status"] == 200
    assert payload["version"] == "9.9.9"
    assert payload["level"] == "INFO"


def test_formatter_includes_traceback_for_errors():
    stream = io.StringIO()
    handler = logging.StreamHandler(stream)
    handler.setFormatter(JsonFormatter("9.9.9"))

    logger = logging.getLogger("forge.test.errors")
    logger.handlers[:] = [handler]
    logger.propagate = False
    logger.setLevel(logging.ERROR)

    try:
        raise ValueError("boom")
    except ValueError:
        logger.exception("http_request_failed")

    payload = json.loads(stream.getvalue().strip())
    assert payload["level"] == "ERROR"
    assert "ValueError: boom" in payload["exc"]