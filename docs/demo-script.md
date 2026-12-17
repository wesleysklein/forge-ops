# Portfolio demonstration

Record only after the live validation matrix passes. Target 6–8 minutes. Hide
password/token entry and private configuration. Show actual outcomes, including
errors; do not claim an expected result happened without checking it.

1. **Explain the system.** Show the architecture and two app VMs. On the control
   VM, open `/opt/forge-ops`; show release manifests for 1.1.0 and faulty 2.0.0.
2. **Deploy.** As `rundeck`, run the deploy wrapper on both hosts with 1.1.0. Show
   health/version output and repeat deployment to demonstrate idempotence.
3. **Break and diagnose.** Deploy 2.0.0 to app1, show the nonzero exit and Rundeck
   failed execution, then collect diagnostics. Explain that the bad release is
   still active until explicit rollback; this is not automatic recovery.
4. **Recover.** Roll back app1 to 1.1.0. Show both health and version. At the app1
   console, stop the service; demonstrate health failure followed by the restart
   job and successful health check.
5. **Prove permissions.** Use a private browser session as operator. Run an approved
   health job and show its execution log. Demonstrate denied administration, then
   show the automated ACL check output and the manually completed permission matrix.
6. **Explain a design choice.** Discuss the shared wrapper/playbooks, version gate,
   or why operators cannot edit job scripts. Mention the deployment account's broad
   lab sudo privileges and the absence of automatic rollback.
7. **Show evidence.** Open CI results and `docs/validation.md`. Distinguish isolated
   regression tests from actual VM and Rundeck results.

Use the exact commands in [deployment](runbooks/deploy.md) and
[recovery](runbooks/recovery.md), plus the [Rundeck guide](rundeck.md).
