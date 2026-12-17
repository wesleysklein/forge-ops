#!/usr/bin/env bash
# Print a read-only FORGE diagnostic bundle to stdout.
set -uo pipefail
umask 077
HEALTH_FILE=$(mktemp)
trap 'rm -f "$HEALTH_FILE"' EXIT

echo "===== FORGE diagnostics ====="
date -u +"timestamp_utc=%Y-%m-%dT%H:%M:%SZ"
hostname
uname -a

echo
echo "----- release -----"
if [ -L /opt/forge/current ]; then
  echo "current_symlink=$(readlink -f /opt/forge/current)"
else
  echo "current_symlink=MISSING"
fi
cat /opt/forge/current/release.json 2>/dev/null || echo "release_json=UNAVAILABLE"

echo
echo "----- service -----"
echo "service_active=$(systemctl is-active forge-app 2>/dev/null || true)"
systemctl status forge-app --no-pager -l || true

echo
echo "----- health -----"
HEALTH_CODE=$(curl -s -o "$HEALTH_FILE" -w '%{http_code}' --max-time 5 http://127.0.0.1:8000/healthz 2>/dev/null || true)
echo "health_http=${HEALTH_CODE:-000}"
cat "$HEALTH_FILE" 2>/dev/null || true
echo

echo
echo "----- recent logs -----"
journalctl -u forge-app -n 80 --no-pager || true

echo
echo "----- error-level logs -----"
journalctl -u forge-app -p err -n 30 --no-pager || true

echo
echo "----- resources -----"
df -h /
free -m

echo
echo "===== end diagnostics ====="
