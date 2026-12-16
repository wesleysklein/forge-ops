# Recovery runbook

## Scenario 1: faulty release deployed
Symptom: deploy exits non-zero; `/healthz` returns 503 with `fault:health`; the
index may show a DEGRADED banner.

```bash
# confirm
curl -s http://forge-app2:8000/healthz
# roll back to the last known-good release
ansible-playbook ansible/playbooks/rollback.yml -e forge_version=1.1.0
# verify
ansible-playbook ansible/playbooks/health.yml
```
Expected: rollback succeeds, `/healthz` 200 with version 1.1.0.

## Scenario 2: service stopped
```bash
ansible-playbook ansible/playbooks/restart.yml -l forge-app1
ansible-playbook ansible/playbooks/health.yml -l forge-app1
```
`restart.yml` restarts the unit and checks health. If the service cannot start,
use `diagnose.yml` to collect logs and then fix the cause (bad config, missing
release, disk space) before restarting.

## Scenario 3: unreachable host
Use the unreachable inventory to see a useful failure without touching real apps:
```bash
ansible-playbook ansible/playbooks/health.yml \
  -i ansible/inventories/lab/hosts-unreachable.yml
```
Expected: a clear unreachable/error message and non-zero exit. Do not run this
against production-style inventories.

## Scenario 4: bad rollback target
`rollback.yml` validates that the requested release exists and has a matching
`release.json` version. If the release is missing or the manifest mismatches, the
playbook fails before changing anything. Choose a known-good release (1.1.0 in
this lab).

## Scenario 5: Rundeck execution fails
Open the Rundeck execution log (it preserves the full Ansible output). Common
causes: the job targets a stale release, the control VM is out of memory, or the
Rundeck user cannot read `/opt/forge-ops`/the SSH key. Fix the underlying cause
and re-run; do not edit the playbook from the UI.

## After any recovery
1. Run `health.yml` on all targets.
2. Run the deploy again for the current version to confirm idempotence
   (`changed=0`).
3. Record the incident, the release, and the rollback command in the lab notes.
