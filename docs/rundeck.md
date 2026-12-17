# Rundeck accounts, permissions, and jobs

Use a dedicated lab installation. These steps target the Ubuntu/Debian Rundeck
6.x package; do not overwrite an organization's existing authentication setup.
This repository supplies the policy and procedure; live results belong in
[validation.md](validation.md).

## Configure authentication before exposing the UI

1. Keep Rundeck stopped while editing its configuration.
2. In `/etc/rundeck/rundeck-config.properties`, set
   `grails.serverURL=http://localhost:4440` and `server.address=127.0.0.1`.
   Set `rundeck.security.requiredRole=user` if a required role is configured;
   both example accounts include `user`. Remove a conflicting admin-only value.
3. Use `rundeck/jaas-loginmodule.conf.example` as the content of
   `/etc/rundeck/jaas-loginmodule.conf`. Confirm the package's startup settings
   select `RDpropertyfilelogin` and this file. The module name changed in 6.x;
   do not copy a pre-6.x Jetty module class.
4. Start Rundeck, but keep it loopback-only. Use its default admin account only
   for the initial configuration. Access it through a loopback tunnel; do not
   publish port 4440 to your network.
5. Use **System menu → Password Utility** to generate separate BCRYPT hashes
   for a new admin password and an operator password. Use the supported `$2a$`
   revision. Put the hashes into `/etc/rundeck/realm.properties`, following
   `rundeck/realm.properties.example`. Replace the default account file with
   these two lab accounts; do not leave default passwords active.
6. Install `rundeck/acl/forge-operators.aclpolicy` into `/etc/rundeck/` and keep
   the package's administrator policy. Set config file owner/group to
   `root:rundeck` and mode `0640`. Never commit the real realm file or hashes.
7. Restart with `sudo systemctl restart rundeckd`. Log in as the new admin,
   then use a separate private browser window to verify operator login.

For a Lima host, obtain the control VM's SSH connection details with
`limactl show-ssh forge-control`. Use those SSH options to establish
`-N -L 127.0.0.1:4440:127.0.0.1:4440`, or use Lima's existing loopback port
forward if available. Verify it with `limactl list` and the browser.
On the control VM, `ss -ltn` must show the Rundeck listener on `127.0.0.1:4440`,
not `0.0.0.0:4440`. If binding did not take effect, stop the service and resolve
its startup configuration before proceeding.

Authentication reference:
<https://docs.rundeck.com/docs/administration/security/authentication.html>

## Create the project and import jobs

As admin, create a project named **forge-ops**. Jobs execute local scripts on the
control VM; they use Ansible for remote application-server operations. Verify
`sudo -u rundeck /opt/forge-ops/scripts/run-job.sh health forge-app1` works first.

Create an admin API token from the user's profile. In a Bash session on the
control VM (or through its loopback tunnel with this repository available):

```bash
read -rsp 'Admin API token: ' RUNDECK_TOKEN; echo
export RUNDECK_TOKEN
export RUNDECK_URL=http://127.0.0.1:4440
./scripts/rundeck-import.sh
unset RUNDECK_TOKEN
```

Tokens are never command-line arguments or printed by the client. HTTPS is
required except for loopback HTTP; certificates are verified. Imports use
`dupeOption=update` so re-importing updates matching jobs. Authentication failures,
non-JSON responses, skipped jobs, empty results, or import errors fail the command.
An interruption may leave a partially imported set; correct the issue and re-run.

There are twelve jobs: per host, two deploys, health, diagnose, restart, and
rollback to `1.1.0`. The deliberately faulty release is never a rollback option.
Jobs have fixed targets and releases; this is a deliberate way to constrain the
operator interface, not a claim that Rundeck lacks parameterized jobs.

## Verify authorization, not just authentication

The operator must belong to `forge-operators` and `user`, **not `admin`**. Inspect
all installed policies: unrelated broad grants can undermine intended isolation.
Create an operator-scoped API token as an administrator for the operator identity,
with the `user,forge-operators` roles and a short expiration. Do not give it admin
roles. Rundeck's API token creation endpoint is documented in the API reference.

```bash
read -rsp 'Admin token: ' RUNDECK_ADMIN_TOKEN; echo
read -rsp 'Operator token: ' RUNDECK_OPERATOR_TOKEN; echo
export RUNDECK_ADMIN_TOKEN RUNDECK_OPERATOR_TOKEN
python3 scripts/rundeck_api.py verify-acl
unset RUNDECK_ADMIN_TOKEN RUNDECK_OPERATOR_TOKEN
```

The check confirms two identities, checks the operator role, runs the app1 health
job to completion, then requires HTTP 403 for re-importing a job and updating
project settings. Those denied requests submit unchanged content so an unexpected
permission grant will fail the check without intentionally changing settings.
A 401 or redirect is an authentication problem, **not** proof of correct ACLs.
A failed permission test may still add an audit entry or job revision.

Also verify in a separate browser session:

| Operation | Operator | Admin |
|---|---|---|
| Log in and see FORGE | Allowed | Allowed |
| Run each approved job type; inspect results | Allowed | Allowed |
| Create/edit/delete jobs | Denied | Allowed |
| Execute arbitrary ad-hoc commands | Denied | Allowed |
| Change project configuration or policies | Denied | Allowed |

Use disposable jobs to test deletion; never delete the operational jobs merely
to test permissions. This manual matrix covers more than the automated API check.
Do not call the permission implementation verified until both have passed.

Authorization and API references:
- <https://docs.rundeck.com/docs/administration/security/authorization.html>
- <https://docs.rundeck.com/docs/api/>
