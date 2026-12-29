# OpenSource Data Platform (ODP) — OpenMetadata, Ranger and Hadoop Integration

**Consolidated architecture, engineering design and implementation reference**  
Prepared for the LigaData Hadoop / data governance environment  
Research snapshot: December 29, 2026  
Companion implementation: Ranger–OpenMetadata Integration v0.1.0 (36 files)

> This document consolidates the discussion on integrating OpenMetadata with Ambari-managed Hadoop, with particular emphasis on Apache Ranger policy discovery, Ranger audit ingestion, and Clemlab's OpenMetadata TagSync announcement. It distinguishes public documentation, proposed architecture, locally tested code and unverified deployment behavior. It is not a production certification.

## Table of contents

1. Executive summary and target environment
2. ODP ecosystem integration: Hive, HDFS, Spark, Atlas and other services
3. Ranger integration: three directions of data flow
4. Ranger policy collection and OpenMetadata publishing
5. Ranger audit collection and governance analytics
6. Implementation architecture and security model
7. Deployment and Kerberos runbook
8. OpenMetadata custom properties
9. Clemlab TagSync source investigation
10. Implementation package and local quick start
11. Acceptance, operational checks and roadmap
12. References and limitations

---

## 1. Executive summary and target environment

OpenMetadata (OM) functions as the centralized metadata catalog and governance context layer. Apache Ranger remains the authoritative service for data authorization, masking, row filters and access audit. Apache Ambari manages the lifecycle and configurations of the Hadoop stack. Kubernetes runs isolated metadata ingestion jobs. Kerberos authenticates service identities; TLS, JWT and database access controls protect individual interfaces.

The recommended implementation is **Ranger → OM policy metadata and audit summaries first**, without altering existing Ranger enforcement. OM → Ranger TagSync is a separate optional capability requiring independent verification.

| Component | Existing / target environment |
|---|---|
| Ambari | Existing Kerberized Hadoop cluster; ODP 1.3.2.0 uses Ambari 2.8.2.0 or later |
| Ranger | Existing 2.4.0; target ODP 2.8.0 |
| OpenMetadata | Existing OM 2.0.1, Kubernetes namespace `ometadata` |
| Metadata orchestration | Existing Airflow KubernetesExecutor; CronJobs as alternative |
| PostgreSQL | Existing service; create separate integration database and account |
| Audit source | Ranger Solr; HDFS for historical reconciliation |
| Kerberos | Existing realm/KDC; distinct collection principals |
| MLflow | Existing registry service, optional downstream catalog integration |
| AI context | OpenMetadata MCP and authorization-aware gateway |

Clemlab's ODP 1.3.2.0 release documentation lists Hadoop 3.4.2, Hive 4.2.0, Spark 3.5.8, Ranger 2.8.0, Atlas 2.5.0, HBase 2.6.4, Iceberg 1.10.1 and Kafka 3.9.1. The release catalog lists OpenMetadata 1.12.6 and Airflow 3.0.2. Ambari Kubernetes Manager is a Tech Preview; its deployment/security wiring does **not** imply that every metadata or policy ingestion connector is preconfigured, nor that its OM deployment is equivalent to the existing 2.0.1 environment.

### 1.1 Overall integration

```mermaid
flowchart TD
    A[Ambari lifecycle and configuration] --> K[Kubernetes integration jobs]
    KD[Kerberos KDC] -. service tickets .-> K
    H[Hive] --> HC[Native Hive metadata connector]
    D[HDFS] --> DC[Dataset directory inventory adapter]
    S[Spark] --> OL[OpenLineage listener / Atlas hooks]
    AT[Apache Atlas] --> AC[Entity and lineage adapter]
    R[Ranger Admin] --> PC[Read-only policy collector]
    RA[Ranger plugin audits] --> SC[Solr audit collector]
    K -. orchestrates .-> HC
    K -. orchestrates .-> PC
    K -. orchestrates .-> SC
    HC --> OM[OpenMetadata 2.x]
    DC --> OM
    OL --> OM
    AC --> OM
    PC --> PG[(Integration PostgreSQL)]
    SC --> PG
    PC --> OM
    SC --> OM
    OM -. optional controlled tag sync .-> R
    OM --> AI[Governance UI / MCP context]
    R --> EN[Hive / HDFS / Trino enforcement]
```

### 1.2 System ownership

| Layer | System of record |
|---|---|
| Infrastructure lifecycle | Ambari |
| Kubernetes workloads | Kubernetes / Helm |
| Authentication | Kerberos, LDAP, OIDC |
| Data authorization | Ranger and protected data services |
| Physical data | HDFS / Ozone |
| Logical schemas | Hive Metastore / Iceberg catalog |
| Metadata, classifications, glossary | OpenMetadata |
| Existing lineage | Apache Atlas |
| New runtime lineage | OpenLineage or validated Atlas producer |
| Model lifecycle | MLflow |
| Security context aggregation | Dedicated integration PostgreSQL |
| AI context and discovery | OpenMetadata MCP / custom gateway |

## 2. ODP ecosystem integration

### 2.1 Compatibility and integration matrix

Native refers to upstream functionality, not guaranteed automatic configuration by ODP. Validate connector availability and behavior in the exact OM and ODP builds.

| Source | Recommended integration | Status / caveat |
|---|---|---|
| Hive / HiveServer2 | OM database connector | Native connector; verify Kerberos and permissions |
| Hive Metastore | Schema metadata via connector or adapter | Direct metastore access may bypass Hive authorization |
| HDFS | WebHDFS, FSImage, Atlas | Custom dataset-level storage inventory |
| Spark | OpenLineage listener, Kafka or Atlas hooks | Runtime lineage; version-specific support |
| Ranger resource policies | Ranger REST API → OM | Custom collector |
| Ranger audits | Solr → PostgreSQL → OM | Custom collector |
| Ranger tag sync | OM → Ranger | Listed by Clemlab; exact source/build unverified |
| Atlas | REST API / available connector | Historical entities and lineage mapping |
| HBase | Atlas, Phoenix or custom adapter | Depends on connector and data model |
| Trino | Native OM connector | Resolve duplicate Hive/Trino logical assets |
| Kafka | Native OM messaging connector | Broker and authentication configuration |
| Iceberg | OM connector/catalog | Validate catalog-specific support |
| Ozone | S3-compatible API where applicable | Storage adapter or connector |
| YARN | ResourceManager REST | Custom job/cost correlation |
| Ambari | REST, configuration discovery, lifecycle | Custom service or ODP Kubernetes view |

