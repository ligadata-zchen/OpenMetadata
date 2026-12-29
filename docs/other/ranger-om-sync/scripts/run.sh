#!/bin/sh
set -eu
umask 077
case "${1:-}" in
  policy) auth="${RANGER_AUTH:-kerberos}" ;;
  audit) auth="${SOLR_AUTH:-kerberos}" ;;
  *) auth=none ;;
esac
if [ "$auth" = kerberos ]; then
  : "${KERBEROS_PRINCIPAL:?missing principal}"
  : "${KERBEROS_KEYTAB:?missing keytab}"
  kinit -kt "$KERBEROS_KEYTAB" "$KERBEROS_PRINCIPAL"
  trap 'kdestroy 2>/dev/null || true' EXIT
fi
python -m ranger_om.cli "$@"
