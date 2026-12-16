#!/usr/bin/env bash
# Import all FORGE Rundeck job definitions.
# Credentials come from the environment; never commit them.
set -euo pipefail

RUNDECK_URL="${RUNDECK_URL:-http://localhost:4440}"
RUNDECK_USER="${RUNDECK_USER:-admin}"
RUNDECK_PASSWORD="${RUNDECK_PASSWORD:-}"
JOBS_DIR="${JOBS_DIR:-$(cd "$(dirname "$0")/.." && pwd)/rundeck/jobs}"

if [[ -z "$RUNDECK_PASSWORD" ]]; then
  echo "Set RUNDECK_PASSWORD (or use a token/session) before importing." >&2
  exit 2
fi

JAR="$(mktemp)"
trap 'rm -f "$JAR"' EXIT

curl -sk -c "$JAR" "$RUNDECK_URL/" -o /dev/null
curl -sk -b "$JAR" -c "$JAR" -L -o /dev/null \
  -X POST "$RUNDECK_URL/j_security_check" \
  --data "j_username=$RUNDECK_USER&j_password=$RUNDECK_PASSWORD"

ok=0
fail=0
for f in "$JOBS_DIR"/*.yaml; do
  result="$(curl -sk -b "$JAR" -X POST "$RUNDECK_URL/api/61/project/forge-ops/jobs/import" \
    -H "Content-Type: application/yaml" --data-binary @"$f")"
  succeeded="$(printf '%s' "$result" | jq -r '.succeeded | length' 2>/dev/null || echo 0)"
  failed="$(printf '%s' "$result" | jq -r '.failed | length' 2>/dev/null || echo 0)"
  printf '%-45s ok=%s failed=%s\n' "$(basename "$f")" "$succeeded" "$failed"
  ok=$((ok + succeeded))
  fail=$((fail + failed))
done

echo "Imported $ok job(s), $fail failure(s)."
[[ "$fail" -eq 0 ]]
