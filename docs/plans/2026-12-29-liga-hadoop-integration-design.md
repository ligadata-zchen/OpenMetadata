# Hadoop (Cloudera / ODP / LDP) in OpenMetadata — Investigation & Integration Plan

| | |
|---|---|
| Status | IN PROGRESS — scope confirmed 2026-12-29 (§4b); H0–H4 implemented (§10) |
| Date | 2026-12-29 |
| Branch | `feature/liga-ldp`, based on `feature/liga-aifabric-mlflow` (OpenMetadata `2.1.2` + Liga) |
| Reference | POC `ligameta-poc/ldp/` (`catoldp/`, `CATOLDP_HADOOP_DESIGN.md`, `Ambari_OpenMetadata_Design.md`), `ligameta-poc/pySpark/`, `ligameta/docs/LDP_INTEGRATION_DESIGN.md` |
| Related | [Liga-DI / Liga-BSL](2026-12-17-liga-di-bsl-pipeline-connectors-design.md) (`locationId`, landing-zone containers) · [AI Fabric](2026-12-28-liga-aifabric-jupyterhub-design.md) (`hbase:` / `hive:` data references) |

## 1. Goal

Most customers keep their data in Hadoop (Cloudera CDP/CDH, ODP, LDP): HDFS for files, Hive for
tables, HBase for key-value data, Spark for processing, Ranger for access control, often Kerberos
everywhere. This plan catalogs those systems in OpenMetadata, using native connectors where they
work and Liga connectors where 2.1.2 has gaps. It joins the result with the Liga-DI/BSL and AI
Fabric lineage that already exists.

## 2. What OpenMetadata 2.1.2 offers (from the code)