### 2.2 Hive
Use a dedicated metadata identity and a Hive connector targeting HiveServer2. Restrict schema filters and profiling to approved datasets; keep sample data disabled initially. Metadata extraction and data profiling require different privileges. Configure Kerberos service name (normally hive), keytab, realm, TLS trust and actual host/SPN. Hive query lineage is not guaranteed by metadata extraction alone; use query logs, Atlas hooks or another verified producer.

Example logical mapping:

| Hive | OM |
|---|---|
| telecom database | DatabaseSchema |
| telecom.subscriber | Table |
| telecom.subscriber.msisdn | Column |
| DESCRIBE FORMATTED location | Storage relationship / reference |

### 2.3 HDFS
The HDFS scanner should inventory dataset directories, not individual files at massive scale. WebHDFS exposes paths, permissions, ownership, sizes and ACLs; FSImage can support large offline inventories; Parquet/ORC footer metadata can describe physical schemas, subject to authorization.

```bash
kinit -kt /secure/om-hdfs.keytab om-hdfs@EXAMPLE.COM
curl --negotiate -u : --cacert /secure/odp-ca.pem \
  "https://namenode.example.com:9871/webhdfs/v1/data/telecom?op=LISTSTATUS"
curl --negotiate -u : --cacert /secure/odp-ca.pem \
  "https://namenode.example.com:9871/webhdfs/v1/data/telecom?op=GETCONTENTSUMMARY"
curl --negotiate -u : --cacert /secure/odp-ca.pem \
  "https://namenode.example.com:9871/webhdfs/v1/data/telecom?op=GETACLSTATUS"
```

Map HDFS cluster to storage service, dataset directory to container, and size, owner, file count and replication to approved metadata properties. Associate Hive physical locations with the corresponding container; storage location is not necessarily a transformation lineage edge.

```sql
DESCRIBE FORMATTED telecom.cdr;
-- Example location: hdfs://odp-ha/data/telecom/raw/cdr
```

### 2.4 Spark and column-level lineage
OpenLineage listener or Atlas hooks can publish run and dataset lineage. Verify OpenLineage Spark agent compatibility with Spark/Scala and OM's supported ingestion transport. Kafka-based ingestion and HTTP ingestion have been documented upstream for OM versions newer than or different from 2.0.1; the installed version and API need confirmation before using either route.

Illustrative Spark configuration (check the exact agent version and secured Kafka settings):

```properties
spark.extraListeners=io.openlineage.spark.agent.OpenLineageSparkListener
spark.openlineage.namespace=odp-production
spark.openlineage.transport.type=kafka
spark.openlineage.transport.topic=openlineage.events
spark.openlineage.transport.properties.bootstrap.servers=kafka1:9092,kafka2:9092
```

Example transformation:

```python
from pyspark.sql import functions as F
cdr = spark.table("telecom.cdr")
daily = cdr.groupBy("msisdn").agg(
    F.sum("duration").alias("total_duration"),
    F.sum("charge").alias("total_revenue")
)
daily.write.mode("overwrite").saveAsTable("telecom.daily_usage")
```

Expected column lineage (actual capture depends on the listener and transform):

```mermaid
flowchart LR
  a[cdr.msisdn] -->|GROUP BY| d[daily_usage.msisdn]
  b[cdr.duration] -->|SUM| e[daily_usage.total_duration]
  c[cdr.charge] -->|SUM| f[daily_usage.total_revenue]
```

**Important:** Spark direct HDFS access does not automatically enforce Hive column masking or Hive row filtering. The actual engine/access path must support the required Ranger policy. HiveServer2/Hive Warehouse Connector may enforce applicable Hive policies on supported execution paths; verify in staging. HDFS authorization alone is not proof of Hive masking.

### 2.5 Atlas coexistence and migration
Keep Atlas as a supplemental source initially because the existing Atlas 2.4 deployment already has Hive/HDFS/Spark metadata and custom lineage.

| Atlas type | OM target |
|---|---|
| hive_db | DatabaseSchema |
| hive_table | Table |
| hive_column | Table column |
| hdfs_path | Storage container |
| spark_process | Pipeline / lineage relationships |
| hive_process | Lineage relationships |
| Classification | Tag |
| GlossaryTerm | GlossaryTerm |
| Custom model | MlModel or supported extension |
| Custom lcsrc / lctgt | Source/target column FQN mappings |

```bash
curl --negotiate -u : --cacert /secure/odp-ca.pem \
  "$ATLAS_URL/api/atlas/v2/search/basic?typeName=hive_table&limit=100"
curl --negotiate -u : --cacert /secure/odp-ca.pem \
  "$ATLAS_URL/api/atlas/v2/lineage/$GUID?direction=BOTH&depth=3"
```

Preserve a mapping of Atlas GUIDs to OM entity IDs/FQNs. Do not recreate duplicate entities when native Hive ingestion already created them. Translate custom lcsrc/lctgt explicitly and reconcile historical and runtime lineage.

### 2.6 Canonical asset identity

| System | Example identifier |
|---|---|
| OM | odp_hive.default.telecom.cdr |
| Hive | telecom.cdr |
| HDFS | hdfs://odp-ha/data/telecom/raw/cdr |
| Ranger | odp_hive → telecom → cdr |
| Atlas | hive_table GUID |
| Spark | spark_catalog.telecom.cdr |
| Trino | hive.telecom.cdr |

Use an explicit registry keyed by cluster, service, resource type and literal identifiers. The companion package uses JSON inventory and per-event OM FQN mappings, rather than a full automatic identity-discovery database. This avoids ambiguous joins and accidental attribution. For future production deployment, build automatic inventory generation with validation and reconciliation.

