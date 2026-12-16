# FORGE 2.0.0

Deliberately faulty release used for recovery demonstrations.

## Contents

- `forge_app/` — same service with a documented, environment-controlled fault.
- `requirements.txt` — runtime dependencies.

## The fault

`release.json` declares `"fault": "health"`. The `forge_app` role passes this to
the service as `FORGE_FAULT=health`. In that state:

- `GET /healthz` returns `503` with `status: "unhealthy"` and `fault: "health"`.
- `GET /` still serves the page but shows a DEGRADED banner and status.
- `/version` reports the active fault.

The fault is **not** a random failure and **not** enabled in 1.1.0. It exists
only to rehearse detection and rollback. Rolling back to 1.1.0 removes it.

## Recovery

Deploy the previous known-good release:

```bash
ansible-playbook ansible/playbooks/rollback.yml \
  -i ansible/inventories/lab/hosts.yml \
  -e forge_version=1.1.0
```

The rollback playbook reuses the same deploy path, restarts the service, and
re-runs the health gate.
