# Rundeck jobs

The project contains 14 importable job definitions: five action types (deploy,
health, diagnose, restart, rollback) across `forge-app1` and `forge-app2`, with
deploy/rollback also defined per release (1.1.0 and 2.0.0).

## Why per-target/per-release jobs

Rundeck 6.4 in this lab does not substitute `${option.*}` into inline script
steps and did not pass values from the `arguments` field during testing. Rather
than ship jobs that fail with `$1: unbound variable` or `bad substitution`, each
job bakes the approved target/release into the script and calls the same
`scripts/run-job.sh` used by operators. Operators select the job; input validation
and the health gate still run in the wrapper and Ansible.

## Import

```bash
export RUNDECK_URL=http://localhost:4440
export RUNDECK_USER=admin
export RUNDECK_PASSWORD='...'   # from a password manager, not the repo
./scripts/rundeck-import.sh
```

`scripts/rundeck-import.sh` logs in with a redirect-following session, imports every
YAML in this directory, and prints succeeded/failed counts. The project is
`forge-ops`.

## Job matrix

| Action | forge-app1 | forge-app2 |
|---|---|---|
| Check health | 1 job | 1 job |
| Collect diagnostics | 1 job | 1 job |
| Restart service | 1 job | 1 job |
| Deploy 1.1.0 / 2.0.0 | 2 jobs | 2 jobs |
| Roll back to 1.1.0 / 2.0.0 | 2 jobs | 2 jobs |

## Permissions

`/var/lib/rundeck/bootstrap/etc/forge-operators.aclpolicy` grants the
`forge-operators` group job read/run and execution/node read for the
`forge-ops` project. Administrative actions are denied (verified 403). The
operator account setup and the documented login blocker are in
`docs/security.md`.
