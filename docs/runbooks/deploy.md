# Deployment runbook

## Scope
Deploy a named release to one or both lab app VMs with the same Ansible path
used by Rundeck. The deploy playbook gates on `/healthz` and refuses to leave a
bad release as `current`.

## Prerequisites
- `limactl` VMs `forge-control`, `forge-app1`, `forge-app2` running.
- On `forge-control`: Ansible Core, Python 3, the lab SSH key available to the
  Ansible user, and `/opt/forge-ops` containing the repo.
- The target is in `ansible/inventories/lab/hosts.yml`.

## Deploy a release
```bash
limactl shell forge-control -- bash -lc '
  cd /opt/forge-ops
  ansible-playbook ansible/playbooks/deploy.yml -e forge_version=1.1.0
'
```
Target one host (useful for demos):
```bash
ansible-playbook ansible/playbooks/deploy.yml -e forge_version=1.1.0 -l forge-app2
```

## What happens
1. `forge_common`: creates `forge` user/group, `/opt/forge/{releases,venvs,shared}`,
   and required directories.
2. `forge_app`: copies `releases/<version>` to `/opt/forge/releases/<version>`,
   creates a venv, installs requirements, updates `/opt/forge/current`, renders
   and starts `forge-app.service`, then polls `/healthz`.
3. If the health check fails, the playbook exits non-zero with the 503 body and a
   rollback hint. The failed release may remain `current`; roll back explicitly.

## Verify
```bash
ansible-playbook ansible/playbooks/health.yml
curl -s http://forge-app1:8000/healthz
curl -s http://forge-app2:8000/healthz
```
Expected: HTTP 200 and the deployed version. For the faulty release, expect 503
with `fault:health`.

## Idempotence
Run the same deploy twice. The second run must report `changed=0` (excluding
read-only tasks). If it reports changes, compare the role tasks and templates for
timestamps, random content, or unconditional service restarts.

## Rollback from a deploy
```bash
ansible-playbook ansible/playbooks/rollback.yml -e forge_version=1.1.0
```
`rollback.yml` requires a release and reuses `deploy.yml`; it also asserts the
previous release record. See `recovery.md`.

## Rundeck
The job `FORGE — Deploy <version> to <target>` runs the same playbook through
`scripts/run-job.sh`. Import jobs with `scripts/rundeck-import.sh` and credentials
from the environment. A failed Rundeck execution preserves the Ansible output in
the Rundeck log.

## Troubleshooting
See `troubleshooting.md`. Common issues: stale SSH host key, key not readable by
the Ansible/Rundeck user, missing roles path (`ANSIBLE_ROLES_PATH`), and the
control VM running out of memory (Rundeck + Ansible on 2 GB).
