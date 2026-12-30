# Sessions 2026-12-29 / 30 — Hadoop (Ambari / LDP) integration: Liga-HDFS, Liga-HBase, Liga-Ranger, Spark lineage

Outcome: OpenMetadata 2.1.2 now catalogs an Ambari-managed Hadoop cluster (LDP / ODP) end to end,
on branch `feature/liga-ldp`. A shared Kerberos / WebHDFS / Ambari layer, three new services
(**Liga-HDFS** storage, **Liga-HBase** database, **Liga-Ranger** metadata), a `locationPath` join so
Liga-DI / Liga-BSL reuse Liga-HDFS containers, a **Discover from Ambari** button in the forms, and a
server change so **Spark lineage** (OpenLineage) lands on HDFS containers and creates the Spark job as
a pipeline. Everything is unit-tested; Liga-HDFS, Liga-HBase and Ambari discovery were checked
read-only against the LDP-4.1.4 cluster, and the OpenLineage settings and pipeline creation against the
rebuilt `2.1.2-liga.10` stack. Liga-Ranger is not verified live (no Auditor account).

| | |
|---|---|
| Branch | `feature/liga-ldp` (pushed), from `feature/liga-aifabric-mlflow` @ `3a69714` |
| Commits | `796dfe0` plan · `aa251b2` H0 shared layer · `19a9a10` H1 Liga-HDFS · `f75aa7b` H3 Liga-HBase + H4 Liga-Ranger · `3069a2a` locationPath + Discover · `3d05500` H2 Spark lineage |
| Uncommitted | `docs/liga-spark-openlineage.md` (eventTime note), this log |
| Images | `2.1.2-liga.10` server + ingestion, built from `3d05500` (running locally) |
| Cluster | LDP-4.1.4, Kerberos, 19 Ambari services (HDFS, Hive, HBase, Ranger, Atlas, Knox, Spark, …); WebHDFS HTTP auth `simple` |
| Plan | [Hadoop integration](../plans/2026-12-29-liga-hadoop-integration-design.md) (§4b scope, §10 progress) |
| Guides | [Kerberos](../liga-ldp-kerberos.md) · [Spark lineage](../liga-spark-openlineage.md) · [local debug](../liga-local-debug.md) |
| Decisions | ADR:2026-12-29-openlineage-hdfs-paths-resolve-to-containers-by-folder-path · ADR:2026-12-29-openlineage-jobs-become-pipelines-only-with-autocreatepipelines |
| Previous session | [2026-12-29 AI Fabric](2026-12-29-liga-aifabric.md) |

## Timeline

