# FORGE agent context

FORGE is an automated Linux operations portfolio lab. Read README.md and
`docs/validation.md` before making claims about readiness or completed checks.

- Healthy release: 1.1.0. Deliberately faulty release: 2.0.0.
- Shared operations path: `scripts/run-job.sh` → Ansible playbooks/roles.
- Twelve Rundeck jobs: fixed targets/actions; rollback only to a healthy manifest.
- Inventory template: `ansible/inventories/lab/`; real inventory: ignored `local/`.
- Tests: `python3 -m unittest discover -s tests/unit -v` without dependencies;
  `python -m pytest tests -q` and `bash scripts/check.sh` with the documented tools.
- Setup and permissions: `docs/setup.md`, `docs/rundeck.md`.

Faults are lab-only. Never run against production or unrelated hosts. Keep secrets
out of Git. Keep SSH host verification on. A failed deployment may remain active;
rollback is explicit. The previous symlink is not a verified-good release registry.
Do not claim live authentication, authorization, idempotence, or fresh setup was
verified just because regression tests pass. Update validation status honestly.
