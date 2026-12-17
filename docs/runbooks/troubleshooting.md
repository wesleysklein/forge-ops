# Troubleshooting

## No inventory / no matching host
Create `ansible/inventories/local/` using [setup](../setup.md). The checked-in
inventory deliberately uses example addresses. The wrapper fails if the selected
host is not an actual member of `forge_app`; a successful inventory command alone
is insufficient evidence of host membership.

## SSH permission denied
Check the control VM's `/var/lib/rundeck/.ssh/forge_ops_lab` is mode 0600, owned by
`rundeck`, and its public key is installed for `forge-deploy` on both app VMs.
Test SSH as `rundeck`, not as your personal administrator account. Verify
`sudo -n true` works for the lab deployment account.

## Host key changed
Compare the new key against the trusted VM console. After verifying a deliberate
VM rebuild, replace only that host's known_hosts entry. Keep host-key checking
on; a stale key must not be worked around by disabling verification.

## Missing role / playbook / Python tool
The source must be in `/opt/forge-ops` on the control VM. Rundeck runs as its own
service user. Confirm it can read the repository and execute
`/usr/local/bin/ansible-playbook`. The wrapper sets absolute roles/config paths.
The Python application uses its own per-release virtual environment.

## Health 503 or wrong version
Use `run-job.sh diagnose forge-app1` as the `rundeck` account. A 503 from 2.0.0 is
the intentional fault. Restore 1.1.0 using the rollback job. For a version mismatch,
inspect the unit, current symlink, and process logs; a stale process must not pass
the deployment gate.

## Service cannot read release files
At the app VM console, inspect `namei -l /opt/forge/current/forge_app/app.py` and
`systemctl cat forge-app`. The service user `forge` needs group read/execute on
its release and virtual environment, but must not be able to replace them.
Re-run the healthy deployment to restore intended ownership and modes. Do not
solve this by running the application as root or making directories world-writable.

## Rundeck login rejected
Inspect `journalctl -u rundeckd` and `/var/log/rundeck/service.log` locally. Verify
JAAS module, realm file location, file permissions, BCRYPT compatibility, and
`rundeck.security.requiredRole`. Restart after changing the realm. The 6.x JAAS
class differs from older Jetty examples. Never paste credentials into an issue.

## API import rejected
The client requires an API token, JSON responses, and exactly one successful
import per file. Check project existence, token identity/roles, and expiration.
Use the loopback tunnel or HTTPS. HTML login pages and 401 responses are failures,
not zero-job successes. A failed import can leave a partial set; re-import updates
matching job definitions after the cause is fixed.

## Rundeck OOM / restarts
Inspect kernel logs for OOM kills. Increase the control VM's memory or reduce its
JVM heap using the package's documented runtime options; avoid simultaneous heavy
jobs. The old 2 GiB configuration ran into memory pressure. The setup example now
allocates 3 GiB, but actual requirements depend on concurrency and JVM settings.

## Authorization check fails
Confirm the operator is a different user with `forge-operators`, without `admin`.
A 401 proves authentication failed, not that the ACL is correct. The automated
check requires a successful operator health job before testing 403 denials.
Inspect all system/project policies for competing grants. Browser authentication
and the full permission matrix must be checked separately.