| # | Topic | Finding | Result |
|---|---|---|---|
| 1 | Investigation | OM 2.1.2: Hive / Impala supported (Kerberos, metastore, view lineage only); **no HDFS, no HBase**; Spark push-only, OpenLineage drops `hdfs://` paths and never creates pipelines; **Ranger is a registry stub** (no source); no keytab support anywhere. POC `ldp/`: Ambari, kinit, WebHDFS browser, Parquet-by-magic preview, HBase-from-HDFS, Ranger read-only (into descriptions), HDFS folders as tables; `pySpark/` OpenLineage listener | Plan: H0 shared layer, H1 Liga-HDFS (containers), H2 OpenLineage server fix, H3 Liga-HBase, H4 Liga-Ranger (Ranger ↔ OM term mapping) |
| 2 | Scope (user) | Almost all customers use **Ambari**; HDFS roots **browsable in the UI**, default **`/user/ldprod/`**; **Kerberos always on**; new branch `feature/liga-ldp` | Ambari discovery moved into the core; Cloudera Manager out of scope; no simple / basic modes |
| 3 | H0 shared layer | `liga_hadoop/`: `kerberos.py` (keytab → private ccache, renew 8 h; else runner ticket; SPNEGO via `requests-gssapi`), `webhdfs.py` (read-only, HA failover, Knox, `pseudo_user` for simple auth), `formats.py` (magic bytes, Parquet/ORC footer over ranged reads), `ambari.py` (allowlisted discovery). `gssapi` has no wheels → compiles in the image (`libkrb5-dev` present) | Live: Ambari → 2 NameNodes, realm, HBase root, Ranger URL; `/user/ldprod/` 17 folders, a 58-column Parquet schema from its footer. The pushed H0 commit left `uv.lock` stale → fixed in H1 |
| 4 | H1 Liga-HDFS | Storage type `LigaHDFS`; containers for root / intermediate folders / datasets (format, columns, partition keys, size, `locationId`); folder picker reusing `LigaSourcePicker` (browse automation now carries storage connections, typed server-side from the connection type) | Live: kinit with the real keytab 1.6 s; 60 datasets in 14 s, 0 errors (8 Parquet, 10 text, 40 tar — tar detection added) |
| 5 | H3 Liga-HBase | HBase layout on HDFS (`<rootdir>/data/<ns>/<table>/<region>/<cf>`), no REST/Thrift; `CommonNoSQLSource`; rowkey + column families; cluster connection moved to `liga_hadoop/access.py` | Live: 2 namespaces, 5 tables, 12 families in 4.5 s |
| 6 | H4 Liga-Ranger | **Security services cannot run agents in 2.1.2** (no Agents tab, no workflow source config) → built as a **metadata** service like Atlas. Reads hive / hdfs / hbase policies read-only, matches globs / recursive paths / `ns:table`, patches `rangerPolicies` / `rangerFindings` + `Ranger.Masked` / `Ranger.RowFiltered` only when changed | Not live: `.env.local` Ranger user → 401/403; SPNEGO needs `gssapi` (image only) |
| 7 | Liga-DI/BSL reuse (user) | Their `locationId` keys the DSL connection name, unknowable to Liga-HDFS → new **`locationPath`** property (folder path, no scheme/host) on all Liga tables/containers; DSL containers not found by name reuse the storage service's container with the same path (patched as foreign, lineage aliased); Liga-DI/BSL fully update only `Liga-DI:` / `Liga-BSL:` entities; Liga-HDFS deletes only its own stale containers | End-to-end test: a Liga-BSL container finds the Liga-HDFS container and its lineage |
| 8 | Discover button (user) | Browse action `DISCOVER` (request also accepts database / metadata connections); `ambari` section of Liga-HDFS / HBase / Ranger forms renders **Discover from Ambari** → fills cluster name, NameNodes, HBase root or Ranger URL via form-level `applyFormData`; problems listed; translated in 21 locales | Live discover: cluster, 2 NameNodes, HBase root, Ranger URL, realm, WebHDFS warning. Local jsonschema2pojo kept a stale class until its sources were deleted (CI builds clean) |
| 9 | H2 OpenLineage (user: "go ahead with all") | `hdfs://` / `viewfs://` are storage; HDFS datasets resolve by path + ≤8 ancestors (fullPath, then `prefix`, HDFS containers only). Spark job as pipeline: upstream deliberately never creates pipelines (an IT pins it), so a **new setting `autoCreatePipelines`** (default off) rather than changing `autoCreateEntities` | 222 unit tests, 4 ITs (Postgres + OpenSearch) green; two decision records |
| 10 | Name conflicts (user) | Pipeline = Spark **application** (parent job), name `<namespace>-<app>` (existing lookup format): two clusters → two pipelines; same app name in one namespace → one pipeline (OpenLineage job identity; use distinct `spark.app.name` / `parentJobName`); existing pipeline reused, never replaced; `::` replaced; > 256 chars cut + stable 8-char hash; FQN now quoted (dotted job names were unfindable); create race-safe | Documented in the guide and ADR |
| 11 | Settings script + curl (user) | `scripts/liga/openlineage-settings.sh` (`show`, `set`, `map`, `unmap`, `ldp`, `--dry-run`): GET → merge → PUT (PUT replaces the whole setting), token on curl's stdin. Bugs found on a fake endpoint (empty PUT body, `{}` on a refused token) fixed | — |
| 12 | Listener jar (user) | `openlineage-spark_2.12-1.53.0.jar` is the OpenLineage project's jar; the OM Maven build never produces it, and H2 is server-only → reuse it (Maven Central or `ligameta-poc/jars/`) | Noted in the guide |
| 13 | Live test on `liga.10` | Script + guide curls work; a Spark-style event created `ldprod_spark.ldprod-h2_test_air_refill_agg` (display `h2_test_air_refill_agg`) in a new **Spark** service, the table edge, and reported the HDFS output `notFound` (no Liga-HDFS run in that stack). A hand-written `eventTime` with `+00:00` + microseconds → 400 (listener sends `…Z`) | Test entities deleted; guide note added |
| 14 | UI location (user) | Liga-Ranger is under **Settings → Services → Metadata**, results in Custom Properties, column / table tags, Govern → Classifications → Ranger | — |
| 15 | Keytab mapping (user) | Only the **ingestion runner** needs the keytab and `krb5.conf`; principal could be read from the keytab (`klist -kt`) | Explained; auto-principal **on hold** per user |

