"""Run the FORGE service with uvicorn."""

from __future__ import annotations

import os

import uvicorn

from .app import app


def main() -> None:
    host = os.environ.get("FORGE_BIND_HOST", "0.0.0.0")
    port = int(os.environ.get("FORGE_PORT", "8000"))
    uvicorn.run(app, host=host, port=port, log_config=None)


if __name__ == "__main__":
    main()