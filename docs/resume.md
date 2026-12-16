# Résumé description

## FORGE — Automated Linux Operations Lab (portfolio project)

Built a reproducible Linux operations lab that demonstrates a complete release,
deployment, verification, failure, recovery, and rollback loop using Ansible,
Rundeck, Python, Bash, and Git. Created a FastAPI service with structured JSON
logs, health/version endpoints, and a deliberately faulty release for recovery
drills. Reusable Ansible roles configure a dedicated service user and directories,
deploy versioned releases into a virtualenv, manage a systemd unit, gate deploys
on `/healthz`, collect diagnostics, restart failed services, and roll back to a
previous known-good release. Proved idempotence (second run `changed=0`), safe
failure on the faulty release (health gate exits non-zero with a rollback hint),
successful rollback, and Rundeck jobs that invoke the same playbooks with
preserved execution logs. Implemented a deny-by-default Rundeck ACL policy for
operator vs. administrator access and documented security choices, limitations,
and cleanup. Tests: 10 passing pytest cases plus end-to-end lab checks.

## Skills evidenced
- Automation: Ansible (roles, inventories, templates, handlers, idempotence,
  health gates, error messages), Bash, Python.
- Operations: systemd, service health checks, log/diagnostic collection,
  release/rollback procedures, runbooks.
- UI/automation integration: Rundeck job definitions, execution logs, ACL-based
  operator/admin separation.
- Engineering rigor: tests, idempotence checks, reproducible lab, documentation,
  explicit verified-vs-blocked reporting.