## 3. Ranger integration: three directions

| Function | Direction | Purpose |
|---|---|---|
| Tag synchronization | OM → Ranger | Associate classifications with Ranger data resources |
| Policy synchronization | Ranger → OM | Publish configured security policy context |
| Audit synchronization | Ranger → OM | Publish observed usage / authorization metrics |

### 3.1 Tag classification enforcement

```mermaid
flowchart LR
    OM[OM classification PII.MSISDN] --> SY[Tag source and resource mapping]
    AT[Atlas classifications] -. optional legacy source .-> SY
    SY --> RA[Ranger Admin tag service]
    RA --> H[Hive / compatible plugin]
    RA --> T[Trino / compatible plugin]
    RA --> F[HDFS / compatible resource plugin]
```

Example: an OM tag PII.MSISDN on telecom.subscriber.msisdn could be mapped to a Ranger tag such as PII_MSISDN and linked to the correct Ranger service, database, table and column. Ranger then applies separately configured tag policies, e.g. a masking rule for approved analyst groups. Actual masking or row filtering depends on the service and query path, not merely a tag existing in OM.

Traditional Ranger TagSync uses Atlas as a classification source (notifications/REST depending on configuration). Clemlab announces OM tag sync in ODP 1.3.2.0. Its exact shipped source, resource mapper and configuration schema have not been verified. Do not enable two independent tag writers for the same resource without a reconciliation and ownership design, and never interpret a failed or empty source fetch as authorization to remove existing security tags.

## 4. Ranger policy collection and OM publishing

### 4.1 REST endpoints and authentication

Ranger public API (base URL includes scheme/host/port, followed by /service):

| API | Purpose |
|---|---|
| GET /service/public/v2/api/service | List services |
| GET /service/public/v2/api/service/{id} | Service details |
| GET /service/public/v2/api/service/{servicename}/policy/ | List policies scoped to service |
| GET /service/public/v2/api/policy/{id} | Policy details |
| GET /service/public/v2/api/servicedef | Resource/action definitions |

Verify paths, parameters and response shape with the installed build. The public policy list may be a list or a wrapper; use pagination, reject repeats, compare counts with administrator-visible inventory. Dedicated collector read access must cover all intended services before reconciliation. Ranger Admin UNIX login (previously used in this environment) is separate from Hadoop Kerberos; verify actual SPNEGO support or use an approved dedicated Basic-auth account over TLS.

```bash
export RANGER_URL=https://ranger-admin.example.com:6182
kinit -kt /secure/policy.keytab om-ranger-policy@EXAMPLE.COM
curl --fail --negotiate -u : --cacert /secure/odp-ca.pem \
  --get "$RANGER_URL/service/public/v2/api/service/odp_hive/policy/" \
  --data-urlencode 'startIndex=0' --data-urlencode 'pageSize=100'
```

Illustrative Ranger policy:

```json
{
  "id": 105,
  "version": 7,
  "service": "odp_hive",
  "name": "Telecom Subscriber Access",
  "policyType": 0,
  "isEnabled": true,
  "resources": {
    "database": {"values": ["telecom"]},
    "table": {"values": ["subscriber"]},
    "column": {"values": ["*"]}
  },
  "policyItems": [
    {"groups": ["dataanalysis"], "accesses": [{"type": "select", "isAllowed": true}]}
  ]
}
```

PolicyType 0 = access, 1 = masking, 2 = row filtering. Preserve original definition, exceptions, conditions, roles, groups, disabled status and security zone, but do not claim effective access from an approximate resource match.

### 4.2 Candidate mapping and synchronization

```mermaid
flowchart LR
  R[Ranger REST service policies] --> P[Validate pagination and identity]
  P --> DB[(Current policy snapshot)]
  P --> M[Match against explicit asset inventory]
  M --> C[Candidate summary and unresolved count]
  C --> O[OM custom properties]
```

Resource wildcards such as cdr_* can match multiple tables; recursive HDFS paths must match slash boundaries. Column rules may be represented as table-level candidates, not a claim that every column is affected. Tag policies, dynamic expressions, security zones, exclusions and other unsupported cases require a more complete Ranger policy evaluation design. The delivered collector stores the raw policy but reports unsupported matches separately.

Example inventory entry:

```json
{
  "service": "odp_hive",
  "kind": "hive",
  "fqn": "odp_hive.default.telecom.subscriber",
  "resource": {"database": "telecom", "table": "subscriber"}
}
```

### 4.3 OM publishing

Create the custom properties before using PATCH (full list in section 8). Equivalent OM API example:

```bash
export OM_URL=https://om.example.com
curl --fail -H "Authorization: Bearer $OM_TOKEN" \
  "$OM_URL/api/v1/tables/name/odp_hive.default.telecom.subscriber?fields=extension"
```

If the extension object exists, update only owned keys:

```bash
curl --fail-with-body -X PATCH \
  "$OM_URL/api/v1/tables/$TABLE_ID" \
  -H "Authorization: Bearer $OM_TOKEN" \
  -H "Content-Type: application/json-patch+json" \
  -d '[{"op":"add","path":"/extension/rangerPolicyIds","value":"105,106"},
       {"op":"add","path":"/extension/rangerPolicyCount","value":2}]'
```

If no extension exists, initialize it without overwriting unrelated metadata. There is no distributed transaction across OM and the integration DB: limit concurrent writers, monitor errors and reconcile. Keep detailed sensitive policy JSON in a restricted separate DB, not broadly visible OM custom fields.

## 5. Ranger audit collection and governance analytics

### 5.1 Sources and configuration

| Source | Use |
|---|---|
| Solr audit collection | Preferred incremental query and event collection |
| HDFS audit JSON / compressed logs | Historical backfill and reconciliation (future adapter) |
| Ranger Admin audit API | Optional small-scale integration, version-dependent |
| OpenSearch or other configured backend | Optional adapter |
| Local audit logs | Troubleshooting |

