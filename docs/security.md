# Security choices and limitations

## Choices
- Dedicated unprivileged service user; root-owned release directories; the app
  does not run as root.
- Releases are versioned directories with a `current` symlink; the previous
  release is retained for rollback.
- Deploy health gate: a release is not considered successful until `/healthz`
  returns 200; failures exit non-zero with a rollback hint.
- Least privilege in Rundeck: the ACL policy grants operators job read/run and
  execution/node read only; job create/update/delete and project administration
  are denied (verified HTTP 403).
- Secrets stay out of Git: SSH keys, Rundeck credentials, and the operator
  password are stored outside the repository (`~/.ssh/forge_ops_lab`,
  `/root/forge-operator.pass`, Rundeck config). Example configs are safe to commit.
- The lab is isolated (Lima VMs, private network); fault demonstrations are
  confined to the lab.

## Limitations / blocked items (honest status)
- Rundeck 6.4 in this environment does not substitute `${option.*}` into inline
  script steps and did not pass `arguments` values in testing. The repo ships
  per-target/per-release jobs with values baked into the script; this is a
  compatibility workaround, not a limitation of the Ansible automation.
- The operator account created in `/etc/rundeck/realm.properties` redirected to
  `/user/error` during the final login test, so the positive operator-run check
  was blocked. The ACL denials (403 on job import and project settings) were
  verified. Use the Rundeck UI or a working user store for operator logins in a
  real deployment.
- The control VM is 2 GB; Rundeck + Ansible can trigger the kernel OOM killer
  and restart Rundeck. Reduce the Rundeck heap or increase control VM memory.
- The unreachable-host failure was verified with the dedicated inventory; it is
  not a production runbook.

## Secrets handling
- Never commit keys, passwords, tokens, or `/root/forge-operator.pass`.
- Supply Rundeck/SSH credentials through a password manager, environment, or
  vault; the import script reads `RUNDECK_URL`/`RUNDECK_USER`/`RUNDECK_PASSWORD`
  from the environment.
- Rotate lab credentials when the lab is destroyed.
