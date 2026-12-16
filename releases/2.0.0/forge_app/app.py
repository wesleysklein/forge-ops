"""FORGE lab web service.

Endpoints:
    GET /         small status page with hostname and version
    GET /healthz  liveness/readiness probe (200 healthy)
    GET /version  machine-readable version and startup information

All request logs are emitted as JSON lines on stdout.
"""

from __future__ import annotations

import html
import logging
import os
import socket
import sys
import time
import uuid
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, JSONResponse

from .jsonlog import JsonFormatter

STARTED_MONOTONIC = time.monotonic()
STARTED_UTC = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def _read_version() -> str:
    here = Path(__file__).resolve()
    for candidate in (here.parents[1] / "VERSION", here.parents[2] / "VERSION"):
        try:
            value = candidate.read_text(encoding="utf-8").strip()
            if value:
                return value
        except OSError:
            continue
    return "0.0.0-dev"


VERSION = os.environ.get("FORGE_VERSION", "").strip() or _read_version()
FAULT = os.environ.get("FORGE_FAULT", "").strip().lower()
HOSTNAME = socket.gethostname()

logger = logging.getLogger("forge_app")
logger.setLevel(logging.INFO)
logger.propagate = False
if not logger.handlers:
    _stream_handler = logging.StreamHandler(sys.stdout)
    _stream_handler.setFormatter(JsonFormatter(VERSION))
    logger.addHandler(_stream_handler)

app = FastAPI(
    title="FORGE Lab Service",
    version=VERSION,
    description="Demo service for the FORGE automation and recovery lab.",
)


def _uptime_seconds() -> float:
    return round(time.monotonic() - STARTED_MONOTONIC, 1)


@app.middleware("http")
async def log_http_request(request: Request, call_next):
    request_id = request.headers.get("x-request-id") or str(uuid.uuid4())
    started = time.perf_counter()
    try:
        response = await call_next(request)
    except Exception:
        logger.exception(
            "http_request_failed",
            extra={
                "event": "http_request_failed",
                "request_id": request_id,
                "http_method": request.method,
                "http_path": request.url.path,
                "http_status": 500,
            },
        )
        raise
    duration_ms = round((time.perf_counter() - started) * 1000, 2)
    logger.info(
        "http_request",
        extra={
            "event": "http_request",
            "request_id": request_id,
            "http_method": request.method,
            "http_path": request.url.path,
            "http_status": response.status_code,
            "duration_ms": duration_ms,
        },
    )
    response.headers["X-Request-ID"] = request_id
    return response


@app.get("/", response_class=HTMLResponse)
def index() -> str:
    safe_host = html.escape(HOSTNAME)
    degraded = FAULT == "health"
    status_text = "degraded" if degraded else "healthy"
    banner = (
        '<p class="degraded"><strong>DEGRADED:</strong> the injected health fault is active.</p>'
        if degraded
        else ""
    )
    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>FORGE — {VERSION}</title>
  <style>
    body {{ font-family: system-ui, -apple-system, sans-serif; max-width: 44rem; margin: 3rem auto; padding: 0 1rem; color: #1b1f24; }}
    h1 {{ margin-bottom: 0.25rem; }}
    .card {{ border: 1px solid #d7dce2; border-radius: 10px; padding: 1rem 1.25rem; margin: 1rem 0; }}
    code {{ background: #f2f4f7; padding: 0.1rem 0.3rem; border-radius: 4px; }}
    .muted {{ color: #5b6470; }}
    .degraded {{ color: #a33a3a; font-weight: 600; }}
  </style>
</head>
<body>
  <h1>FORGE lab service</h1>
  <p class="muted">Automated Linux Operations Lab — application status</p>
  {banner}
  <div class="card">
    <p><strong>Hostname:</strong> <code>{safe_host}</code></p>
    <p><strong>Version:</strong> {VERSION}</p>
    <p><strong>Status:</strong> {status_text}</p>
    <p><strong>Uptime:</strong> {_uptime_seconds()}s</p>
  </div>
  <p class="muted">Health: <a href="/healthz">/healthz</a> · Version: <a href="/version">/version</a></p>
</body>
</html>"""


@app.get("/healthz")
def healthz():
    if FAULT == "health":
        logger.error(
            "health_check_failed",
            extra={
                "event": "health_check_failed",
                "fault": "health",
                "http_status": 503,
            },
        )
        return JSONResponse(
            {
                "status": "unhealthy",
                "version": VERSION,
                "hostname": HOSTNAME,
                "fault": "health",
                "detail": "Injected lab fault: health endpoint reports unhealthy.",
            },
            status_code=503,
        )
    return JSONResponse(
        {
            "status": "ok",
            "version": VERSION,
            "hostname": HOSTNAME,
            "uptime_seconds": _uptime_seconds(),
        }
    )


@app.get("/version")
def version():
    return {
        "version": VERSION,
        "hostname": HOSTNAME,
        "fault": FAULT or None,
        "started_at": STARTED_UTC,
        "uptime_seconds": _uptime_seconds(),
    }


@app.exception_handler(404)
def not_found(request: Request, exc: Exception):
    return JSONResponse(
        {"detail": "Not found", "path": request.url.path},
        status_code=404,
    )


logger.info(
    "service_started",
    extra={
        "event": "service_started",
        "version": VERSION,
        "hostname": HOSTNAME,
        "fault": FAULT or None,
    },
)