Typical Ranger plugin properties (verify actual Ambari configuration type):

```properties
xasecure.audit.destination.solr=true
xasecure.audit.destination.solr.urls=https://solr.example.com:8983/solr/ranger_audits
xasecure.audit.destination.hdfs=true
xasecure.audit.destination.hdfs.dir=hdfs:///ranger/audit
```

Changing Ranger Admin settings alone may not change existing plugins. Apply via approved Ambari workflow and restart affected services if needed. The delivered package does not change any settings.

### 5.2 Incremental algorithm

```mermaid
flowchart LR
    S[Solr documents] --> W[Fixed UTC window + overlap]
    W --> C[cursorMark ordered by time and unique ID]
    C --> N[Normalize and resolve asset]
    N --> D[(Deduplicated PostgreSQL event store)]
    D --> CP[Commit watermark atomically]
    D --> A[24h / 7d authorization summary]
    A --> OM[OM custom metadata]
```

Inspect Solr actual schema and uniqueKey first. Typical fields: id, evtTime, repo, resource, reqUser, result, event_count. The collector accepts configuration overrides. Use a stable unique document ID, fixed event time boundary, delayed cutoff, overlapping windows, deduplication and an advisory lock. If a partial response, malformed document or stalled cursor occurs, fail the run without advancing the checkpoint. Late records outside the overlap need backfill. Use HMAC to pseudonymize user names, retain no raw SQL/client IP by default.

Illustrative Solr query:

```bash
export SOLR_URL=https://solr.example.com:8983/solr/ranger_audits
curl --fail --negotiate -u : --cacert /secure/odp-ca.pem \
  --get "$SOLR_URL/select" \
  --data-urlencode 'q=*:*' \
  --data-urlencode 'fq=repo:odp_hive' \
  --data-urlencode 'fq=evtTime:[NOW-1HOUR TO NOW]' \
  --data-urlencode 'sort=evtTime asc,id asc' \
  --data-urlencode 'rows=100' --data-urlencode 'wt=json'
```

The above is a diagnostic query; the production-style collector uses fixed UTC boundaries rather than a moving NOW expression and uses cursorMark. Audit query results can expose sensitive information; run in an authorized session only.

### 5.3 Audit metrics and limitations

| Metric | Interpretation |
|---|---|
| Authorization events 24h | Weighted count of observed allowed + denied events |
| Denied events 24h | Weighted count of observed denied events |
| Unique users 7d | Distinct pseudonymous user keys over actual 7-day window |
| Audit as-of | Durable collection watermark |
| Coverage note | Observed coverage, not a guarantee of full collection |

**One audit record is not one query.** Hive SQL may cause database, table, column and HDFS authorization checks. Some records aggregate multiple events. Keep query usage (deduplicated by reliable query IDs) separate from authorization counts, rather than inflating OM native usage. Do not add daily distinct-user counts to compute weekly distinct users.

Use the existing audit backend or a restricted dashboard for detailed user-level and time-series analysis. Publish only useful approved aggregates into OM. Correlate Spark/YARN application IDs, Hive query/session IDs and Ranger audits when available. User + resource + time correlation is approximate. A direct Spark HDFS read may not generate a Hive audit entry.

---

## 6. Implementation architecture and security model

### Logical topology

```mermaid
flowchart LR
  subgraph ODP["Ambari-managed Hadoop (Kerberos)"]
    A[Ambari] --> R[Ranger Admin]
    K[KDC]
    H[Hive/HDFS/Trino/HBase plugins] --> S[Solr ranger_audits]
    R --> H
  end
  subgraph K8S["Kubernetes / ometadata"]
    C[ConfigMaps + separate Secrets]
    P[Policy collector] --> DB[(Integration PostgreSQL)]
    U[Audit collector] --> DB
    P --> OM[OpenMetadata 2.0.1 HTTPS API]
    U --> OM
    C --> P
    C --> U
  end
  R -->|read policies| P
  S -->|cursor read| U
  K -. tickets .-> P
  K -. tickets .-> U
  A -. configuration inventory .-> C
```

Ranger is the source of authorization. OM is catalog context only. Neither
collector changes Ranger policies, ACLs, tag associations or enforcement.
The policy inventory can be consumed by governance analysts; the audit registry
and views can be consumed by restricted dashboards. MCP use is context only:
authoritative protection remains the requesting user's query-engine context.

### Resource resolution contract

Explicit inventory is keyed by cluster, Ranger service, kind, and literal
resource. Each maps to an existing OM FQN and entity endpoint. No auto-creation,
no blind matching by table name. Hive/Trino/HBase/Kafka/HDFS basic support:
service names must be observed via Ranger/Ambari, case rules verified, OM FQN
obtained via API. Column rules collapse to table candidate. HDFS recursive
paths are matched with a slash boundary; event attribution uses most specific
mapped directory. HDFS and Hive representations are intentionally independent:
avoid summing cross-plugin events as if queries. For a Hive logical dataset
backed by HDFS, configure separate containers and table identifiers; build a
catalog storage relationship separately.

| Resource kind | Required keys | Audit resource example |
|---|---|---|
| hive | database, table | telecom/subscriber/msisdn |
| hdfs | path | /data/telecom/subscriber/part-0000 |
| trino | catalog, schema, table | hive/telecom/subscriber |
| hbase | table | namespace:table/family/column |
| kafka | topic | topic-name |

Exact slash formats may vary by engine/plugin. Inspect redacted records first.
Hive/Trino policy matching lowercases ordinary names and supports simple
asterisk/question mark patterns; HDFS only literal and recursive directory
prefix. Exclusions, dynamic expressions, security zones, extra resources,
unknown dimensions and unsupported policy types are reported unresolved; tag
service policies are not joined with resource tags. Conditions, exceptions,
masking expressions, users/groups/roles and validity periods are preserved in
raw JSON but **not evaluated**. Candidate counts must not be used to grant
access. Disabled candidates are excluded from count. Policy record version
and hash are retained; active flag changes only on explicit reconciliation.

### Audit consistency and privacy

