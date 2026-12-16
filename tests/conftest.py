"""Shared test setup.

The service is imported from a release directory so the same suite can verify
the healthy 1.1.0 release and, in a separate subprocess, the faulty 2.0.0
release. Set FORGE_RELEASE to override the release used by the in-process
tests.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
RELEASE = Path(os.environ.get("FORGE_RELEASE", ROOT / "releases/1.1.0")).resolve()


def pytest_sessionstart(session: pytest.Session) -> None:
    if str(RELEASE) not in sys.path:
        sys.path.insert(0, str(RELEASE))
    os.environ["FORGE_VERSION"] = (RELEASE / "VERSION").read_text(encoding="utf-8").strip()
    os.environ.pop("FORGE_FAULT", None)


@pytest.fixture(scope="session")
def release_dir() -> Path:
    return RELEASE


@pytest.fixture(scope="session")
def version() -> str:
    return os.environ["FORGE_VERSION"]


@pytest.fixture()
def client():
    from fastapi.testclient import TestClient

    from forge_app.app import app

    with TestClient(app) as test_client:
        yield test_client