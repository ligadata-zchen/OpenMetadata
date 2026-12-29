# Architecture and security model

## Logical topology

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

## Resource resolution contract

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

## Audit consistency and privacy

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

## Data model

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
