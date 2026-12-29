# Deployment and Kerberos runbook (staging)

## Target compatibility matrix

| Component | Target | Evidence and checks |
|---|---|---|
| Ranger 2.4.0 | existing LigaData | REST API shape documented upstream; verify actual response/paging, auth, service visibility |
| Ranger 2.8.0 | ODP 1.3.2.0 | Clemlab confirms component version; no installed runtime test |
| Ambari 2.8.2.0 | ODP stack | management pack skeleton needs stack-specific registration; no installer tested |
| Solr | existing Ranger audit collection | inspect uniqueKey, field schema, date sorting, access control |
| OM 2.0.1 | ometadata existing install | HTTP paths based on general OM API; verify extension types and PATCH on test asset |
| Airflow 2.9.3 / 3.x | Kubernetes executor, existing | DAG template requires compatible provider, not executed |
| PostgreSQL | separate database 13+ recommended | schema uses JSONB and advisory locks; SQL smoke optional |
| Kubernetes | CronJob batch/v1 | K8s 1.23+ preferred, verify TLS routing, pod security and secret mount permissions |

Clemlab bundles OM 1.12.6, not your separately deployed 2.0.1. Do not assume
their OM charts or extensions can be upgraded in place.

## 1. Ambari discovery

In Ambari UI record Ranger Admin HTTPS endpoint, HTTP/SPNEGO configuration,
individual Ranger plugin service names (ranger.plugin.hive.service.name,
ranger.plugin.hdfs.service.name, equivalent HBase/Trino), Solr audit URL,
audit enabled/disabled flags, and actual installed configs. The current
ranger-admin-site/ranger-tagsync-site and plugin audit configuration type names
vary by stack. Use read-only Ambari REST to fetch desired config tags and then
select only necessary key values, never dump complete configs to logs.

```bash
# Existing admin-authenticated read-only session; SPNEGO only if enabled.
export AMBARI_URL=https://ambari.example.com:8443
export AMBARI_CLUSTER=ODP
export AMBARI_CA_FILE=/secure/ca.crt
scripts/ambari-discover.sh
curl --negotiate -u : --cacert "$AMBARI_CA_FILE" \
  "$AMBARI_URL/api/v1/clusters/$AMBARI_CLUSTER?fields=Clusters/desired_configs" |
  jq '.Clusters.desired_configs | map_values(.tag)'
```

Ranger Admin previously used UNIX auth in your environment; Kerberos on
Hadoop alone is not evidence of Ranger Admin SPNEGO. For Basic, set
RANGER_AUTH=basic / RANGER_USER / RANGER_PASSWORD in policy task's secret,
only over verified TLS; prove that account can read every intended service.
Use dedicated service account or approved delegated role with least privilege.
If it sees a partial policy inventory, never enable reconciliation.

## 2. Kerberos

Create two client principals, dedicated to jobs, with the site Kerberos admin
or Ambari. For dynamic pods prefer stable client principals rather than _HOST;
Ambari skeleton provides host identities for its client component only.
Do not copy server keytabs or broad Ranger admin credentials; restrict keytab
distribution, rotate securely and avoid klist -K.

```bash
export KRB5_CONFIG=/secure/krb5.conf
export KRB5CCNAME=FILE:/tmp/krb5cc_stage
kinit -kt /secure/policy.keytab om-ranger-policy@EXAMPLE.COM
klist
kvno HTTP/ranger-admin.example.com@EXAMPLE.COM
curl --fail --negotiate -u : --cacert /secure/odp-ca.crt \
 "https://ranger-admin.example.com:6182/service/public/v2/api/service" |
 jq 'if type=="array" then map({name,type}) else "inspect wrapper" end'
kdestroy
```

For Solr, repeat with audit principal and HTTP/Solr hostname, verify collection
query-only privileges. A 401 indicates authentication may be unsupported or
wrong; 403 indicates permissions may be missing; TLS issues require CA/hostname
repair; clock skew requires NTP; API redirect is rejected. Do not use -k. Pod
DNS must resolve actual SPN service names, KDC must be reachable (TCP/UDP 88
as configured), and times synchronized. Credential cache is memory-backed
/tmp per job; wrapper obtains TGT then destroys it on normal exit. Long jobs
may need renewal or smaller batches. Keytab mode/group access must be tested.

## 3. Solr schema and policy preflight

```bash
curl --fail --negotiate -u : --cacert /secure/odp-ca.crt \
 "$SOLR_URL/schema/uniquekey?wt=json"
curl --fail --negotiate -u : --cacert /secure/odp-ca.crt \
 "$SOLR_URL/schema/fields?wt=json" | jq '.fields[] | {name,type}'
curl --fail --negotiate -u : --cacert /secure/odp-ca.crt \
 --get "$SOLR_URL/select" --data-urlencode 'q=*:*' \
 --data-urlencode 'fl=id,evtTime,repo,resource,reqUser,result,event_count' \
 --data-urlencode 'rows=1' --data-urlencode 'wt=json'
```

Last command may return sensitive audit information; run in restricted session.
Configure overrides using solr_fields in inventory. Unique key must be stable
and sortable. Compare Ranger UI count for a service with API pagination.
Verify page indexes, duplicate IDs, empty end page, server limits and complete
visibility. For forks that ignore startIndex, collector intentionally fails
rather than treating partial inventory as complete.

