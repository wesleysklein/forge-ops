# Validation status

Publication preparation: **2026-12-16**. This distinguishes locally executed
checks from previously reported results and from live tests still required.

## Checks run on this revision

| Check | Outcome | Scope |
|---|---|---|
| `python3 -m unittest discover -s tests/unit -v` | 19 passed | Wrapper execution with fake Ansible tools; API parsing/error behavior and ACL-check logic with mocked API responses |
| Bash syntax | Passed | All shell scripts, including diagnostics |
| YAML syntax parsing | 29 files parsed | Ruby Psych parser; includes jobs, ACL, workflow, playbooks and roles; not Ansible/Rundeck semantic validation |
| Python compilation | Passed | Scripts, tests and both application releases |
| Diff whitespace checks | Passed | Publication changes |

The unit tests cover rejected arguments/releases/targets, real inventory
membership, propagation of failed commands, token transport restrictions,
redirect rejection, import failures, and verification that an operator job
actually succeeds before checking denials. Mock responses are not live ACL proof.

## Live verification in this environment (2026-12-16)

The lab control VM has Ansible and the app test stack, so these checks were
re-run against the existing Ubuntu 26.10 lab (app1 192.168.105.3, app2
192.168.105.4), not a fresh 24.04 bootstrap.

| Check | Observed result |
|---|---|
| `python3 -m unittest discover -s tests/unit -v` | 19 passed |
| Full `pytest tests -q` | 29 passed (10 application + 19 operational) |
| `bash scripts/check.sh` | Passed: all YAML parses, all playbooks syntax-check |
| Deploy 1.1.0 via `run-job.sh` as `rundeck` with the generated `local` inventory | Health gate passes; repeat run `changed=0` |
| Deploy 2.0.0 to app1 and app2 | Exit 2; health gate fails with the faulty body |
| Rollback to 1.1.0 | Exit 0; service healthy |
| Rollback to 2.0.0 | Refused before remote deployment (exit 1) |
| Stop app1, diagnose/restart/health | All exit 0; restart restores service |
| Unreachable inventory | Exit 4 with the unreachable host reported |
| Rundeck project after re-import | 12 jobs; health app2 succeeds, deploy 2.0.0 fails, rollback 1.1.0 succeeds |
| New ACL policy installed + Rundeck restarted | Admin health job succeeds (exec 77); service healthy |
| App user file access and systemd protections | `forge` can read release code, cannot write `/opt/forge`, `releases`, or `venvs`; `NoNewPrivileges=yes`, `ProtectSystem=strict`, `ProtectHome=yes` |

The runtime setup used for these runs: `forge-deploy` SSH accounts with the
Rundeck key and passwordless sudo on both apps, `ansible/inventories/local/`
generated from `lab/` with the real addresses, and `/opt/forge-ops` owned
`root:rundeck` with group read/execute and no group write.

## Checks still blocked

- Fresh Ubuntu 24.04 VM bootstrap from the documented guide (this lab is the
  existing 26.10 VMs, already configured).
- GitHub Actions: the workflow is supplied but has not run on GitHub yet.
- Actual operator browser login and the token-based `verify-acl` deny matrix:
  the operator account still redirects to `/user/error`, so there is no valid
  operator identity to test with. The ACL policy is installed and YAML-valid,
  and admin execution passes, but the operator allow/deny matrix is unproven.
- Full ACL manual matrix in `docs/rundeck.md` (same reason: no working operator
  session).

The previous README reported 10 application tests and several successful lab
operations, but no captured evidence was available in the repository and operator
browser login was blocked. Those statements are historical reports, not validation
of this revision. The new test suite adds 19 operational tests to the original 10.

## Symlink correction — 2026-12-17

All three recursive permission tasks now explicitly set `follow: false`, so they
do not apply deployment permissions to the targets of symbolic links, including
the system interpreter linked from a Python virtual environment.

`tests/test_symlink_permissions.py` adds three unprivileged Ansible integration
cases, one for each production permission task. They check external files and
directories retain their modes, ownership, and content; links remain intact;
managed files receive the intended permissions; and a second run is idempotent.
The existing CI pytest step includes these tests. Run the full suite after
installing both requirements files. These new integration cases have not been
executed in the preparation session because Ansible/PyYAML are unavailable.

This correction does not repair a VM already affected by a prior deployment.
Before reusing an existing lab VM, inspect the owner/group and mode of the resolved
`/usr/bin/python3` target against a clean VM of the same distribution/package
version. If affected, rebuild the disposable app VMs and repeat the deployment
checks; do not blindly change permissions on a system interpreter.

## Full validation procedure

Use fresh dedicated VMs and the documented setup. Record commit ID, OS/Python/
Ansible/Rundeck versions, commands, exit status, and relevant redacted output.
Store raw local output in ignored `.local/evidence/`, then publish only reviewed,
redacted evidence you intend to share.

| Exercise | Required result |
|---|---|
| Full pytest and `bash scripts/check.sh` | All tests pass; every playbook parses |
| Fresh setup using only the guide/repository | Both servers reachable without undocumented configuration |
| Deploy 1.1.0 to both | HTTP 200, running version 1.1.0 |
| Repeat immediately | No unnecessary changes (`changed=0`) |
| Stop app1 at its console | Health job fails; diagnose shows stopped service |
| Restart app1 | Service running and healthy |
| Deploy 2.0.0 | Nonzero exit and failed Rundeck job; actionable recovery message |
| Roll back to 1.1.0 | HTTP 200 and version 1.1.0 |
| Attempt rollback to 2.0.0 | Refused before remote deployment |
| Unreachable inventory | Nonzero exit and useful failure |
| Service-user file access | `forge` can read its release, cannot replace code/current/venv |
| Admin and operator browser logins | Both succeed as distinct identities |
| `rundeck_api.py verify-acl` | Successful operator health execution, denied job import/settings changes |
| Manual permission matrix in rundeck.md | Every allowed and denied operation matches its role |

For the file access check, at an app VM console run:

```bash
sudo -u forge test -r /opt/forge/current/forge_app/app.py
sudo -u forge test ! -w /opt/forge
sudo -u forge test ! -w /opt/forge/releases
sudo -u forge test ! -w /opt/forge/venvs
```

These should all exit zero. Also inspect active systemd protections with
`systemctl show forge-app -p User -p NoNewPrivileges -p ProtectSystem -p ProtectHome`.

Only replace pending entries with passed results after observing them. Publishing
as an explicitly scoped portfolio lab is different from declaring the complete
lab verified. Do not use the latter claim until the full matrix passes.