## Decisions

| Decision | Why |
|---|---|
| Hive / Impala stay on the native connectors | They cover Kerberos, metastore, partitions; the only gap was the ticket |
| HDFS folders are Containers (Liga-HDFS), not Tables | A Container is a path in file storage; matches Liga-DI landing zones; the POC's tables were an OpenLineage workaround, now fixed server-side |
| Kerberos always on; ticket from a keytab path or the runner's cache | User requirement; production Airflow already runs the chart's Kerberos sidecar → reuse it, no new sidecar |
| WebHDFS on a `simple` HTTP filter: send the principal's short name as `user.name` and warn | LDP runs `hadoop.http.authentication.type=simple`; the admin fix is SPNEGO in core-site |
| Liga-Ranger is a metadata service | 2.1.2 runs no agent for security services |
| Liga-Ranger read-only; properties + tags, never descriptions or policies | Ranger stays the source; no policy writes without approvals |
| `locationPath` join for Liga-DI/BSL ↔ Liga-HDFS | `locationId` depends on the DSL connection name |
| `autoCreatePipelines` separate and off by default | Upstream relies on jobs never becoming pipelines |
| HDFS path matching by prefix, ≤ 8 ancestors, HDFS containers only | NameNode host vs nameservice; partitions and part files under the dataset folder |
| `liga-hadoop` extra kept out of `all-dev-env` / `slim` | `gssapi` compiles only where `libkrb5-dev` is (the image) |

## Deployment

**Images.** Build server and ingestion from `feature/liga-ldp` (deployment guide §3, `ingestion/Dockerfile.ci`);
the default `INGESTION_DEPENDENCY=all` includes the `liga-hadoop` extra (`requests-gssapi` → `gssapi`, pyarrow).
Local: `OM_SERVER_IMAGE` / `OM_INGESTION_IMAGE=…:2.1.2-liga.10`.

**Kerberos — where the keytab and krb5.conf go** (the question that closed the session).
Only the **ingestion runner** logs in: Test Connection, Browse / Preview, Discover and every agent run happen
there. The OpenMetadata server only stores the connection (the keytab path is a string to it) and needs
no mount.

| Where | Mount keytab + krb5.conf |
|---|---|
| Local dev | `liga_dev_ingestion` only: `LIGA_KERBEROS=1 scripts/liga/dev-stack.sh up` mounts `LDPCATO_KEYTAB` → `/opt/liga/kerberos/ldp.keytab` and `LDPCATO_KRB5_CONF` → `/etc/krb5.conf` (paths relative to the POC repo resolve automatically) |
| Kubernetes (`openmetadata-dependencies` Airflow) | Airflow **api-server** (Test Connection / Browse / Discover) **and worker pods** (agents), same path in both; the server pod: nothing |

- Option A: reuse the Airflow Kerberos sidecar's ticket — principal of that sidecar, **Keytab Path empty**,
  krb5.conf where the release mounts it.
- Option B: a dedicated read-only principal — `kubectl -n ometadata create secret generic liga-ldp-keytab
  --from-file=ldp.keytab=…`, append the secret volume / mount (`/opt/liga/kerberos`) to the existing
  `airflow.apiServer` and `airflow.workers` `extraVolumes` / `extraVolumeMounts` lists (Helm replaces lists),
  Keytab Path `/opt/liga/kerberos/ldp.keytab`. Grant it read on the cataloged HDFS roots and the HBase root
  (Ranger HDFS policies) and the Ranger **Auditor** role. Snippets: [Kerberos guide](../liga-ldp-kerberos.md) §2.
