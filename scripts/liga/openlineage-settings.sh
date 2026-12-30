#!/usr/bin/env bash
# Show or change the OpenLineage settings of an OpenMetadata server (system setting `openLineageSettings`).
# There is no UI page for them. PUT replaces the whole setting, so this script reads the current value,
# merges the change into it, and writes the result back.
#
#   OM_URL     OpenMetadata base URL (default http://localhost:8585)
#   OM_TOKEN   admin JWT or personal access token (required; never printed, passed to curl on stdin)
#
# Usage: scripts/liga/openlineage-settings.sh [--dry-run] <command>
#   show                         print the current setting
#   set KEY=VALUE [KEY=VALUE...] change keys; VALUE is JSON when it parses (true, ["COMPLETE"]), else a string
#   map NAMESPACE=SERVICE        add a namespaceToServiceMapping entry
#   unmap NAMESPACE              remove a namespaceToServiceMapping entry
#   ldp [SERVICE]                Spark lineage on LDP: autoCreatePipelines on, defaultPipelineService SERVICE
#                                (default ldprod_spark), autoCreateEntities off, COMPLETE events only
#   --dry-run                    print the body that would be PUT, change nothing
#
# Docs: docs/liga-spark-openlineage.md
set -euo pipefail

OM_URL="${OM_URL:-http://localhost:8585}"
OM_URL="${OM_URL%/}"
DRY_RUN=0
if [ "${1:-}" = "--dry-run" ]; then
  DRY_RUN=1
  shift
fi

die() { echo "error: $*" >&2; exit 1; }
[ -n "${OM_TOKEN:-}" ] || die "set OM_TOKEN to an admin JWT or personal access token"
command -v python3 >/dev/null || die "python3 is required"

# The token goes to curl through a config on stdin, so it never shows in `ps` or the shell history.
om_curl() {
  printf 'header = "Authorization: Bearer %s"\n' "$OM_TOKEN" | curl --silent --show-error --config - "$@"
}

# The current setting; `{}` only when it was never saved (404). Any other failure stops the script.
current() {
  local out status
  out="$(mktemp)"
  status="$(om_curl -o "$out" -w '%{http_code}' "$OM_URL/api/v1/system/settings/openLineageSettings")" ||
    { rm -f "$out"; die "OpenMetadata $OM_URL unreachable"; }
  case "$status" in
    200) cat "$out" ;;
    404) echo '{}' ;;
    401 | 403) rm -f "$out"; die "OpenMetadata refused the token (HTTP $status): use an admin token" ;;
    *) cat "$out" >&2; rm -f "$out"; die "GET openLineageSettings -> HTTP $status" ;;
  esac
  rm -f "$out"
}

# Merges the command into config_value and prints the PUT body.
build_body() {
  current | python3 -c '
import json, sys
command, args = sys.argv[1], sys.argv[2:]
try:
    value = json.load(sys.stdin).get("config_value") or {}
except ValueError:
    value = {}
def parse(text):
    try:
        return json.loads(text)
    except ValueError:
        return text
mapping = value.get("namespaceToServiceMapping") or {}
if command == "set":
    for pair in args:
        key, _, raw = pair.partition("=")
        if not key or not _:
            sys.exit(f"error: expected KEY=VALUE, got {pair!r}")
        value[key] = parse(raw)
elif command == "map":
    for pair in args:
        namespace, _, service = pair.partition("=")
        if not namespace or not service:
            sys.exit(f"error: expected NAMESPACE=SERVICE, got {pair!r}")
        mapping[namespace] = service
    value["namespaceToServiceMapping"] = mapping
elif command == "unmap":
    for namespace in args:
        mapping.pop(namespace, None)
    value["namespaceToServiceMapping"] = mapping
elif command == "ldp":
    value.update(
        enabled=True,
        autoCreatePipelines=True,
        defaultPipelineService=args[0] if args else "ldprod_spark",
        autoCreateEntities=False,
        eventTypeFilter=["COMPLETE"],
    )
print(json.dumps({"config_type": "openLineageSettings", "config_value": value}, indent=2))
' "$@"
}

show() {
  local value
  value="$(current)"
  python3 -m json.tool <<<"$value"
}

put_body() {
  local body="$1" file status
  if [ "$DRY_RUN" = "1" ]; then
    echo "$body"
    return
  fi
  file="$(mktemp)"
  printf '%s' "$body" >"$file"
  status="$(om_curl -o /dev/null -w '%{http_code}' -X PUT -H "Content-Type: application/json" \
    --data-binary "@$file" "$OM_URL/api/v1/system/settings")" || status="unreachable"
  rm -f "$file"
  case "$status" in
    2??) echo "updated; now:"; show ;;
    *) die "PUT /api/v1/system/settings -> HTTP $status" ;;
  esac
}

case "${1:-}" in
  show) show ;;
  set | map | unmap)
    [ $# -ge 2 ] || die "$1 needs at least one argument"
    put_body "$(build_body "$@")"
    ;;
  ldp) put_body "$(build_body "$@")" ;;
  *) sed -n '2,20p' "$0" | sed 's/^# \{0,1\}//'; exit 2 ;;
esac
