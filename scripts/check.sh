#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
export ANSIBLE_LOCAL_TEMP="${TMPDIR:-/tmp}/forge-ansible-${UID}"
mkdir -p "$ANSIBLE_LOCAL_TEMP"
chmod 700 "$ANSIBLE_LOCAL_TEMP"
for script in scripts/*.sh ansible/roles/forge_diag/files/*.sh; do bash -n "$script"; done
python3 - <<'PY'
from pathlib import Path
import yaml
for root in ('ansible', 'rundeck', '.github'):
    for path in Path(root).rglob('*'):
        if path.suffix in ('.yml', '.yaml', '.aclpolicy'):
            with path.open() as handle:
                list(yaml.safe_load_all(handle))
print('YAML parsed successfully')
PY
for playbook in ansible/playbooks/*.yml; do
  ansible-playbook -i ansible/inventories/lab/hosts.yml --syntax-check "$playbook"
done
