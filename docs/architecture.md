# Architecture

## Logical view

```mermaid
flowchart TB
  subgraph host["macOS host (8 GB RAM)"]
    lima["Lima / vz (arm64)"]
  end

  subgraph control["forge-control (2 vCPU / 2 GiB)"]
    rd["Rundeck 6.4<br/>API + UI"]
    an["Ansible Core<br/>roles: forge_common, forge_app, forge_diag"]
    repo["/opt/forge-ops<br/>same Git checkout"]
  end

  subgraph apps["Application VMs (1 vCPU / 1.5 GiB each)"]
    a1["forge-app1<br/>forge_app.service<br/>/opt/forge/current -> releases/1.1.0|2.0.0"]
    a2["forge-app2<br/>forge_app.service<br/>/opt/forge/current -> releases/1.1.0|2.0.0"]
  end

  lima --> control
  lima --> a1
  lima --> a2

  operator["Operator"] -->|UI / API| rd
  rd -->|SSH key + Ansible| an
  an -->|copy release, venv, systemd, health gate| a1
  an -->|copy release, venv, systemd, health gate| a2
  repo -.->|payloads/playbooks| an
  a1 -->|/healthz, /version, /| operator
  a2 -->|/healthz, /version, /| operator
```

## Request and change flow

1. **Artifact**: a release directory contains the app package, `release.json`,
   `VERSION`, and requirements. `2.0.0` sets `fault: health` and the app reads
   `FORGE_FAULT=health` to return 503 on `/healthz` while still serving `/` with
   a DEGRADED banner.
2. **Deploy**: `ansible/playbooks/deploy.yml` → `forge_common` (user, directories,
   packages) → `forge_app` (copy payload, venv/pip, symlink `current`, systemd
   unit, health gate with retries). On failure the playbook exits non-zero and
   prints the rollback command.
3. **Verify**: `health.yml` probes `/healthz` on every target and fails if any
   target is unhealthy or unreachable.
4. **Recover**: `rollback.yml` requires a release, redeploys it through the same
   `forge_app` role, and re-runs the health gate.
5. **Diagnose/restart**: `diagnose.yml` collects release, service, log, and disk
   data read-only; `restart.yml` restarts the unit and checks health.
6. **Rundeck**: jobs call `scripts/run-job.sh`, which validates the target and
   release, sets `ANSIBLE_CONFIG`/`ANSIBLE_ROLES_PATH`, and execs the same
   playbook. Rundeck preserves the execution log and marks failures accurately.

## Design decisions

- **Lima over Docker/VMware**: native arm64 VMs, reproducible YAML/CLI setup,
  cheap teardown; the host is 8 GB, so the lab is sized to 5 GB of guests.
- **One automation path**: Rundeck calls the same Ansible playbooks, so the UI
  cannot drift from CI/operator runs.
- **Health gate in the deploy role**: a bad release cannot be switched in as
  "current" without a healthy `/healthz`; the faulty release is deliberate and documented.
- **Idempotence**: absolute paths, no timestamps in managed content, and the
  symlink/service tasks report no changes when the environment is already correct.
- **Separate config from code**: releases contain application code; inventory,
  group vars, and roles contain configuration.

## Verify the architecture locally

```bash
limactl shell forge-control -- bash -lc '
  cd /opt/forge-ops
  ansible-playbook ansible/playbooks/health.yml
  curl -s http://forge-app1:8000/healthz
  curl -s http://forge-app2:8000/healthz
'
```

(Append `-e ansible_host=...` if your inventory names differ; the lab inventory
uses the Lima private network addresses.)
