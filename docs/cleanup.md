# Cleanup

For the Lima setup, the simplest cleanup is deleting only the three named lab VMs.
This destroys their applications, Rundeck data, credentials, and execution history.
Export any redacted evidence you want to keep before deletion.

```bash
limactl stop forge-control forge-app1 forge-app2
limactl delete -f forge-control forge-app1 forge-app2
limactl list
```

Confirm only those lab instances were removed. Do not run in-VM cleanup commands
after deleting the VMs. Stop any manually started SSH tunnel separately.

For another hypervisor, delete the corresponding dedicated lab VMs through that
hypervisor. Do not remove packages or data from a shared server using these notes.
The host repository remains. Delete its ignored local inventory/evidence only if
you no longer need it, and revoke lab API tokens on any Rundeck instance you kept.