1. Read previous durable cutoff; initial lookback defaults to 7 days in example.
2. Hold transaction-scoped advisory lock for cluster/audit.
3. Calculate fixed [start,end) window with two-minute indexing delay, 15-minute
   overlap and max six-hour new-data advance (configurable).
4. Solr cursor sorted by evtTime and uniqueKey (id by default), request only
   whitelisted fields; fail on partial results, invalid event, stalled cursor.
5. Insert event with (cluster,event_id) unique constraint; duplicates ignored.
6. Commit checkpoint and events atomically. Then open new transaction for
   publishing aggregate summaries. No database transaction spans OM PATCH
   atomicity; if OM fails, restart normal collection and recompute.
7. Weighted counts use event_count or one; distinct users dedup over actual
   seven-day window. UTC. No raw SQL or IP stored. User ids HMAC-pseudonymized
   with stable secret scoped to cluster. Path/resource and raw policy JSON can
   still contain sensitive information: restrict and encrypt database/backup.

Tradeoffs: no source-level consistency snapshot during cursor paging; insert
overlap handles bounded delayed indexed records. Changes to source docs,
nonunique IDs, missing audit policies, collection retention and late arrivals
beyond overlap require reconciliation. A run may report fewer days than
requested during first catchup; OM note marks observed, not complete coverage.
A bad malformed document blocks progress (intentional to prevent silent loss).

### Data model

```mermaid
erDiagram
  POLICY_SNAPSHOT {
    text cluster PK
    text service PK
    bigint policy_id PK
    bigint version
    jsonb policy
    bool active
  }
  AUDIT_EVENT {
    text cluster PK
    text event_id PK
    timestamptz event_time
    text service
    text resource
    text user_key
    text om_fqn
    bigint event_count
  }
  CHECKPOINT {
    text cluster PK
    text collector PK
    timestamptz watermark
  }
```
Inventory mapping is maintained in JSON, stored resolved FQN per event. Daily
view is aggregated by entity and UTC date. Update mapping only via change
control; existing events do not automatically remap. The current policy
snapshot is not a historical version archive. Use a dedicated database;
consider partitions, retention, immutable backups, bounded workloads and
monitoring before larger volumes.

## 7. Deployment and Kerberos runbook

### Target compatibility matrix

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

### 1. Ambari discovery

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

### 2. Kerberos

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

### 3. Solr schema and policy preflight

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

### 4. OM
Use a TLS endpoint (internal service is currently HTTP port 8585 in your
cluster; configure TLS proxy/ingress or service before using this package).
OM_URL is origin or reverse-proxy prefix, never ends in /api. Create dedicated
bot per collector with view and appropriate custom property editing permissions;
use read-only token for first pass if possible. Validate exact FQN using
GET /api/v1/tables/name/{fqn}?fields=extension; containers/topics correspond.
Do not grant bot data access. Define properties in config/custom-properties.md.

### 5. Kubernetes and Helm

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

### 6. Airflow choice
Instead of CronJobs, put the DAG in your approved DAG folder/image, configure
RANGER_OM_IMAGE and RANGER_OM_NAMESPACE, install matching cncf.kubernetes
provider on scheduler/DAG processor; grant scheduler service account
namespaced pod create/get/list/watch/delete/log permissions only. Task pod
automount disabled. Validate `airflow dags list-import-errors` and run manual
test on staging. DAGs default paused; write flags require manual code edits
after acceptance. No change to OpenMetadata managed ingestion APIs required.

### 7. Ambari management pack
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

### 8. Operational checks
Monitor job status, policy counts by service, unmatched audit records,
collector watermark lag, duplicate rate (records seen vs distinct stored),
DB storage/retention, TLS expiry, Kerberos ticket errors and OM errors.
Keep raw policy snapshots and audit metadata restricted. Retention decisions
must account for legal/compliance obligations and overlap replay.

## 8. OpenMetadata custom properties
Create under Settings / Custom Properties for each asset type used. Names and
case must match exactly. Confirm types against your UI/schema; use String for
the UTC ISO strings to avoid version-specific DateTime encoding.

| Field | Type | Meaning |
|---|---|---|
| rangerServiceName | String | Ranger service name |
| rangerPolicyIds | String | Comma-separated enabled candidate IDs |
| rangerPolicyCount | Integer | Enabled candidate definitions |
| rangerPolicyUnresolvedCount | Integer | Unsupported definitions for this service |
| rangerMaskingCandidateCount | Integer | Candidate policyType 1 |
| rangerRowFilterCandidateCount | Integer | Candidate policyType 2 |
| rangerPolicyAsOf | String | Observed snapshot UTC timestamp |
| rangerAccessEvents24h | Integer | Weighted auth events, allowed plus denied |
| rangerDeniedEvents24h | Integer | Weighted denied authorization events |
| rangerUniqueUsers7d | Integer | Distinct pseudonymous audit user keys |
| rangerAuditAsOf | String | Durable collection watermark (UTC) |
| rangerAuditCoverageNote | String | Explicit coverage qualification |

Verify integer range: audit counts use bigint in PostgreSQL; OM's Integer type
may have a smaller max. If exceeded, choose a supported larger type or omit
publishing rather than truncating. No raw user names, SQL, IPs, ACLs, row filter
expressions or policy JSON should be put in broadly visible OM custom properties.

## 9. Clemlab TagSync source investigation
Checked 2026-12-29 using public documentation and upstream source references.

### Findings (verified public records, not runtime verification)

| Evidence | Finding |
|---|---|
| https://www.clemlab.com/roadmap | ODP 1.3.2.0 lists Ranger 2.8.0 and OM tag synchronization. |
| https://www.clemlab.com/docs/1.3.2.0/release-notes/component-versions/ | Ranger package 2.8.0.1.3.2.0 and Ambari 2.8.2.0 or later. |
| https://www.clemlab.com/docs/1.3.2.0/release-notes/descriptions-new-features/ | Kubernetes Manager tech preview with OM, Kerberos/Ranger/SSO wiring; OM catalog version 1.12.6. |
| https://issues.apache.org/jira/browse/RANGER-4978 | Upstream OM-table TagSync feature proposal; open/unresolved, no fix version in retrieved record; Java attachments exist. |
| https://github.com/apache/ranger/pull/544 | Five-commit proposed implementation; closed March 31, 2026 after head repository deletion, not shown as merged. |
| https://docs.fptcloud.com/docs/fpt-data-platform/ranger/tag-sync/ | Separate vendor documents OM JWT and OM-to-Trino/Ranger service mapping; not evidence of Clemlab code. |

