"""Tests for the healthy 1.1.0 service."""

from __future__ import annotations

import socket


def test_index_shows_hostname_and_version(client, version):
    response = client.get("/")
    assert response.status_code == 200
    body = response.text
    assert version in body
    assert socket.gethostname() in body
    assert "healthy" in body


def test_healthz_ok(client, version):
    response = client.get("/healthz")
    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "ok"
    assert payload["version"] == version
    assert payload["hostname"] == socket.gethostname()


def test_version_endpoint(client, version):
    response = client.get("/version")
    assert response.status_code == 200
    payload = response.json()
    assert payload["version"] == version
    assert payload["hostname"] == socket.gethostname()
    assert "started_at" in payload
    assert payload["uptime_seconds"] >= 0


def test_unknown_path_returns_json_404(client):
    response = client.get("/does-not-exist")
    assert response.status_code == 404
    assert response.json()["detail"] == "Not found"


def test_request_id_header_is_reflected(client):
    response = client.get("/healthz", headers={"x-request-id": "test-request-123"})
    assert response.status_code == 200
    assert response.headers["x-request-id"] == "test-request-123"