# Security choices and limitations

## Boundaries

FORGE is a private lab. It does not claim production hardening, STIG/NIST
compliance, classified-environment experience, or air-gap operation.

- The `forge` application account is unprivileged and has no login shell.
- `/opt/forge`, release directories, and virtual environments are root-owned,
  readable by the service group, and not group-writable.
- systemd uses `NoNewPrivileges`, `PrivateTmp`, `ProtectSystem=strict`,
  `ProtectHome`, and a restrictive umask; only the log directory is explicitly
  writable. Verify these controls on the target Linux version.
- The separate `forge-deploy` SSH account has passwordless sudo inside the two
  disposable app VMs. This is broad administrative access, not fine-grained sudo.
- Rundeck controls that deployment key. Control-VM administrators and anyone able
  to edit executable job content effectively hold deployment privileges.
- Keep source/inventory root-owned and read-only to `rundeck`; operators must not
  have shell access to that account or write access to executable content.
- The supplied operator ACL grants only approved job execution and result access.
  Actual permissions depend on every installed policy and the authenticated roles.

## Credentials and transport

Host-key checking is enabled. Pin app-server public host keys from trusted VM
consoles. Store the lab SSH private key outside Git with owner-only access.

Keep Rundeck on loopback and access it through an SSH tunnel. For any remote
non-loopback API endpoint, use HTTPS. The client verifies certificates, rejects
redirects, and reads tokens from environment variables without logging them.
Use distinct admin and operator accounts with BCRYPT password hashes. Neither
passwords nor real hashes belong in the repository. Environment variables can
still be inspected by sufficiently privileged local users.

The repository ignores local inventories, local evidence, common key files, and
realm files. Ignore rules do not remove secrets already committed. Review changes
and history before publishing; rotate any exposed credentials.

## Recovery semantics

A failed deployment exits nonzero but can leave the unhealthy version active.
Rollback is explicit redeployment. Directory retention is manual; the `previous`
link may point to an unhealthy release and is not a known-good registry.
Rollback accepts only manifests without deliberate faults, but that does not
prove an arbitrary release is healthy. The health/version gate checks afterward.

## Verification limits

See [validation](validation.md). Unit tests of client logic do not prove that
Rundeck enforces a policy. A denied API request without a successful authenticated
operator action is insufficient evidence. API tokens also do not establish that
browser login works. Both checks have documented procedures.

The package bootstrap and full VM loop must be rerun after these changes before
claiming the revised lab has been verified end to end. No production load,
high availability, dependency vulnerability audit, or penetration test is claimed.