Important: upstream PR #544 is a concrete public source lead, NOT evidence that
Clemlab adopted it. The proposal described the package
tagsync/src/main/java/org/apache/ranger/tagsync/source/openmetadatarest, with
OpenmetadataRESTTagSource.java, OpenmetadataTableMapper.java, resource mapper
and entity payload classes, changes to TagSyncConfig and install XML mappings.
Its author reported OM Java client/spec 1.6.4 requiring JDK 17 rather than JDK
8/11, and discussed a REST proxy alternative. These are the author's reported
design constraints, not our compatibility certification. Inspect the linked
PR files/commits and Jira attachments for source availability and licensing;
we do not bundle or build that proposal.

Public searches did not establish an exact Clemlab fork, commit, package
source RPM, source class or final configuration schema. The older roadmap
for ODP 1.3.2.0 mentioned Ranger 2.7.0, but current component list names 2.8.0;
prefer current release docs. No access to an installed ODP distribution was
provided. It would be inaccurate to conclude no implementation exists or
that it uses the upstream proposal. Clemlab release notes say ODP applies
interoperability patches and its public FAQ describes an open-source stack;
request exact source references and patch list rather than infer them.

### Inspect a real ODP installation (no changes)
Run scripts/inspect-tagsync.sh. It prints package names, candidate JAR class
names and config filenames only. Use rpm -qi on discovered installed package
and rpm -ql to identify layout; rpm -q --qf '%{SOURCERPM}\n' PACKAGE to obtain
source RPM identity. Ask Clemlab for source RPM repository, spec, patch
series, source commit, and OM 2.0.1 compatibility. If approved repository
offers SRPM, download locally with distro tools and inspect without installing.
Use jar tf on tagsync JAR and search OpenmetadataRESTTagSource and
openmetadatarest package; compare manifest/build metadata and config keys.
Inspect ranger-tagsync-site through privileged Ambari UI without exporting JWT.

Test OM→Ranger tag additions/removals/renames/restarts, Atlas coexistence,
resource/name mapping, stale tag fail-safe, tag policy masking on supported
Hive/Trino access paths, rollback and source outage in staging. Never treat
empty/failed OM fetch as authority to remove security tags. Spark direct
HDFS read is a separate enforcement path.

### Do not conflate integrations
TagSync brings classification→resource associations into Ranger for existing
tag policies to evaluate. This repository's collectors only read Ranger
policies/audits and publish descriptive context to OM. TagSync is optional,
not a prerequisite, and no reverse direction is enabled in delivered code.

### Additional source references
- Apache Ranger public REST: https://ranger.apache.org/apidocs/resource_PublicAPIsv2.html
- Upstream REST implementation: https://github.com/apache/ranger/blob/master/security-admin/src/main/java/org/apache/ranger/rest/PublicAPIsv2.java
- Ranger policy shape: https://ranger.apache.org/apidocs/json_RangerPolicyList.html
- Solr cursor pagination: https://solr.apache.org/guide/solr/latest/query-guide/pagination-of-results.html
- ODP Ranger audit reference: https://www.clemlab.com/docs/1.3.2.0/security-reference/ranger-reference
- OM custom properties (2.1.x documentation, verify 2.0.1): https://docs.open-metadata.org/v2.1.x/how-to-guides/guide-for-data-users/custom

## 10. Implementation package and local quick start

Reference implementation for LigaData's Ambari-managed Kerberos Hadoop, Ranger
2.4.0 or ODP Ranger 2.8.0, and OpenMetadata 2.0.1 on Kubernetes (`ometadata`).
Python 3.11+, container Python 3.12. **Staging first; not certified against either
Ranger release or OM 2.0.1.** No production deployment, repository commit, Ranger
write or OpenMetadata-to-Ranger TagSync is included.

### What runs

- `policy`: read each explicitly mapped Ranger service's policies via REST,
  preserve JSON and current version in a separate PostgreSQL registry, identify
  candidate policies and optionally patch sync-owned OM custom properties.
- `audit`: collect Solr audit documents through cursorMark, fixed time windows,
  overlap and deduplication, store pseudonymous event records and publish observed
  authorization-event aggregates. The watermark advances only with committed events.
- `check`: validate inventory offline. The collectors default to **no OM writes**
  but still store data/checkpoints in the integration database. Helm jobs are
  suspended, Airflow DAGs initially paused. No automatic infrastructure changes.

This consolidated reference contains the architecture, deployment, TagSync and acceptance material in sections 6–11.

### Quick start (local, no deployment)

```bash
python3 -m venv .venv
. .venv/bin/activate
pip install -e .
python -m unittest discover -s tests -v
python -m ranger_om.cli check --config config/example.json
```

Unit tests require no installed external dependencies (HTTP doubles);
installation requires network access to your package mirror and GSSAPI build
prerequisites. Debian: krb5-user, libkrb5-dev, gcc, pkg-config.

1. Copy `config/example.json` to a private inventory file. Replace cluster,
   Ranger service names, OM FQNs and resource paths with verified values.
2. Create a separate PostgreSQL database and restricted login; have an
   administrator initialize it with `psql -f sql/001_init.sql`. Grant only
   schema usage and required SELECT/INSERT/UPDATE on its three tables; SELECT on
   view; no access to OM or Ranger internal DB. The schema owner should be separate.
3. Create the listed OM custom properties on each mapped entity type (Table,
   Container, Topic) before applying. Validate GET and PATCH on a disposable asset.
