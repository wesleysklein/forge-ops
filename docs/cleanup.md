# Cleanup (lab resources only)

Stop and delete the three Lima VMs:
```bash
limactl stop forge-control forge-app1 forge-app2
limactl delete -f forge-control forge-app1 forge-app2
```

Remove the lab copy on the control VM and Rundeck lab data (optional; destroys
jobs/users/executions):
```bash
limactl shell forge-control -- sudo rm -rf /opt/forge-ops
limactl shell forge-control -- sudo systemctl disable --now rundeckd
limactl shell forge-control -- sudo rm -rf /var/lib/rundeck /var/log/rundeck
limactl shell forge-control -- sudo rm -f /root/forge-operator.pass
```

Remove the port-forward/SSH helper if you started one, and any lab temp files.
Do **not** delete the host repository, your SSH key, or unrelated user data.
To keep the repo but reset the lab VMs, just stop/delete the VMs and re-run the
bootstrap; the repo remains the source of truth.

## Verify cleanup
```bash
limactl list        # the three lab VMs should be gone
```
