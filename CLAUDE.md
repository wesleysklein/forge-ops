# CLAUDE.md — agent context for FORGE

Project: FORGE — Automated Linux Operations Lab (repo `forge-ops`).
See `README.md` for the full overview and `docs/` for runbooks, the demo script,
security notes, cleanup, and the résumé description.

## Layout
- `releases/<version>/`: app payloads; `2.0.0` is deliberately faulty (health 503).
- `ansible/`: inventories, playbooks (deploy/rollback/health/restart/diagnose/site),
  roles (`forge_common`, `forge_app`, `forge_diag`).
- `rundeck/jobs/`: 14 importable job definitions (per target/release).
- `scripts/run-job.sh`: single validation + Ansible entry point used by jobs.
- `scripts/rundeck-import.sh`: imports job YAMLs with env credentials.
- `tests/`: pytest app/log/fault/metadata tests.

## Key commands
```bash
ansible-playbook ansible/playbooks/deploy.yml -e forge_version=1.1.0
ansible-playbook ansible/playbooks/deploy.yml -e forge_version=2.0.0   # expected: fail health gate
ansible-playbook ansible/playbooks/rollback.yml -e forge_version=1.1.0
ansible-playbook ansible/playbooks/health.yml
/tmp/forge-test-venv/bin/python -m pytest tests -q
```

## Boundaries
- Lab-only faults; never point these playbooks at production without review.
- No secrets in Git: SSH keys, Rundeck passwords, and the operator password live
  outside the repo. Use environment variables for Rundeck credentials.
- Rundeck 6.4 in this lab does not substitute `${option.*}` in inline scripts;
  jobs are generated per target/release. Document rather than hide this.
- The control VM is 2 GB; Rundeck + Ansible can OOM. Reduce the Rundeck heap or
  add memory before running heavy concurrent jobs.

## Agent context
`CODEX.md` is the Codex entry point and points back to this file. Keep both in sync.
