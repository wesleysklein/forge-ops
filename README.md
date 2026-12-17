# FORGE

**Fleet Operations, Recovery & Governance Engine**

An automated Linux operations lab built with Ansible, Rundeck, Python, Bash, and Git.

FORGE deploys a versioned Python service to two Linux VMs, checks its health and
version, and gives operators repeatable jobs for diagnosis, restart, and rollback.
A deliberately faulty release makes failure handling visible and testable.

**Status:** portfolio lab, with application tests, operational regression tests,
and a GitHub Actions workflow. See [validation status](docs/validation.md) for
exactly what has been run and what still requires a live environment.

## The demonstration

1. Deploy `1.1.0` to both servers and verify `/healthz`.
2. Repeat the deployment and check for `changed=0`.
3. Deploy faulty `2.0.0`; the health gate must return a failed job.
4. Inspect diagnostics and explicitly roll back to `1.1.0`.
5. Run approved jobs as an operator and verify administrative actions are denied.

**A failed health gate does not automatically roll back.** The faulty release can
remain active until an operator restores a healthy release. FORGE does not promise
zero downtime or production availability.

## Architecture

```mermaid
flowchart TD
  repo["FORGE repository"] --> runner["Ansible playbooks"]
  operator["Operator"] --> rundeck["Rundeck: approved jobs"]
  rundeck --> wrapper["Validated job wrapper"]
  wrapper --> runner
  runner --> app1["Linux VM: forge-app1"]
  runner --> app2["Linux VM: forge-app2"]
```

Rundeck and Ansible run on a control VM. Both application servers run the service
under systemd as an unprivileged account. The deployment account is separate.

## Start here

- **Try the Python application:** Python 3.12, then:

  ```bash
  python3 -m venv .venv
  source .venv/bin/activate
  python -m pip install -r requirements-dev.txt
  PYTHONPATH=releases/1.1.0 python -m uvicorn forge_app.app:app --host 127.0.0.1 --port 8000
  ```

  Open <http://127.0.0.1:8000>. Stop with Ctrl+C.

- **Build the full lab:** follow [setup](docs/setup.md), then [Rundeck configuration](docs/rundeck.md).
- **Run the demonstration:** follow the [demo script](docs/demo-script.md).
- **Investigate a failure:** use the [troubleshooting runbook](docs/runbooks/troubleshooting.md).

The checked-in inventory contains documentation-only IP addresses. Create the
ignored `ansible/inventories/local/` inventory before contacting any servers.

## Operational commands

On the prepared control VM, from `/opt/forge-ops`:

```bash
sudo -u rundeck ./scripts/run-job.sh deploy forge-app1 1.1.0
sudo -u rundeck ./scripts/run-job.sh health forge-app1
sudo -u rundeck ./scripts/run-job.sh diagnose forge-app1
sudo -u rundeck ./scripts/run-job.sh restart forge-app1
sudo -u rundeck ./scripts/run-job.sh rollback forge-app1 1.1.0
```

Repeat for `forge-app2`. To demonstrate a failed deployment, select `2.0.0` with
`deploy`; rollback deliberately refuses releases with a fault in their manifest.
All operations target the lab's two approved host aliases.

## Checks

```bash
# No third-party dependencies, network, or VMs needed:
python3 -m unittest discover -s tests/unit -v

# Full application tests and configuration checks (Python 3.12):
python -m pip install -r requirements-dev.txt -r requirements-automation.txt
python -m pytest tests -q
bash scripts/check.sh
```

The CI workflow runs the full checks. It does not provision VMs or prove live
Rundeck authorization. Follow the [validation matrix](docs/validation.md) for those.

## Repository guide

| Location | Purpose |
|---|---|
| `releases/` | Healthy and deliberately faulty FastAPI services |
| `ansible/` | Inventories, service configuration, deployment and recovery |
| `rundeck/jobs/` | Twelve approved jobs across two application servers |
| `rundeck/acl/` | Operator access policy |
| `scripts/` | Validated job execution, API import, verification and checks |
| `tests/` | Application tests and operational regression tests |
| `docs/` | Setup, architecture, runbooks, demo and validation status |

## Boundaries

This is a learning lab, not an accredited or production-hardened platform. It
requires network access for OS and Python dependencies. There is no OpenShift
component yet. No STIG, NIST, clearance, or air-gap compliance is claimed.

See [security and limitations](docs/security.md), [cleanup](docs/cleanup.md), and
[contributing](CONTRIBUTING.md). No open-source license has been selected; public
visibility alone does not grant reuse rights.
