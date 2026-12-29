#!/bin/sh
# Run after kinit. No full config payloads or secrets are output.
set -eu
: "${AMBARI_URL:?}" "${AMBARI_CLUSTER:?}" "${AMBARI_CA_FILE:?}"
case "$AMBARI_URL" in https://*) ;; *) exit 1;; esac
curl --fail --silent --show-error --negotiate -u : --cacert "$AMBARI_CA_FILE" \
  --get "$AMBARI_URL/api/v1/clusters/$AMBARI_CLUSTER/services/RANGER/components/RANGER_ADMIN" \
  --data-urlencode 'fields=host_components/HostRoles/host_name'
