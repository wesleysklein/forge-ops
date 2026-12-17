# Deployment runbook

## Prerequisites
Complete [setup](../setup.md). Run from `/opt/forge-ops` on `forge-control`.
The local inventory, verified host keys, and deployment key must be available
to the `rundeck` account. The healthy release is `1.1.0`.

```bash
sudo -u rundeck ./scripts/run-job.sh deploy forge-app1 1.1.0
sudo -u rundeck ./scripts/run-job.sh deploy forge-app2 1.1.0
```

The roles configure users and packages, copy the selected release, prepare its
virtual environment, update the active symlink, and start/restart systemd as
needed. The gate requires HTTP 200 **and the requested version**. Updating a
release payload also notifies the restart handler.

Repeat both commands. With unchanged source/dependencies and a fresh package
cache, the second run should report `changed=0`. If not, inspect the changed
task instead of editing or suppressing its result. An expired apt cache may
legitimately refresh on a later run.

## Failure and rollback

```bash
sudo -u rundeck ./scripts/run-job.sh deploy forge-app1 2.0.0
# Expected nonzero exit. The faulty release may remain active.
sudo -u rundeck ./scripts/run-job.sh diagnose forge-app1
sudo -u rundeck ./scripts/run-job.sh rollback forge-app1 1.1.0
sudo -u rundeck ./scripts/run-job.sh health forge-app1
```

Rollback is an explicit redeployment of a selected healthy release; it is not
automatic or transactional. Previous directories are retained. The `previous`
symlink records the last active release, **not** an independently verified
known-good release. No automatic retention pruning is implemented.

Release IDs must use numeric `x.y.z` form and match `release.json`. Rollback
rejects deliberately faulty manifests. The direct playbooks validate these too;
Rundeck always goes through the wrapper's additional target/inventory checks.

Check mode is not an end-to-end deployment simulation: on fresh hosts it may
fail when dependencies or directories do not exist. The live health gate is
skipped in check mode. Validate real deployment and idempotence on disposable VMs.
