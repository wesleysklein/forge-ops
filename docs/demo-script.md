# Portfolio demonstration script (follow along while recording)

Target length: 6-8 minutes. Narrate the problem, the guardrails, and the evidence.
Use `forge-control` for commands and the Rundeck UI for the job layer.

## 0. Context (30s)
"This is FORGE, a reproducible Linux operations lab. It shows a release, deploy,
health gate, failure, recovery, and rollback loop, with Rundeck calling the same
Ansible playbooks."

## 1. Show the lab and the two releases (1m)
```bash
limactl list
ls releases/1.1.0 releases/2.0.0
cat releases/2.0.0/release.json   # fault: health
```
Narrate: 1.1.0 is known-good; 2.0.0 deliberately returns 503 on `/healthz`.

## 2. Deploy the good release and show health (1m)
```bash
ansible-playbook ansible/playbooks/deploy.yml -e forge_version=1.1.0
ansible-playbook ansible/playbooks/health.yml
curl -s http://forge-app1:8000/healthz
curl -s http://forge-app2:8000/healthz
```
Expected: both 200 with version 1.1.0. Show the idempotence re-run (`changed=0`).

## 3. Deploy the faulty release and show the gate (1.5m)
```bash
ansible-playbook ansible/playbooks/deploy.yml -e forge_version=2.0.0; echo "exit=$?"
curl -s http://forge-app2:8000/healthz
```
Expected: non-zero exit, 503 with `fault:health`, and the rollback hint in the
output. Emphasize: the pipeline fails safely instead of shipping a bad release.

## 4. Roll back and prove recovery (1.5m)
```bash
ansible-playbook ansible/playbooks/rollback.yml -e forge_version=1.1.0; echo "exit=$?"
ansible-playbook ansible/playbooks/health.yml
curl -s http://forge-app2:8000/healthz
```
Expected: rollback succeeds, health 200, version 1.1.0.

## 5. Rundeck: same automation, operator view (1.5m)
Open Rundeck (UI or API), show the 14 jobs, run:
- `FORGE — Check application health (forge-app2)` → succeeded.
- `FORGE — Deploy 2.0.0 to forge-app2` → failed at the health gate.
- `FORGE — Roll back to 1.1.0 on forge-app2` → succeeded.
Narrate: Rundeck calls the same playbooks; logs and failure states are preserved.

## 6. Permissions and limits (1m)
Show the ACL policy: operators can read/run jobs; administrative actions return
403. Mention the documented limitation: this Rundeck build does not inject
`${option.*}` into inline scripts, so jobs are generated per target/release, and
the operator account login via `realm.properties` was blocked in the final test
(documented in `docs/security.md`).

## 7. Wrap-up (30s)
Summarize the loop, the health gate, idempotence, and the evidence in
`docs/resume.md`. Point to the repo for reproduction and cleanup.
