"""End-to-end check that the faulty 2.0.0 release really behaves faultily.

The 1.1.0 tests run in-process. This test boots 2.0.0 in a subprocess with
FORGE_FAULT=health so the 503 path is exercised exactly as the lab would see it.
"""

from __future__ import annotations

import json
import os
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
FAULTY_RELEASE = ROOT / "releases" / "2.0.0"


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def _wait_for_health(port: int, timeout: float = 20.0) -> tuple[int, dict]:
    deadline = time.time() + timeout
    last_error = "no response"
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/healthz", timeout=2) as response:
                return response.status, json.loads(response.read())
        except urllib.error.HTTPError as exc:
            body = exc.read().decode("utf-8", "replace")
            try:
                return exc.code, json.loads(body)
            except json.JSONDecodeError:
                last_error = body[:200]
        except OSError as exc:
            last_error = str(exc)
        time.sleep(0.2)
    pytest.fail(f"service did not become ready: {last_error}")


def test_faulty_release_returns_503_on_healthz():
    port = _free_port()
    env = os.environ.copy()
    env.update(
        {
            "PYTHONPATH": str(FAULTY_RELEASE),
            "FORGE_VERSION": "2.0.0",
            "FORGE_FAULT": "health",
        }
    )

    process = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "uvicorn",
            "forge_app.app:app",
            "--host",
            "127.0.0.1",
            "--port",
            str(port),
            "--log-level",
            "warning",
        ],
        cwd=FAULTY_RELEASE,
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
    )

    try:
        status, payload = _wait_for_health(port)
        assert status == 503
        assert payload["status"] == "unhealthy"
        assert payload["fault"] == "health"
        assert payload["version"] == "2.0.0"

        with urllib.request.urlopen(f"http://127.0.0.1:{port}/", timeout=2) as response:
            page = response.read().decode("utf-8")
        assert "DEGRADED" in page
        assert "2.0.0" in page
    finally:
        process.terminate()
        try:
            process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            process.kill()