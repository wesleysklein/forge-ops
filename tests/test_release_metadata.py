"""Guard rails for the release catalog."""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _metadata(version: str) -> dict:
    return json.loads((ROOT / "releases" / version / "release.json").read_text(encoding="utf-8"))


def test_stable_release_has_no_fault():
    metadata = _metadata("1.1.0")
    assert metadata["version"] == "1.1.0"
    assert metadata.get("fault") is None
    assert (ROOT / "releases/1.1.0/VERSION").read_text(encoding="utf-8").strip() == "1.1.0"


def test_faulty_release_is_explicit_and_documented():
    metadata = _metadata("2.0.0")
    assert metadata["version"] == "2.0.0"
    assert metadata["fault"] == "health"
    faulty_app = (ROOT / "releases/2.0.0/forge_app/app.py").read_text(encoding="utf-8")
    stable_app = (ROOT / "releases/1.1.0/forge_app/app.py").read_text(encoding="utf-8")
    assert "FORGE_FAULT" in faulty_app
    assert "FORGE_FAULT" not in stable_app