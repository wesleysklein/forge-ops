# FORGE 1.1.0

Stable initial release of the FORGE lab service.

## Contents

- `forge_app/` — FastAPI service (`/`, `/healthz`, `/version`) with JSON logs.
- `requirements.txt` — runtime dependencies.

## Behaviour

- `GET /` shows the hostname and the deployed version.
- `GET /healthz` returns `200` with a JSON status body.
- `GET /version` returns version, hostname, start time, and uptime.
- No fault injection is enabled in this release.

## Deployment

Installed by the `forge_app` Ansible role as `/opt/forge/releases/1.1.0`
with a shared `/opt/forge/current` symlink and a systemd unit.