- The principal must still be typed in the form; reading it from the keytab (`klist -kt`) is possible
  (single principal → use it, several → ask) but on hold.

**Services, in order.** Native Hive (`Cato_Hive`) → **Liga-HDFS** (Storages; Ambari + Discover, HDFS Folders
from `/user/ldprod/`) → **Liga-HBase** (Databases; Discover fills the HBase root) → Liga-DI / Liga-BSL with
**Storage Service = the Liga-HDFS service** (containers reused by `locationPath`) → **Liga-Ranger** (Metadata;
Discover fills the Ranger URL; map the Hive / HDFS / HBase service names) last.

**Spark lineage.** On the server: `scripts/liga/openlineage-settings.sh ldp` (or the guide's curl):
`autoCreatePipelines: true`, `defaultPipelineService: ldprod_spark`, `autoCreateEntities: false`,
`eventTypeFilter: ["COMPLETE"]`; add `map <namespace>=<Hive service>` only for bare table names. On the
cluster: the listener jar on the Spark classpath, `spark.extraListeners`, `spark.openlineage.namespace=ldprod`,
HTTP transport to `/api/v1/openlineage/lineage`, token via `OPENLINEAGE__TRANSPORT__AUTH__*` env vars
(never `--conf`). The cluster must reach the deployed OpenMetadata.

**Cluster admin asks.** SPNEGO for the NameNode HTTP filter (`hadoop.http.authentication.type=kerberos`);
a Ranger Auditor account (or Ranger Kerberos login for the principal).

## Verification

- Python: all Liga suites 342 passed, 112 skipped (H0–H4 + locationPath + discover; Liga Hadoop alone 67); ruff clean.
- Java: secrets converter tests 42 (browse requests typed per category, Hadoop connections resolve by type);
  OpenLineage unit tests 222; ITs `OpenLineageLineageResolutionIT` 4 (2 new + 2 existing pipeline rules) on
  Postgres + OpenSearch. Unit tests ran with the JUnit console launcher: `mvn test` stops on an unrelated
  `ESLineageGraphBuilderTest` compile error against the locally installed shaded ES client; `-am` builds fail
  locally on the shaded module, so SDK / service / MCP / k8s-operator were installed module by module.
- UI: service-config + picker + API tests 140; `tsc` 38 errors, unchanged baseline; ESLint / Prettier clean.
- Live (read-only): Ambari discovery, Liga-HDFS scan + picker + preview, Liga-HBase layout, discover, on LDP-4.1.4;
  settings script, curls and pipeline creation on `liga.10`.
- **Not done**: Liga-Ranger live; an agent run of Liga-HDFS / HBase / Ranger on the new images; Spark lineage
  from the cluster; SPNEGO end to end (LDP's HTTP filter is `simple`).

## State at end of session

- `feature/liga-ldp` @ `3d05500` pushed; uncommitted: the eventTime note in `docs/liga-spark-openlineage.md` and
  this log. Untracked and never committed: `tests/` (JWT), the summary PDF, the user's `scripts/liga/ensure-ollama.sh`.
- Local stack on `2.1.2-liga.10`; its OpenLineage settings left at the LDP values (empty namespace mapping):
  `scripts/liga/openlineage-settings.sh set autoCreatePipelines=false defaultPipelineService=openlineage autoCreateEntities=true`
  restores the defaults.

## Open items

- [ ] Ranger Auditor account (or Kerberos login) → run Liga-Ranger live; then map tag-based policies (Ranger tag service).
- [ ] Agent runs on `liga.10` with `LIGA_KERBEROS=1`: Liga-HDFS (`/user/ldprod/`), Liga-HBase, Liga-DI/BSL reuse by `locationPath`.
- [ ] Spark lineage from the cluster to a deployed OpenMetadata with `agg_job_lineage.py`.
- [ ] Optional: principal read from the keytab (on hold).
- [ ] Cluster: SPNEGO on the NameNode HTTP filter.
- [ ] Deploy the Kerberos mounts (Option A or B) in the `ometadata` Helm release; update the deployment guide with the Hadoop services.
- [ ] PR `feature/liga-ldp` → `feature/liga-aifabric-mlflow` / `feature/liga-di-bsl-pipelines` when the live runs are done.
