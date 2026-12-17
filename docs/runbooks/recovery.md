# Recovery runbook

Run from `/opt/forge-ops` on the control VM after completing setup.

## Faulty release

```bash
sudo -u rundeck ./scripts/run-job.sh diagnose forge-app1
sudo -u rundeck ./scripts/run-job.sh rollback forge-app1 1.1.0
sudo -u rundeck ./scripts/run-job.sh health forge-app1
```

Expected: HTTP 200 and version 1.1.0. A healthy status from a different version
is not a successful deployment. The deliberately faulty 2.0.0 is rejected as a
rollback target. A missing or mismatched manifest also fails before deployment.

## Stopped service

For the failure demonstration, at the **forge-app1 console** run:

```bash
sudo systemctl stop forge-app
```

Back on the control VM:

```bash
sudo -u rundeck ./scripts/run-job.sh health forge-app1
# Expected failure; retain the output.
sudo -u rundeck ./scripts/run-job.sh diagnose forge-app1
sudo -u rundeck ./scripts/run-job.sh restart forge-app1
sudo -u rundeck ./scripts/run-job.sh health forge-app1
```

If restart fails, inspect its diagnostics before making another change. A restart
cannot repair a deliberately faulty release; that needs a rollback.

## Unreachable server

```bash
sudo -u rundeck ansible-playbook ansible/playbooks/health.yml -i ansible/inventories/lab/hosts-unreachable.yml
```

This uses the documentation-only 192.0.2.1 address and must exit nonzero. It does
not target a real application VM. An unreachable task is not a successful check.

## After recovery

Check both hosts, repeat deployment of the healthy release to verify idempotence,
and record the failed command, cause, correction, and outcome. Keep secrets out
of evidence. If a Rundeck job failed, retain the execution ID and its exit status.
