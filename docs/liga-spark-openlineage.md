# Spark lineage on LDP — OpenLineage listener → OpenMetadata

Spark jobs on the LDP cluster report their lineage to OpenMetadata with the OpenLineage Spark
listener. OpenMetadata turns each run into edges **Hive table / HDFS dataset → Spark job → Hive
table / HDFS dataset**, with no manual registration:

| Dataset in the event | Lands on |
|---|---|
| Hive table (`symlinks` facet, or a warehouse path `…/<db>.db/<table>`) | the Hive table of the Hive service |
| HDFS path, e.g. `hdfs://nn1:8020/user/ldprod/cdr/date_key=…/part-0` | the **Liga-HDFS** dataset container of that folder (`/user/ldprod/cdr`), whatever NameNode the job addressed |
| The Spark application | a pipeline `<namespace>-<app>` in the default pipeline service, created on first use (`autoCreatePipelines`) |

Rules: ADR:2026-12-29-openlineage-hdfs-paths-resolve-to-containers-by-folder-path and
ADR:2026-12-29-openlineage-jobs-become-pipelines-only-with-autocreatepipelines. Plan:
[Hadoop integration](plans/2026-12-29-liga-hadoop-integration-design.md) §5.3.

## 1. OpenMetadata settings (once)

Prerequisites: the Hive service (native Hive connector) and the Liga-HDFS service have run, so the
tables and dataset containers exist.

There is no settings page for it: it is the system setting `openLineageSettings`, read with
`GET /api/v1/system/settings/openLineageSettings` and written with `PUT /api/v1/system/settings`.
**PUT replaces the whole setting**, so send every key you want to keep (including
`namespaceToServiceMapping`). It needs an admin token (a JWT or a personal access token).

**With the script** — reads the current value, merges the change, writes it back; the token is
taken from `OM_TOKEN` and never printed or put on a command line:

```bash
export OM_URL=https://openmetadata.example:8585
read -rs OM_TOKEN && export OM_TOKEN            # paste the admin token, not echoed

scripts/liga/openlineage-settings.sh show                       # current setting
scripts/liga/openlineage-settings.sh --dry-run ldp              # preview the LDP settings below
scripts/liga/openlineage-settings.sh ldp                        # apply them (service ldprod_spark)
scripts/liga/openlineage-settings.sh ldp ldp_cato_spark         # same, another pipeline service
scripts/liga/openlineage-settings.sh map ldprod=Cato_Hive       # namespaceToServiceMapping entry
scripts/liga/openlineage-settings.sh set eventTypeFilter='["COMPLETE","FAIL"]'
scripts/liga/openlineage-settings.sh set autoCreatePipelines=false
```

**With curl:**

```bash
# read the current setting (keep its namespaceToServiceMapping if you have one)
curl -s "$OM_URL/api/v1/system/settings/openLineageSettings" \
  -H "Authorization: Bearer $OM_TOKEN" | python3 -m json.tool

# write the LDP settings
curl -s -X PUT "$OM_URL/api/v1/system/settings" \
  -H "Authorization: Bearer $OM_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "config_type": "openLineageSettings",
    "config_value": {
      "enabled": true,
      "autoCreatePipelines": true,
      "defaultPipelineService": "ldprod_spark",
      "autoCreateEntities": false,
      "eventTypeFilter": ["COMPLETE"],
      "namespaceToServiceMapping": {}
    }
  }'
```

(`-H "Authorization: Bearer $OM_TOKEN"` puts the token on the curl command line, visible in `ps` on a
shared host; the script avoids that.)

- `autoCreatePipelines`: creates the Spark job's pipeline, and the `ldprod_spark` service (type Spark)
  when missing. Off by default; without it the job is reported in the response and edges carry no pipeline.
- `autoCreateEntities` stays off: Hive tables and HDFS containers come from their connectors, not from events.
- `namespaceToServiceMapping` is only needed when Spark reports Hive tables by bare name.

The token: an OpenMetadata bot (or user) with `EditLineage` and, for `autoCreatePipelines`, `Create`
on pipelines and pipeline services. The ingestion bot has both.

## 2. Spark configuration (cluster)

