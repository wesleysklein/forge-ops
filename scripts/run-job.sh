#!/usr/bin/env bash
# Run a FORGE operations action against one approved lab target.
#
# Used by Rundeck jobs and by operators automating the same actions.
# Keeps input validation and the Ansible invocation in one place.
set -euo pipefail

ACTION="${1:-}"
TARGET="${2:-}"
RELEASE="${3:-}"
REPO="${FORGE_REPO:-/opt/forge-ops}"
INVENTORY="$REPO/ansible/inventories/lab/hosts.yml"
APPROVED_TARGETS="forge-app1 forge-app2"

export ANSIBLE_CONFIG="$REPO/ansible.cfg"
export ANSIBLE_ROLES_PATH="$REPO/ansible/roles"
export ANSIBLE_HOST_KEY_CHECKING=False

usage() {
  cat >&2 <<EOF
Usage: $0 <action> <target> [release]

Actions:
  deploy     <target> <release>
  rollback   <target> <release>
  health     <target>
  diagnose   <target>
  restart    <target>

Approved targets: $APPROVED_TARGETS
EOF
}

validate_target() {
  case " $APPROVED_TARGETS " in
    *" $1 "*) return 0 ;;
    *) echo "Rejected target '$1'. Approved targets: $APPROVED_TARGETS" >&2; exit 2 ;;
  esac
}

validate_release() {
  local release="$1"
  if [[ ! -f "$REPO/releases/$release/release.json" ]]; then
    echo "Rejected release '$release'. Expected $REPO/releases/$release/release.json" >&2
    exit 2
  fi
  local declared
  declared="$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["version"])' "$REPO/releases/$release/release.json" 2>/dev/null || true)"
  if [[ "$declared" != "$release" ]]; then
    echo "Release manifest mismatch for '$release': release.json declares '${declared}'" >&2
    exit 2
  fi
}

validate_inventory_target() {
  if ! ansible-inventory -i "$INVENTORY" --host "$1" >/dev/null 2>&1; then
    echo "Target '$1' is not present in inventory $INVENTORY" >&2
    exit 2
  fi
}

case "$ACTION" in
  deploy|rollback) PLAYBOOK="$ACTION.yml"; EXTRA=(-e "forge_version=$RELEASE") ;;
  health|diagnose|restart) PLAYBOOK="$ACTION.yml"; EXTRA=() ;;
  ""|-h|--help|help) usage; exit 2 ;;
  *) echo "Unknown action '$ACTION'" >&2; usage; exit 2 ;;
esac

validate_target "$TARGET"
validate_inventory_target "$TARGET"

if [[ "$ACTION" == "deploy" || "$ACTION" == "rollback" ]]; then
  if [[ -z "$RELEASE" ]]; then
    echo "Action '$ACTION' requires a release argument" >&2
    exit 2
  fi
  validate_release "$RELEASE"
fi

if [[ "$ACTION" == "rollback" ]]; then
  LIMIT="localhost,$TARGET"
else
  LIMIT="$TARGET"
fi

echo "== FORGE $ACTION: target=$TARGET release=${RELEASE:-n/a} =="
exec ansible-playbook "$REPO/ansible/playbooks/$PLAYBOOK" -i "$INVENTORY" -l "$LIMIT" "${EXTRA[@]}"