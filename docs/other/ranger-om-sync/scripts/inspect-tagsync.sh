#!/bin/sh
# Read only. No configuration contents or credentials are printed.
set -eu
if command -v rpm >/dev/null; then rpm -qa | grep -Ei 'ranger|tagsync|openmetadata' || true; fi
for root in /usr/odp /usr/lib/ranger /opt/ranger; do
  [ -d "$root" ] || continue
  find "$root" -type f -iname '*tagsync*.jar' -print | while IFS= read -r jarfile; do
    echo "JAR: $jarfile"
    if command -v jar >/dev/null; then jar tf "$jarfile" | grep -Ei 'openmetadata|tagsource|tagsync' || true; fi
  done
done
for root in /etc/ranger /var/lib/ambari-server/resources/stacks /var/lib/ambari-agent/cache; do
  [ -d "$root" ] || continue
  grep -rilE 'openmetadata|open.metadata' "$root" 2>/dev/null || true
done
