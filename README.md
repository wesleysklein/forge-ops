# FORGE — Automated Linux Operations Lab

A self-contained, reproducible Linux operations lab that demonstrates a full
release → deploy → verify → break → recover → roll back loop using Ansible,
Rundeck, Python, Bash, and Git. It is built as a portfolio project for a
Junior Automation & OpenShift Engineer role: every step is scripted, gated,
and verifiable.

## What this demonstrates

- Versioned application releases with a health gate and a deliberately faulty release.
- Idempotent Ansible roles, inventories, templates, and playbooks.
- A release/rollback workflow that restores a previous known-good release.
- Rundeck job definitions that call the **same** Ansible playbooks (no drift).
- Separate operator/administrator permissions with a deny-by-default ACL policy.
- Tests and a demo script that prove the loop, including a faulty deploy and an
  unreachable-host failure.

## Architecture

```mermaid
flowchart LR
  operator["Operator / Rundeck UI"]
  rundeck["Rundeck 6.4<br/>forge-control"]
  ansible["Ansible Core<br/>same playbooks"]
  app1["forge-app1<br/>Ubuntu + FastAPI<br/>1.1.0 / 2.0.0"]
  app2["forge-app2<br/>Ubuntu + FastAPI<br/>1.1.0 / 2.0.0"]
  git["Git repository<br/>releases/, ansible/, rundeck/"]

  operator -->|run job| rundeck
  rundeck -->|SSH + Ansible| app1
  rundeck -->|SSH + Ansible| app2
  ansible -->|same playbooks| app1
  ansible -->|same playbooks| app2
  git -->|release payloads| app1
  git -->|release payloads| app2
  app1 -->|/healthz| operator
  app2 -->|/healthz| operator
```

Flow:

1. A release payload (`releases/<version>/`) is copied to `/opt/forge/releases/<version>` on each app.
2. `deploy.yml` creates the app user/directories, installs a venv, switches `/opt/forge/current`, restarts the systemd unit, and gates on `/healthz`.
3. If the gate fails, the playbook exits non-zero with an actionable rollback hint.
4. `rollback.yml` redeploys a previously verified release and re-runs the health gate.
5. Rundeck jobs wrap the same playbooks; logs and failure states are preserved by Rundeck.

## Repository map

```text
forge-ops/
├── releases/
│   ├── 1.1.0/          # known-good release (FastAPI + JSON logs)
│   └── 2.0.0/          # faulty release (FORGE_FAULT=health returns 503)
├── ansible/
│   ├── ansible.cfg
│   ├── inventories/lab/     # hosts.yml, hosts-unreachable.yml, group_vars
│   ├── playbooks/           # deploy, rollback, health, restart, diagnose, site
│   └── roles/               # forge_common, forge_app, forge_diag
├── rundeck/
│   ├── jobs/                # 14 importable job definitions (2 targets x actions/releases)
│   └── README.md
├── scripts/
│   ├── run-job.sh           # single validation + Ansible entry point used by jobs
│   └── rundeck-import.sh    # import all job YAMLs with env credentials
├── tests/                   # pytest suite for the app, logs, fault, metadata
├── docs/
│   ├── architecture.md
│   ├── runbooks/{deploy,recovery,troubleshooting}.md
│   ├── demo-script.md
│   ├── resume.md
│   ├── security.md
│   └── cleanup.md
└── .github/ workflows (optional) and agent context files
```

## Prerequisites

