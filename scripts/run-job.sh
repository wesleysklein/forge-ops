#!/usr/bin/env bash
# The only operational entry point used by the approved Rundeck jobs.
set -euo pipefail
ACTION="${1:-}"
TARGET="${2:-}"
RELEASE="${3:-}"
REPO="${FORGE_REPO:-$(cd "$(dirname "$0")/.." && pwd)}"
INVENTORY="${FORGE_INVENTORY:-$REPO/ansible/inventories/local/hosts.yml}"
export ANSIBLE_CONFIG="$REPO/ansible.cfg"
export ANSIBLE_ROLES_PATH="$REPO/ansible/roles"

fail() { echo "FORGE: $*" >&2; exit 2; }
case "$ACTION" in
  deploy|rollback) [[ $# -eq 3 ]] || fail 'deploy/rollback require exactly a target and release' ;;
  health|diagnose|restart) [[ $# -eq 2 ]] || fail 'health/diagnose/restart require exactly one target' ;;
  *) fail 'Usage: run-job.sh {deploy|rollback|health|diagnose|restart} {forge-app1|forge-app2} [release]' ;;
esac
case "$TARGET" in forge-app1|forge-app2) ;; *) fail "Rejected target: $TARGET" ;; esac
[[ -f "$INVENTORY" ]] || fail "Missing inventory: $INVENTORY. Follow docs/setup.md."
EXTRA=()
if [[ "$ACTION" == deploy || "$ACTION" == rollback ]]; then
  [[ "$RELEASE" =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]] || fail 'Release must be a numeric x.y.z identifier'
  python3 - "$REPO" "$RELEASE" "$ACTION" <<'PY'
import json
import pathlib
import sys
root, version, action = sys.argv[1:]
try:
    manifest = json.loads((pathlib.Path(root) / 'releases' / version / 'release.json').read_text())
    if manifest.get('version') != version:
        raise ValueError('release manifest version does not match')
    if action == 'rollback' and manifest.get('fault'):
        raise ValueError('cannot roll back to a deliberately faulty release')
except (OSError, ValueError, AttributeError) as exc:
    sys.exit('FORGE: invalid release: ' + str(exc))
PY
  EXTRA=(-e "forge_version=$RELEASE")
fi
# --host may return success for an unknown host; inspect actual group membership.
ansible-inventory -i "$INVENTORY" --list | python3 -c '
import json, sys
try:
    inventory = json.load(sys.stdin)
    hosts = inventory.get("forge_app", {}).get("hosts", [])
    if sys.argv[1] not in hosts:
        sys.exit("FORGE: target is not in the forge_app inventory group")
except (ValueError, AttributeError):
    sys.exit("FORGE: invalid inventory output")
' "$TARGET"
LIMIT="$TARGET"
[[ "$ACTION" != rollback ]] || LIMIT="localhost,$TARGET"
printf 'FORGE %s: target=%s release=%s\n' "$ACTION" "$TARGET" "${RELEASE:-n/a}"
if [[ "$ACTION" == deploy || "$ACTION" == rollback ]]; then
  exec ansible-playbook "$REPO/ansible/playbooks/$ACTION.yml" -i "$INVENTORY" -l "$LIMIT" "${EXTRA[@]}"
else
  exec ansible-playbook "$REPO/ansible/playbooks/$ACTION.yml" -i "$INVENTORY" -l "$LIMIT"
fi