Put the listener jar on the Spark classpath of the edge nodes (e.g. `/usr/odp/current/spark3-client/jars/`,
or `--jars`): `openlineage-spark_2.12-1.53.0.jar` (Scala version of the cluster's Spark).

The jar is the OpenLineage project's Spark listener, not something this repository builds: the
OpenMetadata Maven build produces the server and its dist, and the H2 changes are all server-side, so
the existing listener jar keeps working. Get it from Maven Central (`io.openlineage:openlineage-spark_2.12:1.53.0`,
`https://repo1.maven.org/maven2/io/openlineage/openlineage-spark_2.12/1.53.0/`) or reuse the POC's
`ligameta-poc/jars/openlineage-spark_2.12-1.53.0.jar`.

`spark-defaults.conf` (Ambari → Spark → Custom spark-defaults), or `--conf` per job:

```properties
spark.extraListeners                 io.openlineage.spark.agent.OpenLineageSparkListener
spark.openlineage.namespace          ldprod
spark.openlineage.transport.type     http
spark.openlineage.transport.url      https://openmetadata.example:8585
spark.openlineage.transport.endpoint /api/v1/openlineage/lineage
spark.redaction.regex                (?i)secret|password|token|api_key
```

**The token never goes in `--conf` or spark-defaults** (it would show in the Spark UI and event logs).
Pass it as an environment variable of the driver:

```bash
export OPENLINEAGE__TRANSPORT__AUTH__TYPE=api_key
export OPENLINEAGE__TRANSPORT__AUTH__API_KEY="$OPENMETADATA_BOT_JWT"   # from a secret, never echoed
```

(cluster deploy mode: `spark.yarn.appMasterEnv.OPENLINEAGE__TRANSPORT__AUTH__API_KEY` from a
secured credential file instead.) Kerberos is not involved: the listener talks HTTP to OpenMetadata.

## 3. Naming: what becomes the pipeline

- The pipeline is the **Spark application** (the parent job of each action's events), named
  `<spark.openlineage.namespace>-<app name>`, e.g. `ldprod-agg_job`, display name `agg_job`.
- Two clusters with the same app name get two pipelines (different namespaces).
- Two different scripts with the same `spark.app.name` in one namespace share one pipeline (that is
  OpenLineage's job identity). Give each script its own `spark.app.name`, or set
  `spark.openlineage.parentJobName`.
- A pipeline that already exists under that name (pre-created, or another source's) is reused, never changed.
- Names over 256 characters are cut and get a stable hash suffix.

## 4. Check with the POC job

```bash
# on an edge node, after kinit for HDFS access
spark-submit --jars openlineage-spark_2.12-1.53.0.jar \
  ligameta-poc/pySpark/agg_job_lineage.py /user/ldprod/testpq /user/ldprod/testwrite 1
```

Expected in OpenMetadata: pipeline `ldprod_spark.ldprod-<app>` and lineage
`ldp_hdfs.user_ldprod.testpq` → `ldp_hdfs.user_ldprod.testwrite` (Liga-HDFS containers, once the
Liga-HDFS agent has cataloged both folders) through that pipeline. The HTTP response of each event
lists `unresolvedDatasets` / `unresolvedJobs` with the reason when something does not match.

The cluster must reach OpenMetadata over HTTP(S); a workstation dev stack is not reachable from the
cluster, so use the deployed instance (or replay a captured event body with `curl` against the dev stack:
`curl -X POST "$OM_URL/api/v1/openlineage/lineage" -H "Authorization: Bearer $OM_TOKEN" -H "Content-Type: application/json" --data-binary @event.json`).
A hand-written event needs `eventTime` in the form the listener sends, `2026-12-29T18:20:00.000Z`: an
offset form such as `+00:00` with microseconds is rejected with `400 Invalid request format`.

## 5. Troubleshooting

| `unresolvedDatasets` reason | Fix |
|---|---|
| `notFound` for an `hdfs://` path | Run the Liga-HDFS agent with that folder (or a parent) selected; the container's `prefix` must be the folder path |
| `unparsableName` for a bare table name | Add `namespaceToServiceMapping: {"<namespace>": "<Hive service>"}` |
| `pipelineNotFound` in `unresolvedJobs` | Turn on `autoCreatePipelines`, or pre-create the pipeline named as in §3 |
| `createNotAllowed` | The token's principal lacks Create on pipelines / pipeline services |