4. Obtain dedicated Kerberos client principals/keytabs and validate SPNEGO
   independently for Ranger Admin and Solr. Supply OM JWT bot and TLS CAs.
5. Run both collectors without write flags, compare database data and
   candidate mappings against the Ranger UI. Only enable publishing after
   acceptance, and use one scheduler (Helm or Airflow).

```bash
# The variables are examples, not real credentials.
export SYNC_CONFIG=/secure/inventory.json
export RANGER_URL=https://ranger-admin.example.com:6182
export SOLR_URL=https://solr.example.com:8983/solr/ranger_audits
export OM_URL=https://om.example.com
export RANGER_CA_FILE=/secure/odp-ca.pem
export SOLR_CA_FILE=/secure/odp-ca.pem
export OM_CA_FILE=/secure/om-ca.pem
# Inject these securely (not shell history): SYNC_DSN, OM_TOKEN,
# AUDIT_USER_HMAC_KEY (>=32 chars); separate environments and keytabs for each.
export KRB5CCNAME=FILE:/tmp/krb5cc_policy
kinit -kt /secure/policy.keytab om-ranger-policy@EXAMPLE.COM
python -m ranger_om.cli policy
kdestroy
export KRB5CCNAME=FILE:/tmp/krb5cc_audit
kinit -kt /secure/audit.keytab om-ranger-audit@EXAMPLE.COM
python -m ranger_om.cli audit
kdestroy
```

After staging validation, `policy --reconcile --apply` publishes candidate
summaries and marks absent policies inactive. **Only use reconciliation with a
complete, validated policy inventory**; empty inventories refuse reconciliation
unless explicitly permitted. This is not an authorization engine. Audit
`--apply` publishes aggregates, not query counts.

### Source tree

| Path | Contents |
|---|---|
| ranger_om/ | HTTP clients, inventory, matching, audit cursor, storage, CLI |
| config/ | Example mapping and custom property checklist |
| sql/ | Initialization, operational queries |
| helm/ | Suspended-by-default, non-root CronJobs |
| airflow/dags/ | Alternative KubernetesPodOperator DAGs |
| ambari/ | Management pack skeleton and Kerberos descriptor |
| scripts/ | Container entrypoint, Ambari discovery, TagSync inspection |
| tests/ | Offline unit tests and optional PostgreSQL smoke |
| docs/ | Design, operational runbook, source findings, acceptance |

### Known limitations

No automatic inventory discovery, effective access calculation, tag-policy
evaluation, Ranger audit REST or HDFS bulk audit reader, security-zone matching,
per-column effective permissions, or history retention automation. SQL mapping
assumes verified slash-separated resource fields. Policy snapshot retains latest
observed JSON, not full historical version history. Solr records are assumed
immutable and unique per cluster; late arrivals outside overlap require
operator-led replay, changed mappings need backfill; audit metrics are observed
counts, not guaranteed full coverage. Policy list completeness and pagination
must be verified in both distro builds. OM extension writes lack distributed
atomicity and may race other writers; assign exclusive ownership to these keys
and retry/reconcile after partial failure.

Docker, Helm, Airflow, Ambari and real REST integration were not run in the
authoring environment. This package is a starting point for an integration
branch in your own project, not a production release.

