# Set up the Linux lab

Target: three Ubuntu 24.04 VMs with systemd: `forge-control`, `forge-app1`, and
`forge-app2`. Use a private network reachable from the control VM. Only the two
application VMs receive the deliberate failure demonstrations.

The steps below are a complete setup procedure, but this revision has not been
rebuilt on fresh VMs in the publication-preparation environment. Record your run
using [validation.md](validation.md). Internet access is required for packages.

## 1. Create VMs

For Apple Silicon macOS, install Lima and configure its shared network using the
[official networking guide](https://lima-vm.io/docs/config/network/). The shared
network helper requires host setup; do not assume `lima:shared` works on a fresh
Lima install. Another hypervisor or three existing Ubuntu VMs is also suitable.

Once `lima:shared` is configured, create fresh VMs (do not reuse unrelated ones):

```bash
limactl start --name forge-control --memory 3 --cpus 2 --disk 20 --vm-type vz --network lima:shared --tty=false template:ubuntu-24.04
limactl start --name forge-app1 --memory 1.5 --cpus 1 --disk 20 --vm-type vz --network lima:shared --tty=false template:ubuntu-24.04
limactl start --name forge-app2 --memory 1.5 --cpus 1 --disk 20 --vm-type vz --network lima:shared --tty=false template:ubuntu-24.04
```

These allocate 6 GiB of guest RAM. Leave enough memory for macOS; a 16 GiB host is
preferable. Use `limactl list` and `limactl shell forge-app1 -- ip -4 addr` (also
app2) to find each shared-network address. Do not use the guest's loopback or
per-VM user-network address for cross-VM SSH. Confirm Ubuntu 24.04 with
`cat /etc/os-release` inside each VM.

## 2. Put the repository on the control VM

Use Git to clone the published repository to a temporary directory inside the
control VM, or transfer the current source there. Before publication, this
host-side command copies only tracked source from your local checkout:

```bash
git archive HEAD | limactl shell forge-control -- sudo tar -x -C /opt/forge-ops
```

Create `/opt/forge-ops` first with
`limactl shell forge-control -- sudo mkdir -p /opt/forge-ops`. Commit your intended
changes locally before using `git archive HEAD`; uncommitted files are excluded.
Alternatively copy a reviewed source archive containing your working changes.

All remaining commands in this guide run **inside `forge-control`**, unless
marked as application-VM console commands. Become an administrator through
`limactl shell forge-control`, then use `sudo` where shown.

## 3. Install control tools and Rundeck

```bash
sudo apt-get update
sudo apt-get install -y openjdk-17-jre-headless python3-venv python3-pip curl ca-certificates openssh-client git
sudo install -d -m 0755 /etc/apt/keyrings
curl -fsSL https://packages.rundeck.com/pagerduty/rundeck/gpgkey | sudo tee /etc/apt/keyrings/rundeck.asc >/dev/null
printf '%s\n' 'deb [signed-by=/etc/apt/keyrings/rundeck.asc] https://packages.rundeck.com/pagerduty/rundeck/any/ any main' | sudo tee /etc/apt/sources.list.d/rundeck.list >/dev/null
sudo apt-get update
sudo apt-get install -y rundeck
sudo systemctl stop rundeckd
sudo python3 -m venv /opt/forge-tools
sudo /opt/forge-tools/bin/python -m pip install -r /opt/forge-ops/requirements-automation.txt
sudo ln -sfn /opt/forge-tools/bin/ansible-playbook /usr/local/bin/ansible-playbook
sudo ln -sfn /opt/forge-tools/bin/ansible-inventory /usr/local/bin/ansible-inventory
```

Check `dpkg-query -W rundeck` and record the exact version. The supplied JAAS
example targets **Rundeck 6.x**; if the package is another major version, stop
and use its corresponding authentication instructions. This lab uses the package
repository rather than vendoring a particular installer. See the official
[Debian installation guide](https://docs.rundeck.com/docs/administration/install/linux-deb.html)
and [signing keys](https://docs.rundeck.com/docs/administration/install/keys.html).
Configure accounts and loopback binding in [rundeck.md](rundeck.md) before starting
Rundeck or exposing its UI. Keep the packaged administrator ACL.

## 4. Create the deployment key

On the control VM:

```bash
sudo install -d -o rundeck -g rundeck -m 0700 /var/lib/rundeck/.ssh
sudo -u rundeck ssh-keygen -t ed25519 -N '' -f /var/lib/rundeck/.ssh/forge_ops_lab
sudo cat /var/lib/rundeck/.ssh/forge_ops_lab.pub
```

Do not regenerate an existing key without planning the authorized-key update.
This lab uses a dedicated passphrase-free automation key protected by filesystem
permissions. Its owner can administer both app VMs; keep the control VM private.

At **each application VM console**, create the deployment account:

```bash
sudo useradd --create-home --shell /bin/bash forge-deploy
sudo install -d -o forge-deploy -g forge-deploy -m 0700 /home/forge-deploy/.ssh
sudo -u forge-deploy tee /home/forge-deploy/.ssh/authorized_keys >/dev/null
```

Paste only the control VM's public key into `tee`, then press Ctrl+D. Finish:

```bash
sudo chmod 0600 /home/forge-deploy/.ssh/authorized_keys
printf '%s\n' 'forge-deploy ALL=(root) NOPASSWD: ALL' | sudo tee /etc/sudoers.d/forge-deploy >/dev/null
sudo chmod 0440 /etc/sudoers.d/forge-deploy
sudo visudo -cf /etc/sudoers.d/forge-deploy
sudo cat /etc/ssh/ssh_host_ed25519_key.pub
```

Unrestricted become is an explicit **lab-only administrative trust boundary**:
Ansible must manage packages, users, and systemd. It is not least-privilege OS
administration. The application runs separately as `forge`, without sudo access.

## 5. Pin host keys and configure inventory

On the control VM, create `/var/lib/rundeck/.ssh/known_hosts` with two lines.
Each line is the corresponding app VM IP followed by the complete public host
key copied from its trusted console, for example:

```text
APP1_IP ssh-ed25519 APP1_PUBLIC_HOST_KEY
APP2_IP ssh-ed25519 APP2_PUBLIC_HOST_KEY
```

Do not use these placeholders literally. Preserve the verified keys; do not
silence host-key mismatches. Set ownership to `rundeck:rundeck` and mode `0600`.

```bash
cd /opt/forge-ops
sudo mkdir -p ansible/inventories/local
sudo cp -R ansible/inventories/lab/. ansible/inventories/local/
sudoedit ansible/inventories/local/hosts.yml
```

Replace `192.0.2.10` and `192.0.2.11` with the app addresses. The defaults use the
`forge-deploy` SSH user and `/var/lib/rundeck/.ssh/forge_ops_lab`. Adjust local
`group_vars/all.yml` only if your setup differs. Local inventory is gitignored.

```bash
sudo chown -R root:rundeck /opt/forge-ops
sudo chmod -R g+rX,o-rwx /opt/forge-ops
sudo chmod -R g-w /opt/forge-ops
sudo -u rundeck ssh -i /var/lib/rundeck/.ssh/forge_ops_lab forge-deploy@APP1_IP 'sudo -n true'
sudo -u rundeck ssh -i /var/lib/rundeck/.ssh/forge_ops_lab forge-deploy@APP2_IP 'sudo -n true'
```

Replace `APP1_IP`/`APP2_IP` in those commands. Root ownership of the source and
inventory prevents the Rundeck service from modifying the playbooks it executes.
Do not make the source tree writable by operators or the `rundeck` account.

## 6. Deploy and connect the job UI

```bash
cd /opt/forge-ops
sudo -u rundeck ./scripts/run-job.sh deploy forge-app1 1.1.0
sudo -u rundeck ./scripts/run-job.sh deploy forge-app2 1.1.0
sudo -u rundeck ./scripts/run-job.sh health forge-app1
sudo -u rundeck ./scripts/run-job.sh health forge-app2
```

Finish the [Rundeck setup](rundeck.md), import the twelve jobs, and run the
[validation matrix](validation.md). Record package versions, results, and any
failures. A successful API import alone does not prove job execution or login.
