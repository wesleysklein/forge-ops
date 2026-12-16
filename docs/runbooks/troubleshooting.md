# Troubleshooting

## Fast checks
```bash
limactl list
ansible-playbook ansible/playbooks/health.yml
ssh -i ~/.ssh/forge_ops_lab wesleyswann@192.168.105.4 'systemctl status forge-app --no-pager'
curl -s http://forge-app2:8000/healthz
```

## Health 503 with `fault:health`
This is the deliberate faulty release 2.0.0. Roll back to 1.1.0
(`recovery.md`). If 1.1.0 also returns 503, check the service logs and the release
symlink.

## Permission denied (publickey)
- Confirm the key path in `ansible/inventories/lab/group_vars/all.yml`
  (`ansible_ssh_private_key_file`).
- On the control VM, the key must be readable by the user running Ansible
  (`~/.ssh/forge_ops_lab`, mode 600). For Rundeck, the key must be under
  `/var/lib/rundeck/.ssh/` and readable by the `rundeck` user.
- If a VM was rebuilt, its host key may have changed: remove the stale entry from
  `known_hosts` (or use `ANSIBLE_HOST_KEY_CHECKING=False` in a lab only) and
  confirm the new host key with the VM console.
- `forge-app2` was initially unreachable after a rebuild; re-installing the key
  and clearing the stale known-hosts entry resolved it.

## Missing role `forge_common`
The playbook runs from `/opt/forge-ops`; set `ANSIBLE_ROLES_PATH` to
`/opt/forge-ops/ansible/roles` (the wrapper does this) or run with the repo's
`ansible.cfg`. Running from the wrong cwd can hide `roles_path`.

## Rundeck job fails immediately with `$1: unbound variable` or bad substitution
This Rundeck 6.4 environment does not substitute `${option.*}` into inline script
steps and did not pass arguments from the `arguments` field in testing. The repo
therefore ships per-target/per-release jobs with the values baked into the
script. Operators select the job; validation still happens in `run-job.sh` and
the Ansible health gate.

## Rundeck 503 / restarts / OOM
The control VM is 2 GB. Rundeck's JVM plus Ansible runs can exhaust it; the
kernel killed the JVM and Rundeck restarted. Reduce the Rundeck heap
(`-Xmx512m`), avoid concurrent heavy jobs, or give the control VM more memory.
Jobs and project definitions persist in Rundeck's database; executions may need
re-running after a restart.

## Job import says skipped/failed
Check the YAML is a list of job maps, each with a unique `name`, and that the
import target project exists. `scripts/rundeck-import.sh` reports per-file counts.

## Ansible unreachable host
Use `hosts-unreachable.yml` (192.0.2.1, short timeout) to observe the failure
path without affecting the lab. Expect a non-zero exit and unreachable-host
output.
