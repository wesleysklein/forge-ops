"""Minimal JSON-lines logging for the FORGE service.

Each log record is written as a single JSON object line so journald, file
collectors, and Rundeck logs can be parsed without regexes.
"""

from __future__ import annotations

import json
import logging
import socket
from datetime import datetime, timezone


class JsonFormatter(logging.Formatter):
    """Format log records as single-line JSON objects."""

    _EXTRA_KEYS = (
        "event",
        "request_id",
        "http_method",
        "http_path",
        "http_status",
        "duration_ms",
        "fault",
        "error",
    )

    def __init__(self, version: str) -> None:
        super().__init__()
        self.version = version

    def format(self, record: logging.LogRecord) -> str:
        payload = {
            "ts": datetime.now(timezone.utc)
            .isoformat(timespec="milliseconds")
            .replace("+00:00", "Z"),
            "level": record.levelname,
            "logger": record.name,
            "msg": record.getMessage(),
            "host": socket.gethostname(),
            "version": self.version,
        }
        for key in self._EXTRA_KEYS:
            value = getattr(record, key, None)
            if value is not None:
                payload[key] = value
        if record.exc_info:
            payload["exc"] = self.formatException(record.exc_info)
        return json.dumps(payload, separators=(",", ":"), default=str)