- macOS arm64 with 8 GB RAM (the lab uses 2 GB control + 1.5 GB per app VM; total 5 GB).
- [Lima](https://lima-vm.io/) (`limactl`) and Homebrew.
- On the control VM: OpenJDK 17 JRE, Ansible Core, Python 3, and Rundeck 6.4.
- No secrets in Git. The lab SSH key and Rundeck credentials live outside the repo
  (`~/.ssh/forge_ops_lab`, `/root/forge-operator.pass`, Rundeck's own config).

## Quick start (exact commands)

Start the lab VMs (control 2 vCPU/2 GiB, app1/app2 1 vCPU/1.5 GiB each):

```bash
limactl start --name forge-control --memory 2 --cpus 2 --disk 20 --vm-type vz \
  --network lima:shared --tty=false template:ubuntu
limactl start --name forge-app1 --memory 1.5 --cpus 1 --disk 20 --vm-type vz \
  --network lima:shared --tty=false template:ubuntu
limactl start --name forge-app2 --memory 1.5 --cpus 1 --disk 20 --vm-type vz \
  --network lima:shared --tty=false template:ubuntu
```

On `forge-control`, install/configure Ansible and Rundeck (see the bootstrap notes in
`docs/runbooks/deploy.md`), then deploy:

```bash
limactl shell forge-control -- bash -lc '
  cd /opt/forge-ops
  ansible-playbook ansible/playbooks/deploy.yml -e forge_version=1.1.0
'
```

Check health and idempotence:

```bash
ansible-playbook ansible/playbooks/health.yml
ansible-playbook ansible/playbooks/deploy.yml -e forge_version=1.1.0   # changed=0
```

Demonstrate the faulty release and recovery:

```bash
ansible-playbook ansible/playbooks/deploy.yml -e forge_version=2.0.0   # fails the health gate
ansible-playbook ansible/playbooks/rollback.yml -e forge_version=1.1.0
ansible-playbook ansible/playbooks/health.yml
```

Rundeck jobs (14) call the same playbooks; import them with:

```bash
export RUNDECK_URL=http://localhost:4440
export RUNDECK_USER=admin
export RUNDECK_PASSWORD='...'   # from a password manager, not the repo
./scripts/rundeck-import.sh
```

Then run a job in the Rundeck UI (Jobs → select a job → Run Job Now), e.g.
`FORGE — Deploy 2.0.0 to forge-app2` (expected: failed at the health gate) and
`FORGE — Roll back to 1.1.0 on forge-app2` (expected: succeeded).

## Verified results (this environment)

| Check | Result |
|---|---|
| pytest suite | 10 passed, 0 failed |
| Deploy 1.1.0 to app1/app2 | healthy (`/healthz` 200, version 1.1.0) |
| Second deploy, unchanged | `changed=0` (idempotent) |
| Deploy 2.0.0 (faulty) | fails the health gate with the 503 `fault:health` body and rollback hint |
| Rollback to 1.1.0 | succeeds; app returns to 1.1.0 and healthy |
| Rundeck: health job (app2) | succeeded |
| Rundeck: deploy 2.0.0 (app2) | failed at the health gate (exit 2) |
| Rundeck: rollback 1.1.0 (app2) | succeeded; app2 back on 1.1.0, healthy |
| Operator/admin ACL | admin actions denied with HTTP 403 for the operator principal |
| Unreachable host inventory | `hosts-unreachable.yml` produces a useful failure (documented; run with `-i ansible/inventories/lab/hosts-unreachable.yml`) |

See `docs/runbooks/troubleshooting.md` for how to reproduce each check and for
the exact commands. Anything not listed here was not verified.

## Rundeck jobs

The project contains 14 jobs (five action types across two targets, with
deploy/rollback per release). This shape avoids a Rundeck 6.4 limitation where
inline script steps do not receive `${option.*}` values in this environment;
each job has the approved target/release baked in and still validates through
`scripts/run-job.sh` and the Ansible health gate. See `rundeck/jobs/README.md`.

## Security choices and limitations

- Least privilege: the app runs as a dedicated unprivileged user; releases are
  root-owned; the service account is not root.
- Deny-by-default ACL: operators get job read/run and execution/node read only;
  job create/update/delete and project administration are denied (403).
- Secrets stay out of Git: SSH keys, Rundeck passwords, and the operator password
  live outside the repository. Example configs only.
- The lab is intentionally isolated (Lima VMs, private network). Fault demos are
  confined to the lab.
- Limitations: Rundeck 6.4 inline-script option injection is unreliable in this
  environment, hence the generated per-target/per-release jobs; the operator
  account login via `realm.properties` was blocked during the final test and is
  documented in `docs/security.md`. Neither issue affects the Ansible loop.

## Cleanup

Remove only lab resources: stop/delete the three Lima VMs and the Rundeck data
directory on the control VM. Exact commands are in `docs/cleanup.md`.

## Résumé description

See `docs/resume.md` (written only from completed, verified functionality).