Companion source archive: [ranger-openmetadata-integration-0.1.0.zip](https://chatgpt.com/library?file_id=libfile_511b2586b5fc8191879b71dbdf6ac43c&account_id=c092cecf-d187-41d6-98ff-d3b3138281f5).

## 11. Acceptance, operational checks and roadmap

### Local authoring checks
- Offline core unittest suite: policy paging, duplicate/pagination rejection,
  wildcard mapping, path boundary, unsupported policy, Solr fixed cursor,
  partial/stalled responses, event normalization, OM dry-run and narrow PATCH.
- Python compile checks (not dependency imports); JSON/XML parse and shell syntax.
- No Docker daemon, helm, psql, Airflow or Ambari runtime in authoring environment.
  No live Ranger, Solr, OM or Kerberos request made. Version compatibility is
  targeted, not certified. See test output in validation.txt.

### Required end-to-end tests (repeat two Ranger versions)
| Test | Pass criterion |
|---|---|
| TLS + KDC | dedicated principals and bot tokens, CA hostname verification, no redirects |
| Pagination | REST list count and IDs match administrator-controlled inventory spanning pages |
| Roles/visibility | dedicated account sees all approved services, no write access; partial visibility blocks approval |
| Inventory | FQNs resolve uniquely; wildcard and HDFS recursive boundary reviewed in UI |
| Deny exceptions/zones/tag policies | raw policy retained, unsupported counted; no entitlement claims |
| Policy deletion | staging delete one test policy, reconcile marks inactive, OM candidate count updates |
| Empty inventory | refuses reconciliation by default |
| OM custom fields | existing unrelated extension preserved; PATCH works for Table/Container/Topic |
| Fail OM PATCH | data remains re-collectable; rerun converges, inspect partial changes |
| Solr schema | stable unique ID, exact result encoding, timestamps, event_count |
| Audit overlap | repeated event ID yields one DB row; event_count applied once |
| Late arrival | inside overlap caught; outside overlap detected by reconciliation |
| Malformed/partial Solr response | transaction rolled back, watermark unchanged |
| Unmapped audit | preserved in restricted DB, not counted against arbitrary asset |
| Unique users | verify seven days by actual distinct key, not summed daily |
| Simultaneous collectors | PostgreSQL lock prevents concurrent operation on same task/cluster |
| Keytab and token rotation | repeat with new credentials; no secret exposure or lost audit cursor |
| Security | no Ranger mutations; OM writer limited to expected asset metadata; no excessive audit exposure |

### Optional PostgreSQL smoke
Use a disposable database and set SYNC_DSN (TLS in remote deployments).
```bash
psql "$SYNC_DSN" -f sql/001_init.sql
python -m unittest discover -s tests -p 'test_postgres.py' -v
```
Smoke uses rollback and random cluster scope. It is skipped without SYNC_DSN.
Run before enabling schedulers; test actual image, Helm rendering, Kube security,
Airflow import, Ambari integration and live connectors separately.

### Recorded local test output

```text
test_cursor (test_core.AuditTest.test_cursor) ... ok
test_normalization (test_core.AuditTest.test_normalization) ... ok
test_partial_fails (test_core.AuditTest.test_partial_fails) ... ok
test_stalled_fails (test_core.AuditTest.test_stalled_fails) ... ok
test_window (test_core.AuditTest.test_window) ... ok
test_http_rejected (test_core.ClientTest.test_http_rejected) ... ok
test_ignored_paging_fails (test_core.ClientTest.test_ignored_paging_fails) ... ok
test_om_create_extension (test_core.ClientTest.test_om_create_extension) ... ok
test_om_dry_run (test_core.ClientTest.test_om_dry_run) ... ok
test_om_no_change (test_core.ClientTest.test_om_no_change) ... ok
test_om_patch_narrow (test_core.ClientTest.test_om_patch_narrow) ... ok
test_policy_paging (test_core.ClientTest.test_policy_paging) ... ok
test_redirect_rejected (test_core.ClientTest.test_redirect_rejected) ... ok
test_wrong_service_fails (test_core.ClientTest.test_wrong_service_fails) ... ok
test_audit_mapping (test_core.MappingTest.test_audit_mapping) ... ok
test_hdfs_boundary (test_core.MappingTest.test_hdfs_boundary) ... ok
test_hive_wildcard_column_candidate (test_core.MappingTest.test_hive_wildcard_column_candidate) ... ok
test_inventory (test_core.MappingTest.test_inventory) ... ok
test_longest_hdfs (test_core.MappingTest.test_longest_hdfs) ... ok
test_summary_disabled (test_core.MappingTest.test_summary_disabled) ... ok
test_unsupported (test_core.MappingTest.test_unsupported) ... ok
test_idempotency_and_checkpoint (test_postgres.PostgresSmoke.test_idempotency_and_checkpoint) ... skipped 'requires disposable PostgreSQL with initialized schema'

----------------------------------------------------------------------
Ran 22 tests in 0.002s

OK (skipped=1)
JSON and XML parse checks passed
Shell syntax checks passed; Python compile checks passed.
Helm/Docker/PostgreSQL/live connectors not executed; optional DB smoke skipped.
```

### Suggested staged delivery plan

| Phase | Work | Illustrative duration |
|---|---|---|
| Foundation | Verify Ranger/Solr/OM authentication, inventory, CA trust and metadata permissions | 1–2 weeks |
| Policy | REST collector validation, resource mapping, custom property publishing | 1–2 weeks |
| Audit | Incremental collection, checkpoint, dashboards and historical validation | 1–2 weeks |
| Ambari/K8s | Stack-specific mpack wiring, identity provisioning, CronJob or Airflow operations | 1–2 weeks |
| Optional TagSync | Verify Clemlab package source and OM 2.0.1 compatibility, then controlled enforcement tests | 1–3 weeks |
| AI governance | Add contextual MCP tools with authoritative user-entitlement checks | 1–2 weeks |

These are planning estimates, not vendor commitments. The source package includes only the policy/audit implementation; other ODP connectors, HDFS historical reader and OM-to-Ranger tag writer are design proposals, not implemented features.

### AI governance and MCP context

A proposed MCP gateway can provide search_dataset, get_dataset_lineage, get_dataset_security_context, get_dataset_ranger_policies and get_dataset_audit_summary. Effective entitlement evaluation must happen through the authoritative Ranger policy engine or protected query service using the requesting user's identity; never authorize using cached OM metadata alone.

## 12. References and limitations

Public reference links from the preceding investigation:

- [Clemlab ODP roadmap](https://www.clemlab.com/roadmap)
- [ODP 1.3.2.0 release notes](https://www.clemlab.com/docs/1.3.2.0/release-notes/descriptions-new-features/)
- [ODP 1.3.2.0 component versions](https://www.clemlab.com/docs/1.3.2.0/release-notes/component-versions/)
- [ODP platform overview](https://www.clemlab.com/docs/1.3.2.0/concepts/platform-overview)
- [ODP Ranger reference](https://www.clemlab.com/docs/1.3.2.0/security-reference/ranger-reference)
- [Apache Ranger public REST API](https://ranger.apache.org/apidocs/resource_PublicAPIsv2.html)
- [Apache Ranger source repository](https://github.com/apache/ranger)
- [RANGER-4978 OpenMetadata TagSync feature proposal](https://issues.apache.org/jira/browse/RANGER-4978)
- [Ranger PR #544 — closed without merge](https://github.com/apache/ranger/pull/544)
- [FPT Cloud OM-to-Ranger TagSync reference implementation](https://docs.fptcloud.com/docs/fpt-data-platform/ranger/tag-sync/)
- [Solr cursor pagination](https://solr.apache.org/guide/solr/latest/query-guide/pagination-of-results.html)
- [OM Hive connector, v2.1.x](https://docs.open-metadata.org/v2.1.x/connectors/database/hive)
- [OM OpenLineage, v2.1.x](https://docs.open-metadata.org/v2.1.x/how-to-guides/data-lineage/openlineage)
- [OM custom properties, v2.1.x](https://docs.open-metadata.org/v2.1.x/how-to-guides/guide-for-data-users/custom)

The Clemlab source assessment is based on the publicly retrieved documentation and upstream issue/PR records, not installed package inspection. Exact implementation provenance and release compatibility remain unverified. All sample hostnames, realm names, IDs, resource paths and policy examples are placeholders or illustrative. User-specific live credentials are intentionally omitted. No deployment or repository commit was performed. The 21 passing unit tests used offline test doubles; the optional PostgreSQL test was skipped, and live connectivity, Helm rendering, image build, Airflow import and Ambari installation remain to be validated.

**Recommended next step:** run the source package in a disposable staging environment with read-only Ranger/Solr and OM identities, compare the results with actual administrative inventories, and enable OM writes only after acceptance. Keep TagSync separate from the policy/audit workstream.