| Area | Support | Evidence and gaps |
|---|---|---|
| **Hive** | Supported | `hiveConnection.json`. Auth: NONE, LDAP, KERBEROS, GSSAPI, NOSASL, BASIC, JWT, PLAIN, CUSTOM. `kerberosServiceName`. Transport `hive`, `hive+http`, `hive+https` (Knox). Optional **direct metastore** (MySQL or Postgres), which replaces HiveServer2 when set. Extracts tables, columns, comments, views, partition keys; profiler; sample data; dbt. **View lineage only**: no query-log lineage, no usage. |
| **Impala** | Supported | Same shape as Hive (NOSASL, PLAIN, GSSAPI, LDAP, JWT). No metastore option. |
| **HDFS** | **Absent** | Storage types are only S3, ADLS, GCS and CustomStorage. Datalake configs cover S3, Azure and GCS (a docstring mentions HDFS, but there's no code). No WebHDFS client anywhere. |
| **HBase / Phoenix / Kudu** | **Absent** | No connector. Iceberg and Delta appear only as table types read through Trino, Presto or Glue. |
| **Spark** | Push only | Service type `Spark` is "pushed by the Spark Agent; pull-based extraction not supported". The server endpoint `POST /api/v1/openlineage/lineage` (and `/batch`) takes OpenLineage events from the Spark listener. The OpenLineage pull connector reads from Kafka or Kinesis. Spline reads jdbc and dbfs paths only. |
| **Paths in Spark lineage** | Partial | `OpenLineageDatasetNameNormalizer` maps Hive warehouse paths `…/<db>.db/<table>` to the Hive table. Containers resolve only for `gs://, s3://, s3a://, abfss://, abfs://, wasbs://, adl://`; **`hdfs://` is not resolved**, and containers are never created. The Python OpenLineage connector also can't resolve HDFS locations. |
| **Ranger** | **Registry only** | Security service type `Ranger` (`rangerConnection.json`): Admin URL and basic auth (no Kerberos). Java resource `/v1/services/securityServices`. The ingestion base `security_service.py` has `children=[]`, and **no Ranger source exists**. Nothing is ingested and nothing is pushed back. |
| **Atlas** | Supported, limited | Atlas metadata connector: tables of one Atlas `entity_type` (e.g. `hive_table`) with columns, classifications as OM tags, topics, and table-to-table lineage through Atlas processes. Basic auth only. |
| **Kerberos** | Partial | Only Hive, Impala, Teradata and Kafka have Kerberos fields. **No connector takes a principal or keytab**, and there is no kinit helper: a valid ticket must already be in the runner's credential cache. |

## 3. What the POC built (`ligameta-poc/ldp`, `pySpark`)

| Piece | What it does | Carry over |
|---|---|---|
| `ambari.py` | Ambari REST, read-only: cluster, services, config keys from an allowlist with secrets dropped, NameNode HA, Ranger URL, HTTP auth mode | As **discovery** for test connection and prefilled settings (§5.6) |
| `kerberos.py` | `kinit -kt` into a private ticket cache; renews after 20 h | Into the shared layer (§5.1) |
| `hdfs_browser.py` | WebHDFS: SPNEGO or simple auth, NameNode HA failover, safe paths, dataset detection (parquet / partitioned / data) | Into Liga-HDFS (§5.2), **read-only**: the POC `write()` used for Livy staging is not ported |
| `preview.py` | Detects format by magic bytes (LDP writes Parquet as `.dat`); reads the Parquet/ORC footer and first row group through a seekable WebHDFS file; partition columns from `k=v` | Schema → container `dataModel`; preview is on demand only, never stored |
| `hbase_browser.py` | HBase layout read from HDFS (`<rootdir>/data/<ns>/<table>/<region>/<cf>`), since there is no HBase REST server | Liga-HBase (§5.4) |
| `om_publish.py` | HDFS folder → **Table** in DatabaseService `ldprod_hadoop_hdfs`, so OpenLineage events land on it; `locationId` | Replaced by Containers (§4, D2); naming kept as an alias where events already depend on it |
| `ranger.py` | Ranger Admin REST, read-only (`/service/public/v2/api/service`, `/policy`); access, masking and row-filter policies matched to Hive, HDFS and HBase entities; writes a managed block into the table description; flags "PII columns with no masking" | Liga-Ranger (§5.5), writing to properties and tags instead of descriptions |
| `pySpark/` | OpenLineage Spark listener (HTTP to `/api/v1/openlineage/lineage`, namespace `ldprod_hadoop`); manual workarounds: pre-register HDFS datasets, create the pipeline service | §5.3; the workarounds go away with the `hdfs://` fix |
| `Ambari_OpenMetadata_Design.md` | Target: Ambari bridge, connector matrix, Ranger modes Observe → Govern → Manage, policy writes through approval states | Kept as the long-term direction; this plan delivers Observe and Govern |

**Security note:** the POC keeps real service keytabs and `krb5.conf` under `ldp/security/` (and
SSH keys under `ldp/ssh/`). None of it is copied into this repo, images or docs. Keytabs reach
the runner only as Kubernetes secrets (§5.1).

## 4. Decisions

| # | Decision | Why |
|---|---|---|
| D1 | **Hive and Impala: native connectors**, no Liga fork | They cover tables, partitions, views, profiler and Kerberos. The only gap is the ticket (§5.1) |
| D2 | **HDFS folders become Containers** in a new `LigaHDFS` storage service, not Tables | In OpenMetadata a Container is a path in an object store, which is exactly what an HDFS folder is. It matches what Liga-DI/BSL already publish for landing zones (`fs`/`hdfs` → containers). The POC's table mapping was a workaround for the OpenLineage receiver, fixed in D4 |
| D3 | **Kerberos via a ticket renewer, not a keytab in the connection** | The keytab is a file secret. A sidecar (or an init step in the Liga sources) runs `kinit -kt` from a mounted Kubernetes secret into a shared ticket cache, which also serves the native Hive, Impala and Kafka connectors. Connections name only the principal and keytab path |
| D4 | **Small server patch: resolve `hdfs://` in OpenLineage** to Liga-HDFS containers (by `fullPath`, then `locationId`), keeping the Hive warehouse mapping | Spark lineage then lands on HDFS containers and Hive tables with no pre-registration; it's one set entry plus a lookup in `OpenLineageDatasetNameNormalizer` / `EntityResolver` |
| D5 | **Ranger: a `LigaRanger` metadata service** (like Atlas), leaving the native `Ranger` security type untouched — *revised 2026-12-29: OpenMetadata 2.1.2 runs no agent for security services (no Agents tab, no workflow source config for `SecurityMetadata`)* | Native Ranger is a stub (no source, basic auth only). A Liga type matches the Liga-* pattern, adds Kerberos/SPNEGO, and survives upstream upgrades. If upstream later ships a Ranger source, we compare and migrate |
| D6 | **Ranger is read-only first** (Observe, then Govern via tags); no policy writes | Policies stay owned by Ranger admins. Writing policies needs approvals and race handling (POC target design, mode 3), which is later work |
| D7 | **One owner per entity** | Hive tables belong to the native Hive connector. Liga-HDFS owns HDFS containers. Liga-Ranger only adds properties, tags and lineage-free evidence. Atlas is used only where a customer has no direct Hive access, and never together with the Hive connector on the same tables |

## 4b. Scope confirmed with the user (2026-12-29)

| # | Answer | Effect on the plan |
|---|---|---|
| A1 | Almost all customers run **Ambari** | Ambari discovery moves from optional H5 into the core (H0/H1). Cloudera Manager is dropped from scope (later, on demand) |
| A2 | HDFS roots are **browsable and configurable in the UI**, default **`/user/ldprod/`** | Liga-HDFS gets a folder picker on `hdfsRoots`, reusing the Liga browse automation (`LIGA_SOURCE_BROWSE`, `LIST_FOLDER`, `PREVIEW`) and the existing `LigaSourcePicker` UI |
| A3 | **Kerberos is always on** | Every Liga Hadoop connection (HDFS, HBase, Ranger, Ambari discovery) authenticates with Kerberos/SPNEGO; no simple or basic auth modes. Ranger and Ambari accept SPNEGO, with basic auth only where an endpoint has no SPNEGO (logged) |
| A4 | New branch **`feature/liga-ldp`** from `feature/liga-aifabric-mlflow` | Plan and implementation live there |

## 4a. Ranger vs OpenMetadata governance terms

| Ranger | OpenMetadata | Mapping in Liga-Ranger |
|---|---|---|
| Service (`cm_hive`, `cm_hdfs`, `cm_hbase`) | Database / storage service | Configured mapping: Ranger service → OM service (`Cato_Hive`, `ldprod_hdfs`, `ldprod_hbase`) |
| Resource policy (db / table / column, path, hbase table) — allow / deny items | — (OM's own Policies and Roles control access to **OpenMetadata**, not to Hadoop) | Evidence on the matched entity: custom property `rangerPolicies` (id, name, version, access types, groups/users, zone), never applied to OM access control |
| Masking policy (column) | Column tag | Column gets tag `Ranger.Masked` (+ mask type in `rangerPolicies`) |
| Row-filter policy | — | Table gets tag `Ranger.RowFiltered` + filter in `rangerPolicies` |
| Tag service / tag-based policy (Atlas or TagSync tags such as `PII`) | Classification + Tag | Ranger tags become classification `RangerTag`; tag-based policies are listed on every entity carrying that tag |
| Security zone | Domain (closest) | Recorded on evidence; optional mapping zone → domain later |
| Audit (access logs in Solr) | — | Out of scope (volume); later as usage, if wanted |

**Governance checks** (agent warnings plus a `rangerFindings` property): sensitive columns (OM tags
`PII.*`, `PersonalData.*`) with no masking policy; tables with no policy at all; policies matching
no cataloged entity (stale).

## 5. Components

### 5.1 Shared layer `liga_hadoop/` (H0)
- `kerberos.py`: kinit from a keytab path into a private ticket cache, renewal, `KRB5CCNAME`; used by Liga sources and by test connection. Ported from the POC.
- `webhdfs.py`: a read-only WebHDFS/HttpFS client (LISTSTATUS, GETFILESTATUS, GETCONTENTSUMMARY, OPEN with offset and length). SPNEGO (requests-kerberos) only, NameNode HA list with failover, Knox base path, SSL. If the cluster still runs `simple` HTTP auth, SPNEGO negotiation is skipped by the server; the connector warns and recommends enabling SPNEGO in core-site.
- `formats.py`: magic-byte detection; Parquet/ORC/Avro schema from the footer (pyarrow over a seekable reader); CSV sniffing.
- Shared connection definition `liga/kerberosAuth.json` (A3, always required): `principal`, `keytabPath` (mounted secret), `krb5ConfPath` (default `/etc/krb5.conf`), optional `realm`; no simple or basic modes.
- `ambari.py` (A1): read-only Ambari REST with SPNEGO, ported from the POC (allowlisted config keys, secrets dropped): NameNode HA addresses and nameservice, HttpFS/Knox, `hbase.rootdir`, Ranger Admin URL, realm, WebHDFS HTTP auth mode.
- Deployment: a `kerberos-renewer` sidecar in the ingestion runner and job pods (Helm values) mounting the keytab secret and sharing the ticket cache. This also gives the native Hive connector its ticket.

### 5.2 Liga-HDFS — storage service `LigaHDFS` (H1)
- Connection: **Ambari URL + cluster** (the source of NameNode HA addresses; manual NameNode/HttpFS URLs as override), Kerberos (5.1), **`hdfsRoots`** (default `["/user/ldprod/"]`), depth limit, include/exclude patterns, dataset detection on/off.
- **Root picker in the UI (A2)**: **Discover** fills the NameNode settings from Ambari; **Browse** on `hdfsRoots` lists folders through the Liga browse automation (`LIST_FOLDER` runs on the ingestion runner with the Kerberos ticket, starting at `/user/ldprod/`, one level per click, showing dataset detection); **Preview** reads the schema and ten rows of a dataset folder (`PREVIEW`, nothing stored). Selected folders are stored as paths, as for the DSL volume picker.
- Entities: a Container per root and per **dataset folder** (a folder with data files, or partitioned `k=v` subfolders: one container, partition keys recorded; partition folders are not separate containers). Fields: `fullPath` (`hdfs://<nameservice>/path`), `size`, `numberOfObjects`, `fileFormats`, `dataModel` (columns from the footer, partition columns flagged), `sourceUrl` (NameNode UI). Custom property `locationId`, computed the same way as in Liga-DI, so DSL lineage and HDFS containers meet.
- Not cataloged: individual files, `.`/`_`/`$` names, temp folders. Stale folders are soft-deleted like pipelines.
- Test connection: CheckAccess (LISTSTATUS on the first root), ListRoots, ReadSchema (one footer), Kerberos (ticket valid).
- **Liga-DI/BSL alignment**: today they publish landing zones into a CustomStorage service (`Flare4_LZ`). When `storageServiceName` names a Liga-HDFS service, they reuse its containers (create-or-patch by `locationId`) instead of creating duplicates.

### 5.3 Spark lineage (H2)
- Customer jobs: the OpenLineage Spark listener with HTTP transport to `/api/v1/openlineage/lineage` (proven in the POC); the token comes from env vars, never `--conf`. A `spark-defaults` snippet plus the jar in the cluster's Spark lib; namespace → service mapping set to the Hive and Liga-HDFS services.
- Server patch (D4): `hdfs://` in container resolution, by `fullPath` prefix (longest match: a file maps to its dataset container), then `locationId`. Keeps the warehouse → Hive table mapping. Java unit tests plus an IT for an event that reads Hive and writes an HDFS path.
- Check in 2.1.2: auto-creating the `Spark` pipeline service (the POC hit an `updatedAt` NOT NULL bug on 2.0.x).
- Alternative for clusters that already ship events to Kafka: the native OpenLineage pull connector (no server change needed for the Kafka part).

### 5.4 Liga-HBase — database service `LigaHBase` (H3)
- Discovery from the HDFS layout (POC); no HBase REST/Thrift needed. Optional HBase REST client where one is installed.
- Mapping: namespace → schema, table → Table (`tableType` Regular), column families → columns (type `MAP`/`BINARY`). Qualifiers become child columns only when declared in a configured schema file (dynamic qualifiers are never guessed). Size and region count in properties.
- Resolves the AI Fabric `hbase:ns:table` references and Hive-over-HBase tables (Hive storage handler → lineage edge).

### 5.5 Liga-Ranger — metadata service `LigaRanger` (H4)
- Connection: Ranger Admin URL (or from Ambari discovery), Kerberos/SPNEGO as an Auditor principal (A3), Ranger service → OM service mapping, policy types (access, masking, rowfilter, tag), zone filter, governance checks on/off.
- Reads, read-only: `/service/public/v2/api/service`, `/service/public/v2/api/policy?serviceName=`, tag service definitions and tag-based policies; Ranger version.
- Writes to OpenMetadata (§4a): custom properties `rangerPolicies` (JSON string, managed wholly by the agent) and `rangerFindings` on tables, columns, containers and HBase tables; tags `Ranger.Masked`, `Ranger.RowFiltered`, `RangerTag.<name>`; policy counts on the security service. It never edits descriptions, owners or user tags.
- Matching: Hive resource globs (db, table, column, with `*` and excludes) → Hive tables; HDFS path policies (recursive) → Liga-HDFS containers by `fullPath` prefix; HBase table globs → Liga-HBase tables. Capped per policy, with a warning when a glob matches too much.
- Test connection: CheckAccess (service list), GetPolicies (count for one mapped service), ResolveMapping (mapped OM services exist).
- Later (Govern+, opt-in): OM classification → Ranger tag through Atlas/TagSync (POC "F7"), so tag-based policies follow OM governance. Policy writes (Manage) stay out of scope (D6).

### 5.6 Ambari discovery (core, A1)
- Not a service: the shared `ambari.py` (5.1) behind a **Discover** action in the Liga-HDFS, Liga-HBase and Liga-Ranger forms and in their test connections. It prefills NameNode HA URLs, nameservice, HttpFS/Knox, `hbase.rootdir`, Ranger Admin URL and realm. Allowlisted keys only, secrets dropped (POC rule). Cloudera Manager: out of scope until a customer needs it.

## 6. Phases

| Phase | Deliverable | Done when |
|---|---|---|
| H0 | `liga_hadoop` layer (Kerberos, WebHDFS, formats, Ambari) + Kerberos sidecar (Helm) + guide | Native Hive connector ingests a Kerberized Hive with the sidecar ticket; Ambari discovery returns the NameNode HA pair; WebHDFS LISTSTATUS works with a ticket |
| H1 | Liga-HDFS (schema, client, source, test connection, Discover / Browse / Preview in the UI, tests) | From the form: Discover from Ambari, browse from `/user/ldprod/`, select folders; the agent catalogs them as dataset containers with schema and `locationId`; rerun creates no new versions; Liga-DI reuses the containers |
| H2 | OpenLineage `hdfs://` server patch + Spark listener guide | The POC `agg_job_lineage.py` gives Hive table → Spark pipeline → HDFS container lineage with no manual registration |
| H3 | Liga-HBase | Namespaces and tables cataloged; `hbase:` references and Hive-over-HBase resolve |
| H4 | Liga-Ranger (Observe + Govern tags) | Policies attached to Hive/HDFS/HBase entities; masking/row-filter tags; PII-without-masking findings; reruns idempotent |

Order: H0 → H1 → H2 (the largest lineage payoff) → H4 (governance) → H3. Ambari discovery is part of H0/H1 (A1).

## 7. Testing

- Unit tests against fakes at the HTTP boundary: WebHDFS (LISTSTATUS, OPEN with ranges, StandbyException failover), Ranger Admin (policies of each type, globs, tags), Ambari — shaped like captured responses, with no hostnames or secrets in fixtures.
- Real Parquet/ORC/`.dat` footers as small fixtures.
- Java: normalizer and resolver unit tests plus an OpenLineage IT (`openmetadata-integration-tests`), owned in the impact map.
- Live, read-only, always with a Kerberos ticket: LDP dev cluster via Ambari (discovery, browse from `/user/ldprod/`), then Ranger with an Auditor principal.

## 8. Risks and open questions

| Risk / question | Mitigation / to ask |
|---|---|
| WebHDFS on LDP runs `simple` HTTP auth today, while the connectors always use Kerberos (A3) | Ask the cluster admin to enable SPNEGO in core-site; until then the connector warns that the server did not verify the ticket |
| Keytab handling | Kubernetes secret mounted only into runner and job pods; principal with read-only HDFS and Hive rights; never in connection JSON, images or the repo |
| Catalog size (millions of HDFS folders) | Explicit roots, depth limit, dataset detection; GETCONTENTSUMMARY only on dataset folders |
| Overlapping writers (Hive connector, Atlas, OpenLineage, Liga-DI) | D7 ownership; `locationId` and create-or-patch |
| Ranger version differences (CDP 7.x Ranger 2.x, ODP/LDP) | Use the public v2 API only; record the version |
| Which customers run Atlas or Knox? (Ambari: almost all, A1) | Decides whether Atlas is used anywhere and whether Knox URLs are needed |
| HBase schema source for qualifiers | Optional schema file; otherwise families only |

## 9. File inventory (planned)

```
ingestion/src/metadata/ingestion/source/liga_hadoop/{kerberos,webhdfs,formats,ambari}.py
ingestion/src/metadata/ingestion/source/storage/ligahdfs/{client,mapping,metadata,connection,service_spec}.py
ingestion/src/metadata/ingestion/source/database/ligahbase/...
ingestion/src/metadata/ingestion/source/security/ligaranger/{client,matching,mapping,metadata,connection,service_spec}.py
openmetadata-spec/.../connections/{storage/ligaHDFSConnection,database/ligaHBaseConnection,security/ligaRangerConnection,liga/kerberosAuth,liga/ambariDiscovery}.json
openmetadata-spec/.../entity/automations/ligaSourceBrowseRequest.json   (HDFS folder browse / preview, DISCOVER action)
ingestion/src/metadata/automations/liga_browse.py                        (HDFS + Ambari handlers)
openmetadata-spec/.../entity/services/{storageService,databaseService,securityService}.json   (new types)
openmetadata-service/.../openlineage/OpenLineageDatasetNameNormalizer.java, OpenLineageEntityResolver.java   (hdfs://)
openmetadata-service/.../testConnections/{storage/ligaHDFS,database/ligaHBase,security/ligaRanger}.json
openmetadata-ui/... icons, loaders, docs panels, regenerated types
deployment: kerberos-renewer sidecar values, Spark OpenLineage guide
```
Type names follow the `<type>Connection` rule found on 2026-12-29: type `LigaHDFS` → `ligaHDFSConnection.json` /
`LigaHDFSConnection`, `LigaHBase` → `ligaHBaseConnection`, `LigaRanger` → `ligaRangerConnection`.

## 10. Progress

### H0 — shared layer (2026-12-29)

- `liga_hadoop/kerberos.py`: kinit from a keytab into a private ticket cache (renewed every 8 h), or the runner's
  ticket (`KRB5CCNAME`) when no keytab is set; SPNEGO auth from that cache (`requests-gssapi`, per-cache credentials,
  nothing process-wide except a non-default `KRB5_CONFIG`).
- `liga_hadoop/webhdfs.py`: read-only client on `requests` (LISTSTATUS, GETFILESTATUS, GETCONTENTSUMMARY, OPEN with
  ranges), NameNode HA failover remembering the active NameNode, Knox/HttpFS bases, `pseudo_user` for clusters whose
  HTTP filter runs `simple`.
- `liga_hadoop/formats.py`: format by magic bytes, Parquet/ORC footer schema over ranged reads, folder classification
  (dataset / partitioned / folder), partition values.
- `liga_hadoop/ambari.py`: discovery (NameNodes with started ones first, nameservice, HBase root, Ranger URL, realm,
  security and WebHDFS HTTP auth), allowlisted non-secret keys only; SPNEGO or an Ambari user.
- Schemas `connections/liga/kerberosAuth.json`, `connections/liga/ambariConfig.json`; extra `liga-hadoop`
  (`requests-gssapi`, pyarrow) in `setup.py`.
- Deployment: [Kerberos guide](../liga-ldp-kerberos.md). **D3 refined**: production Airflow already runs the chart's
  Kerberos sidecar / init containers, so the default is to reuse that ticket (Keytab Path empty); a dedicated
  read-only principal is a mounted secret. No new sidecar. Local: `LIGA_KERBEROS=1 scripts/liga/dev-stack.sh up`.
- Tests: 22 unit tests (fake kinit/klist, WebHDFS with a standby NameNode and real Parquet bytes, Ambari).
- **Live, read-only (LDP-4.1.4)**: Ambari discovery — Kerberos cluster, 19 services (incl. Ranger, Atlas, Knox, HBase,
  Spark), 2 NameNodes, nameservice, HBase root, Ranger URL, realm; WebHDFS HTTP auth `simple` (flagged).
  `/user/ldprod/`: 17 folders → 4 datasets (3 CSV, 1 Parquet: 58 columns from the footer), 9 plain folders.
  Not yet live: SPNEGO itself (needs an image with `gssapi`; LDP's HTTP filter is `simple` today) and kinit with the keytab.

### H1 — Liga-HDFS (2026-12-29)

- Storage service type `LigaHDFS` (`connections/storage/ligaHDFSConnection.json` → `LigaHDFSConnection`): Ambari or
  NameNode URLs, Kerberos (required), `hdfsRoots` (default `/user/ldprod/`), `maxDepth` (3), `readSchema`, SSL,
  `containerFilterPattern`. Test connection: CheckAccess (ticket + listing), ListFolders, ReadSchema.
- Source `storage/ligahdfs/`: breadth-first scan per root (datasets = folders with data files, or only `key=value`
  sub-folders; at most 5000 per root); containers for the root, the folders on the way, and each dataset — format,
  Parquet/ORC columns from one footer, partition keys as columns, size and file count, `fullPath`
  `hdfs://<nameservice>/<path>`, NameNode UI link, `locationId` = FNV-1a of `hdfs::<path>`, `ligaSource`.
  An unreadable folder marks the listing incomplete, so no container is deleted that run. Tar archives are
  recognised (`ustar`) and cataloged without a schema.
- **Folder picker**: the Liga browse automation now carries storage connections — request `serviceType`, `connection`
  oneOf pipeline | storage (the server types it from the connection type, never trusting the client), item kind
  `dataset` with `partitionKeys`. `LIST_FOLDER` starts at the first configured folder (`/user/ldprod/`), marks
  datasets; `PREVIEW` shows format, columns and the first rows (row groups over 16 MB are not read); nothing stored.
  UI: `hdfsRoots` uses the existing `LigaSourcePicker`; HDFS paths navigate up to `/`.
- Server: browse converter and `WorkflowResource` take the service category from the request (secrets of a stored
  storage service supplied like a pipeline's); `LigaHDFSConnection.sslConfig` in `NestedConfigClassConverter`.
- `uv.lock` updated for the `liga-hadoop` extra (H0 left it stale); `liga-hadoop` stays out of `all-dev-env` / `slim`,
  so only the image build compiles `gssapi`.
- Tests: Python 15 Liga-HDFS (source, picker, connect, checks) + shared fakes; Java 38 converter tests (new: an HDFS
  browse request is a typed storage connection whatever `serviceType` the client sends); UI 3 new picker/API tests.
- **Live, read-only (LDP-4.1.4)**: kinit with the real keytab + Ambari in 1.6 s; `/user/ldprod/` depth 3 → 60 datasets
  in 14 s, 0 errors (8 Parquet with schemas up to 58 columns, 10 text, 40 tar archives); picker lists 13 items
  (4 datasets); Parquet preview with columns and rows. Not yet: an agent run on an image with this branch.
- Liga-DI/BSL reuse of Liga-HDFS containers and the Ambari **Discover** button: done, see below.

### H3 — Liga-HBase (2026-12-29)

- Database service type `LigaHBase` (`connections/database/ligaHBaseConnection.json`): Ambari or NameNode URLs, Kerberos,
  `hbaseRootDir` (default from Ambari `hbase.rootdir`, `hdfs://` URIs accepted), `databaseName` (`hbase`),
  `includeSystemNamespace` (false). Test connection: CheckAccess, GetNamespaces, GetTables.
- Source `database/ligahbase/` on `CommonNoSQLSource`: reads `<rootdir>/data/<ns>/<table>/<region>/<family>` over WebHDFS
  (no HBase REST/Thrift); namespace → schema, table → table with `rowkey` (BINARY) + one MAP column per column family,
  region count / size / HDFS folder in the description, `locationId` (FNV-1a of `hdfs::<table folder>`), `ligaSource`.
- The cluster connection (ticket, Ambari, NameNodes, WebHDFS) moved to `liga_hadoop/access.py`, shared with Liga-HDFS.
- Tests: 8 (layout, source, connect, checks). **Live (LDP-4.1.4)**: root from Ambari, 2 namespaces, 5 tables, 12 column
  families in 4.5 s.

### H4 — Liga-Ranger (2026-12-29)

- **Metadata** service type `LigaRanger` (`connections/metadata/ligaRangerConnection.json`; see D5): Ranger Admin URL
  (`hostPort`), Kerberos (SPNEGO) or an Auditor user, `hiveServiceNames` / `hdfsServiceNames` / `hbaseServiceNames`,
  `rangerServiceFilterPattern`, `governanceChecks`. Test connection: CheckAccess, GetPolicies, CheckServices.
- Source `metadata/ligaranger/` (a plain `Source`, like Atlas): enabled policies of the Ranger hive / hdfs / hbase services
  → matched (`matching.py`: Hive db/table/column globs with excludes, HBase `ns:table` / column families, recursive HDFS
  paths; url / udf / tag policies match nothing; no cap — a `*` policy covers the whole catalog) → per entity one
  `PatchRequest` only when its Ranger state changed: `rangerPolicies` / `rangerFindings` (markdown custom properties on
  Table and Container), `Ranger.Masked` (columns) / `Ranger.RowFiltered` (tables); other tags, descriptions and owners kept;
  state written by an earlier run is removed when no policy covers the entity any more. Sensitive = `PII.Sensitive`,
  `PersonalData.*`.
- Tests: 16 (client, matching, evidence incl. idempotency and clean-up, source, connection).
- **Not verified live**: Ranger Admin rejects the Ranger user in `.env.local` (401/403; the POC also left Ranger
  credentials pending), and SPNEGO needs `gssapi`, which builds only in the image (no Kerberos headers on this machine).
  Next: an Auditor account, or a test from an image built from this branch.
- Open: tag-based policies (Ranger tag service) are read but not mapped; Ranger Discover from Ambari.

### `locationPath` and the Ambari Discover button (2026-12-29)

- **`locationPath`** (string custom property on Table and Container): the folder path of the physical location with no
  scheme or host (`hdfs://ldpns/user/ldprod//cdr/` → `/user/ldprod/cdr`; `normalize_location_path` in
  `liga_common/om_mapper.py`). Liga-HDFS sets it on every container, Liga-HBase on every table (its HDFS folder), and
  Liga-DI / Liga-BSL on a container whose DSL object reads or writes exactly one folder.
- **Reuse**: when a Liga-DI / Liga-BSL container is not found by FQN, the container of the publish storage service with the
  same `locationPath` (else `prefix`) is used instead — set `publish.storageServiceName` to the Liga-HDFS service. It is
  patched as a foreign entity (only `locationId` / `locationPath` / the location line are added; its own `locationId`
  stays without a conflict warning) and the DSL lineage is drawn to it. `locationId` alone could not do this: Liga-DI keys
  it with the DSL connection name, which Liga-HDFS cannot know.
- Only `Liga-DI:` / `Liga-BSL:` entities are now updated in full by those connectors; Liga-HDFS / Liga-HBase ones are
  foreign. Liga-HDFS deletes only its own stale containers, so containers Liga-DI / Liga-BSL create in its service survive.
- **Discover from Ambari**: browse action `DISCOVER` (request `connection` now also accepts database and metadata
  connections; response `discovery`: cluster, stack, nameservice, NameNode URLs, HBase root, Ranger URL, realm, WebHDFS auth,
  problems). The `ambari` section of the Liga-HDFS, Liga-HBase and Liga-Ranger forms (Ranger gained an optional `ambari`)
  renders a **Discover from Ambari** button that fills the cluster name, NameNode URLs, HBase root or Ranger Admin URL
  through a form-level `applyFormData`, and lists the cluster problems. Ambari is logged in to with its user, else SPNEGO.
- Tests: Python 13 new (path normalisation, foreign reconcile, end-to-end reuse with lineage, HDFS deletion guard,
  discover), Java 2 new (HBase / Ranger browse connections typed), UI 4 new. Live: discover against LDP-4.1.4 returns the
  cluster, 2 NameNodes, HBase root, Ranger URL, realm and the WebHDFS problem.

### H2 — Spark lineage through OpenLineage (2026-12-29)

- **HDFS paths** (ADR:2026-12-29-openlineage-hdfs-paths-resolve-to-containers-by-folder-path): `hdfs://` / `viewfs://`
  are storage namespaces in `OpenLineageDatasetNameNormalizer` (an HDFS folder is no longer guessed as a table; a Hive
  warehouse path still resolves to the Hive table first). `OpenLineageEntityResolver` resolves an HDFS dataset by its
  path and up to 8 ancestors, each by `fullPath` and then by the folder path alone against an HDFS container's `prefix`,
  so a part file under partitions, addressed through `hdfs://nn1:8020`, lands on the Liga-HDFS dataset container
  recorded under `hdfs://ldpns`.
- **Spark job as pipeline** (ADR:2026-12-29-openlineage-jobs-become-pipelines-only-with-autocreatepipelines): new
  setting `autoCreatePipelines` (default off, independent of `autoCreateEntities`). With it, the parent job (the Spark
  application) of an event without a pipeline gets one in `defaultPipelineService` (created as a Spark service when
  missing) via `OpenLineageEntityCreator.createPipeline` — authorized like a REST create, rolled back on refusal,
  race-safe, an existing pipeline reused unchanged. Name `<namespace>-<job>` (namespace reduced to `[A-Za-z0-9_-]`,
  `::` replaced, over 256 characters cut with an 8-character SHA-256 suffix), display name the job; the FQN is built
  quoted (job names with dots were not found before).
- Guide: [Spark lineage on LDP](../liga-spark-openlineage.md) (settings, `spark-defaults`, token through
  `OPENLINEAGE__*` env vars, naming, check with `agg_job_lineage.py`, troubleshooting).
- Tests: Java unit 222 OpenLineage tests (12 new: HDFS paths and ancestors, prefix matching limited to HDFS containers,
  pipeline names / hashing / quoting, creation on and off, creator service + pipeline / reuse / rollback); 2 new ITs in
  `OpenLineageLineageResolutionIT` (HDFS part file → dataset container; `autoCreatePipelines` creates the job's
  pipeline and Spark service). Not yet live: needs the cluster to reach a deployed OpenMetadata.