## 4. OM
Use a TLS endpoint (internal service is currently HTTP port 8585 in your
cluster; configure TLS proxy/ingress or service before using this package).
OM_URL is origin or reverse-proxy prefix, never ends in /api. Create dedicated
bot per collector with view and appropriate custom property editing permissions;
use read-only token for first pass if possible. Validate exact FQN using
GET /api/v1/tables/name/{fqn}?fields=extension; containers/topics correspond.
Do not grant bot data access. Define properties in config/custom-properties.md.

## 5. Kubernetes and Helm

Build in a trusted CI environment (not run here), freeze and scan dependencies
and base-image digest before production; image can be pushed to your approved
private registry by your team. Do not commit credentials.

```bash
docker build --platform linux/amd64 -t registry.example.com/ranger-om-sync:0.1.0 .
helm lint helm/ranger-om-sync
helm template ranger-om helm/ranger-om-sync -n ometadata > /tmp/ranger-om-review.yaml
```

Prepare existing Secrets/ConfigMaps (examples for staging; files protected).
Use separate policy.env and audit.env with keys described below.
```bash
kubectl -n ometadata create configmap ranger-om-inventory --from-file=inventory.json=/secure/inventory.json
kubectl -n ometadata create configmap odp-kerberos-config --from-file=krb5.conf=/secure/krb5.conf
kubectl -n ometadata create configmap odp-ca --from-file=ca.crt=/secure/combined-ca.pem
kubectl -n ometadata create secret generic ranger-om-policy-keytab --from-file=client.keytab=/secure/policy.keytab
kubectl -n ometadata create secret generic ranger-om-audit-keytab --from-file=client.keytab=/secure/audit.keytab
kubectl -n ometadata create secret generic ranger-om-policy-env --from-env-file=/secure/policy.env
kubectl -n ometadata create secret generic ranger-om-audit-env --from-env-file=/secure/audit.env
```

Policy secret: RANGER_URL, OM_URL, OM_TOKEN, SYNC_DSN, KERBEROS_PRINCIPAL.
Audit secret: SOLR_URL, OM_URL, OM_TOKEN, SYNC_DSN, KERBEROS_PRINCIPAL,
AUDIT_USER_HMAC_KEY. For Basic credentials replace respective auth settings
and provide user/password. Set DSN with verified PostgreSQL TLS
(e.g. sslmode=verify-full sslrootcert=/ca/ca.crt). Ensure complete CA bundle for
all endpoints. Do not place raw secrets in Helm values. Prefer external secret
manager; enable K8s secret encryption at rest, limited namespace RBAC and
egress rules for KDC/DNS/Ranger/Solr/OM/PG only. Chart creates no cluster RBAC.

Review manifests, then if authorized for **staging only**:
```bash
helm upgrade --install ranger-om helm/ranger-om-sync -n ometadata \
  --set image=registry.example.com/ranger-om-sync:0.1.0
kubectl -n ometadata create job --from=cronjob/ranger-om-policy ranger-policy-stage
kubectl -n ometadata logs job/ranger-policy-stage
kubectl -n ometadata create job --from=cronjob/ranger-om-audit ranger-audit-stage
kubectl -n ometadata logs job/ranger-audit-stage
```
Both CronJobs are suspended by default; manual jobs run with no OM writes.
After verifying both test datasets and complete policy visibility, set
tasks.policy.reconcile=true + tasks.policy.apply=true; tasks.audit.apply=true
only if desired. Set suspend=false explicitly for chosen task. To roll back,
suspend both CronJobs and stop running test jobs, revoke bot write tokens,
restore only owned properties using pre-change export, retain DB checkpoint.
Helm rollback doesn't undo OM patches.

## 6. Airflow choice
Instead of CronJobs, put the DAG in your approved DAG folder/image, configure
RANGER_OM_IMAGE and RANGER_OM_NAMESPACE, install matching cncf.kubernetes
provider on scheduler/DAG processor; grant scheduler service account
namespaced pod create/get/list/watch/delete/log permissions only. Task pod
automount disabled. Validate `airflow dags list-import-errors` and run manual
test on staging. DAGs default paused; write flags require manual code edits
after acceptance. No change to OpenMetadata managed ingestion APIs required.

## 7. Ambari management pack
The ambari/ tree is a **non-installable skeleton until reviewed**. Set
applicable_stacks in mpack.json for actual stack, create omranger Hadoop service
user and group, adapt service/kerberos schema to stack and register using your
normal Ambari custom service workflow. Client only validates URLs; service
check intentionally fails until health checks are wired. Define external
controller to generate the inventory from verified service configs, provision
stable K8s principals with secret manager, render Helm values, perform
authenticated connection tests and reconcile Helm lifecycle. Use Ambari ODP
Kubernetes Manager or your runtime gateway after validating available
workload descriptors. No automatic keytab copy or Helm install in skeleton.

## 8. Operational checks
Monitor job status, policy counts by service, unmatched audit records,
collector watermark lag, duplicate rate (records seen vs distinct stored),
DB storage/retention, TLS expiry, Kerberos ticket errors and OM errors.
Keep raw policy snapshots and audit metadata restricted. Retention decisions
must account for legal/compliance obligations and overlap replay.
