# Liga-DI / Liga-BSL — local debug stack

Run OpenMetadata with the Liga-DI and Liga-BSL connectors on a workstation, from the prebuilt
images, to test them from the UI: configure a service, list Flare environments, browse the DSL
volume, run Test Connection and run the Metadata agent. Nothing is built locally.

| | |
|---|---|
| Images | `ligadatainc/openmetadata-server:2.1.2-liga.4`, `ligadatainc/openmetadata-ingestion:2.1.2-liga.4` (set `OM_SERVER_IMAGE` / `OM_INGESTION_IMAGE`; the compose default is still `liga.1`) |
| Compose | [`docker/development/docker-compose-liga-dev.yml`](../docker/development/docker-compose-liga-dev.yml) (+ optional [`docker-compose-liga-dev.code.yml`](../docker/development/docker-compose-liga-dev.code.yml)) |
| Script | [`scripts/liga/dev-stack.sh`](../scripts/liga/dev-stack.sh) |
| Settings | `.env.local` at the repo root (git-ignored) |
| Related | [design](plans/2026-12-17-liga-di-bsl-pipeline-connectors-design.md) · [Kubernetes deployment](liga-pipelines-deployment.md) · [commit notes](commit-notes/README.md) · sessions [2026-12-22](session-history/2026-12-22-liga-local-debug.md), [2026-12-23](session-history/2026-12-23-liga-flare-fixes.md) |

### Which build has which fix (as of 2026-12-23)

| Fix | PR | `liga.1` | `liga.4` |
|---|---|---|---|
| Liga connection schemas bundled in the UI (form renders) | [#1](https://github.com/ligadata-zchen/OpenMetadata/pull/1) | No — empty Connect step | Yes |
| Browse works on a half-filled form | #1 | No — **Load environments** fails with a 400 | Yes |
| DSL **Preview** | #1 | No | Yes |
| Containers looked up with container fields (no "Invalid field name columns") | [#2](https://github.com/ligadata-zchen/OpenMetadata/pull/2) | No | Yes |
| Flare environment stored by name | #2 | No | Yes |
| `${VAR}` values from the Flare portal environment | [#3](https://github.com/ligadata-zchen/OpenMetadata/pull/3) | No | Yes |
| **BSL Designer** source for Liga-BSL (list, select, preview, ingest BSLs online) | pending | No | No — needs images built after it merges |

Use `2.1.2-liga.4` (or later). With older images, test the forms on the :3000 dev UI.

## 1. Layout

| Component | Runs in | Address | Notes |
|---|---|---|---|
| OpenMetadata server + UI | Docker (`liga_dev_server`) | http://localhost:8585 | admin@open-metadata.org / admin; debugger port 5005 |
| Migrations | Docker (`liga_dev_migrate`) | — | One-shot, runs before the server starts |
| Ingestion runner (Airflow) | Docker (`liga_dev_ingestion`) | http://localhost:8080 | admin / admin; runs Test Connection, Browse and agents |
| OpenSearch | Docker (`liga_dev_opensearch`) | http://localhost:9200 | Security disabled |
| Postgres | Host (your local instance) | `OPENMETADATA_POSTGRESQL_URL` | OpenMetadata database, plus `airflow_dev` (created by the script) |
| UI dev server (optional) | Host | http://localhost:3000 | Live UI code, proxies to :8585 |

Containers reach the host's Postgres (and a host-run server) through `host.docker.internal`.
The runner calls the server back on `http://openmetadata-server:8585/api`.

**Why everything is local.** The shared environment's OpenSearch API is not reachable from a
workstation (only its Dashboards ingress is). The shared Airflow cannot call back to a server on a
laptop and does not run this branch's code. Pointing a local server at the live `ometadata`
database would run migrations and scheduled apps against production. Use a local database.

## 2. Prerequisites

- Docker Desktop (WSL2 integration on Windows).
- Both images present locally (`docker images | grep 2.1.2-liga.1`), or pullable from `ligadatainc`.
- A local Postgres with an empty OpenMetadata database, e.g. `ometadata`.
- Free ports: 8585, 8586, 8080, 9200, 5005.
- The DSL/BSL folders (default: `../ligameta-poc/dsllineage/dsls` and `../ligameta-poc/bsllineage/bsls`).

## 3. `.env.local`

The script reads `.env.local` without shell expansion, so passwords containing `$`, `!` or quotes are
safe. It derives every server/runner variable from these keys:

| Key | Used for |
|---|---|
| `OPENMETADATA_POSTGRESQL_URL` | Host, port and database of the OpenMetadata DB (e.g. `postgresql+psycopg2://127.0.0.1:5432/ometadata`) |
| `OPENMETADATA_POSTGRESQL_USER` / `_PASSWORD` | OpenMetadata DB credentials; also used for `airflow_dev` |
| `DSL_PIPELINE_FOLDER` / `BSL_PIPELINE_FOLDER` | Mounted into the runner at `/opt/liga/dsl` and `/opt/liga/bsl` (relative paths resolve under `LIGA_POC_ROOT`, default `../ligameta-poc`) |
| `OPENSEARCH_ADMIN_PASSWORD` | Required by the compose file (`OPENSEARCH_INITIAL_ADMIN_PASSWORD` of the local OpenSearch). Unused while its security plugin is disabled, but the image refuses to start without it; it is read from here so no password sits in a tracked file |
| `FLARE_URL`, `FLARE_DI_URL`, `FLARE_USER`, `FLARE_PASSWORD`, `FLARE_DI_AUTH` | Not read by the stack; copy them into the Liga-DI service form |
| `BSLDESIGNER_URL`, `BSLDESIGNER_USER`, `BSLDESIGNER_PASSWORD` | Not read by the stack; copy them into a Liga-BSL form with the **BSL Designer** source. Use the base URL (`https://<host>:3955`), not the `/bsl-list` page `BSLDESIGNER_URL` points at |

Optional overrides (any derived name set in `.env.local` wins): `OM_SERVER_IMAGE`,
`OM_INGESTION_IMAGE`, `AIRFLOW_DB` (default `airflow_dev`), `LIGA_POC_ROOT`, `LIGA_DSL_DIR`,
`LIGA_BSL_DIR`, `DB_HOST`, `OM_CONTAINER_DB_HOST`.

## 4. Commands

```bash
scripts/liga/dev-stack.sh up                   # whole stack: OpenSearch, runner, migrate, server
LIGA_LIVE_CODE=1 scripts/liga/dev-stack.sh up  # same, with this tree's Liga connector code in the runner
scripts/liga/dev-stack.sh status               # containers + HTTP checks
scripts/liga/dev-stack.sh logs [service]       # follow logs (default: server + runner)
scripts/liga/dev-stack.sh restart-runner       # after a live-code change to Test Connection / Browse
scripts/liga/dev-stack.sh down [-v]            # stop; -v also drops OpenSearch and DAG volumes
scripts/liga/dev-stack.sh deps                 # OpenSearch + runner only (server on the host, §7)
scripts/liga/dev-stack.sh env                  # write .vscode/om-dev.env
scripts/liga/dev-stack.sh db                   # create airflow_dev if missing (up/deps do this)
scripts/liga/dev-stack.sh ui                   # UI dev server on :3000 (Ctrl+C to stop)
fuser -k 3000/tcp                              # stop a UI dev server started elsewhere
source scripts/liga/dev-stack.sh               # export the derived environment into this shell
```

A healthy `status`:
```
server      http://localhost:8585/api/v1/system/version -> 200
opensearch  http://localhost:9200 -> 200
runner      http://localhost:8080/api/v2/monitor/health -> 200
```
`curl -s localhost:8585/api/v1/system/version` shows the image's git `revision`; check it matches
the branch you expect.

## 5. Testing from the UI

Open http://localhost:3000 (see *Which build has which fix* above), log in as
admin@open-metadata.org / admin, then Settings → Services → Pipelines → Add → **Liga-DI** or
**Liga-BSL**.

| Step | Liga-DI (Flare) | Liga-DI / Liga-BSL (volume) |
|---|---|---|
| DSL source | Portal URL = `FLARE_URL`, DI Base URL = `FLARE_DI_URL`, username/password, DI auth header = `FLARE_DI_AUTH` if needed | Root Path = `/opt/liga/dsl` (DI) or `/opt/liga/bsl` (BSL) |
| Pick what to ingest | **Load environments** → pick one; **Load pipelines** (optional, empty = all) | **Browse** → select `.dsl` files (DI) or module folders (BSL) |
| Check a DSL | **Preview** next to a deployed pipeline (needs the environment set) | **Preview** next to a `.dsl` file |
| Publish options | Database / storage service: new names such as `liga_dev_db`, `liga_dev_lz` — created as Custom services | same |
| Verify | **Test Connection** | same |
| Run | Save → add a Metadata agent → Run | same |

**Liga-BSL from the BSL Designer** (source **BSL Designer**):

| Step | Value |
|---|---|
| BSL Designer URL | `https://<host>:3955` (`/api` is added; a URL ending in `/api` is used as is) |
| Username / Password | `BSLDESIGNER_USER` / `BSLDESIGNER_PASSWORD` |
| Verify SSL | `ignore` for a self-signed certificate, or `validate` with its CA certificate |
| BSLs | **Browse** lists the top-level BSLs; **Preview** shows all DSL files of a BSL and its sub-BSLs; **Select** stores the BSL by name. Empty = every top-level BSL |
| Result | One pipeline per selected BSL (its sub-BSLs included), read at its latest version on every run; the version is recorded as `ligaVersion` |
| Containers | Each sub-BSL is analysed on its own. A destination name that sub-BSLs use for different paths (e.g. `CustomerEntityDest1`) becomes one container per sub-BSL, named `<sub-BSL>_<name>` with the original as display name |
| `${VAR}` values | Only from **Environment Variable Overrides** in the form |

**AI Fabric: Liga-MLflow and Liga-JupyterHub** (need images built from `feat/liga-aifabric` or later:
the service types are new schema, so older images and the live-code overlay alone cannot run them):

| Service | Where | Values |
|---|---|---|
| Liga-JupyterHub | Settings → Services → Pipelines → Add | JupyterHub URL = `AI_FABARIC_URL` (root, `/hub` or `/hub/spawn` all work), Username / Password = `AI_FABARIC_USER` / `AI_FABARIC_PASSWORD` (an admin also lists user servers). Kubernetes off unless the runner can read namespace `jphub` |
| Liga-MLflow | Settings → Services → ML Models → Add | MLflow API URL = `MLFLOW_API_URL`, Username / Password = `MLFLOW_TRACKING_USERNAME` / `MLFLOW_TRACKING_PASSWORD`; Environment Service = the Liga-JupyterHub service name |

**Liga-HDFS** (images from `feature/liga-ldp` or later; start with `LIGA_KERBEROS=1`, see
[the Kerberos guide](liga-ldp-kerberos.md)): Settings → Services → Storages → Add → **Liga-HDFS**.
Ambari URL / user / password = `AMBARI_URL` / `AMBARI_USER` / `AMBARI_PASSWORD`, then **Discover from Ambari** fills the
cluster and NameNodes (HBase root, Ranger URL in the other forms); Kerberos principal =
`LDPCATO_KEY_PRINCIPAL`, Keytab Path `/opt/liga/kerberos/ldp.keytab`; **HDFS Folders → Browse** opens
`/user/ldprod/`, **Preview** a dataset, **Select** folders. The agent creates the folder and dataset containers. To let
Liga-DI / Liga-BSL reuse them, set their **Storage Service** to the Liga-HDFS service: their containers are matched by
`locationPath`.

**Liga-HBase** (Databases → Add → **Liga-HBase**): same Ambari and Kerberos values as Liga-HDFS; the HBase root comes
from Ambari. **Liga-Ranger** (Metadata → Add → **Liga-Ranger**): Ranger Admin URL from Ambari (Ranger >
`policymgr_external_url`), Kerberos as above (the principal needs the Ranger Auditor role) or a Ranger Auditor user;
map the Hive, Liga-HDFS and Liga-HBase service names. Run it after those agents.

Run Liga-JupyterHub first: Liga-MLflow links experiments to the environments it finds by image.
Expected: one pipeline per spawn profile (with `ligaImages` when Kubernetes is on), the registered
models under the ML model service, and the experiments under `<service>_experiments`, which the
first Liga-MLflow run creates.

Watch an agent run in the Airflow UI (http://localhost:8080) or with `dev-stack.sh logs ingestion`.
Expected result: pipelines under the Liga service, tables/containers under the target services,
`locationId` / `ligaSource` custom properties, and lineage. A second run with an unchanged DSL
creates no new entity versions.

## 6. Changing code

| Change | What to do |
|---|---|
| Liga connector Python (`liga_common`, `ligadi`, `ligabsl`, `liga_aifabric`, `ligamlflow`, `ligajupyterhub`, `automations/liga_browse.py`) | Start with `LIGA_LIVE_CODE=1`. Agent runs pick it up immediately; Test Connection / Browse need `restart-runner` |
| UI | `dev-stack.sh ui` and use http://localhost:3000 (hot reload); see §7 for breakpoints. Restart it after any change under `public/` (e.g. `yarn parse-schema`) |
| Java server | Run the server on the host from VS Code (§7), or build a new server image |
| JSON schemas / generated models | Regenerate everything derived from the schema: `make generate ARGS=--python-only` (Python), `json2ts.sh <schema>` + `yarn license-header-fix` (TS types), `yarn parse-schema` (bundled form schemas). Then build new images (see [the deployment guide](liga-pipelines-deployment.md)) and set `OM_SERVER_IMAGE` / `OM_INGESTION_IMAGE` |

## 7. VS Code

`.vscode/` is git-ignored, so create these two files locally. Both launch types need the Java
extension pack (`vscjava.vscode-java-pack`) and the Python debugger (`ms-python.debugpy`).

Ways to debug:
- **UI**: `liga: ui` (Vite on :3000, proxying `/api` to :8585), then **UI :3000 (Edge)** or
  **UI :3000 (Chrome)**. Breakpoints in `openmetadata-ui/src/main/resources/ui/src/**/*.tsx` bind
  through Vite's source maps. The UI requires the Node version pinned in
  `openmetadata-ui/src/main/resources/ui/.nvmrc` (22.23.5) and Yarn 1.x; `dev-stack.sh ui` puts
  that nvm Node first on `PATH` and skips Ubuntu's `cmdtest` `yarn`. One-time setup:
  `nvm install 22.23.5 && npm install -g yarn@1.22.22`.
- **Server in Docker** (default): `liga: up`, then **Attach OM server :5005**.
- **Server on the host**: `liga: deps`, then **OM server (Liga dev)**. This needs a compiled
  `openmetadata-service` (`mvn -DskipTests install -pl openmetadata-service -am`, slow the first time),
  and the host server's `SERVER_HOST_API_URL` is `http://host.docker.internal:8585/api`.
- **Connector without Airflow**: **metadata ingest (local, Liga)** against a workflow YAML
  (`ingestion/src/metadata/examples/workflows/ligadi.yaml`, `ligabsl.yaml`). Point its `hostPort` at
  `http://localhost:8585/api`, use the ingestion-bot JWT (Settings → Bots), and use a host path as
  Root Path. Needs `env/` with `make generate ARGS=--python-only` done.

The launch configs load `.vscode/om-dev.env` (written by the `liga: dev env` pre-launch task, mode
600, git-ignored), which holds `.env.local` plus the derived variables.

### `.vscode/launch.json`

```json
{
  "version": "0.2.0",
  "configurations": [
    {
      "type": "msedge",
      "name": "UI :3000 (Edge)",
      "request": "launch",
      "url": "http://localhost:3000",
      "webRoot": "${workspaceFolder}/openmetadata-ui/src/main/resources/ui/src"
    },
    {
      "type": "chrome",
      "name": "UI :3000 (Chrome)",
      "request": "launch",
      "url": "http://localhost:3000",
      "webRoot": "${workspaceFolder}/openmetadata-ui/src/main/resources/ui/src"
    },
    {
      "type": "java",
      "name": "Attach OM server :5005",
      "request": "attach",
      "hostName": "localhost",
      "port": 5005
    },
    {
      "type": "java",
      "name": "OM server (Liga dev)",
      "request": "launch",
      "mainClass": "org.openmetadata.service.OpenMetadataApplication",
      "projectName": "openmetadata-service",
      "args": "server conf/openmetadata.yaml",
      "cwd": "${workspaceFolder}",
      "envFile": "${workspaceFolder}/.vscode/om-dev.env",
      "vmArgs": "-Xmx3g",
      "preLaunchTask": "liga: dev env",
      "console": "integratedTerminal"
    },
    {
      "type": "java",
      "name": "OM migrate (Liga dev)",
      "request": "launch",
      "mainClass": "org.openmetadata.service.util.OpenMetadataOperations",
      "projectName": "openmetadata-service",
      "args": "-c conf/openmetadata.yaml migrate",
      "vmArgs": "-Dbootstrap.dir=${workspaceFolder}/bootstrap",
      "cwd": "${workspaceFolder}",
      "envFile": "${workspaceFolder}/.vscode/om-dev.env",
      "preLaunchTask": "liga: dev env",
      "console": "integratedTerminal"
    },
    {
      "type": "debugpy",
      "name": "metadata ingest (local, Liga)",
      "request": "launch",
      "module": "metadata",
      "args": ["ingest", "-c", "${input:workflowYaml}"],
      "python": "${workspaceFolder}/env/bin/python",
      "cwd": "${workspaceFolder}/ingestion",
      "envFile": "${workspaceFolder}/.vscode/om-dev.env",
      "preLaunchTask": "liga: dev env",
      "justMyCode": false,
      "console": "integratedTerminal"
    }
  ],
  "inputs": [
    {
      "id": "workflowYaml",
      "type": "promptString",
      "description": "Ingestion workflow YAML",
      "default": "src/metadata/examples/workflows/ligadi.yaml"
    }
  ]
}
```

### `.vscode/tasks.json`

```json
{
  "version": "2.0.0",
  "tasks": [
    { "label": "liga: up", "type": "shell", "command": "${workspaceFolder}/scripts/liga/dev-stack.sh up", "problemMatcher": [] },
    { "label": "liga: up (live Liga code)", "type": "shell", "command": "LIGA_LIVE_CODE=1 ${workspaceFolder}/scripts/liga/dev-stack.sh up", "problemMatcher": [] },
    { "label": "liga: deps", "type": "shell", "command": "${workspaceFolder}/scripts/liga/dev-stack.sh deps", "problemMatcher": [] },
    { "label": "liga: restart runner", "type": "shell", "command": "${workspaceFolder}/scripts/liga/dev-stack.sh restart-runner", "problemMatcher": [] },
    { "label": "liga: status", "type": "shell", "command": "${workspaceFolder}/scripts/liga/dev-stack.sh status", "problemMatcher": [] },
    { "label": "liga: logs", "type": "shell", "command": "${workspaceFolder}/scripts/liga/dev-stack.sh logs", "isBackground": true, "problemMatcher": [] },
    { "label": "liga: down", "type": "shell", "command": "${workspaceFolder}/scripts/liga/dev-stack.sh down", "problemMatcher": [] },
    { "label": "liga: dev env", "type": "shell", "command": "${workspaceFolder}/scripts/liga/dev-stack.sh env", "presentation": { "reveal": "silent" }, "problemMatcher": [] },
    { "label": "liga: ui", "type": "shell", "command": "${workspaceFolder}/scripts/liga/dev-stack.sh ui", "isBackground": true, "problemMatcher": [] }
  ]
}
```

## 8. Troubleshooting

| Symptom | Check |
|---|---|
| `required variable ... is missing` from compose | Run compose through `dev-stack.sh`; it exports the variables from `.env.local` |
| `liga_dev_migrate` exits non-zero | `docker logs liga_dev_migrate`; the DB in `OPENMETADATA_POSTGRESQL_URL` must exist and be reachable from containers as `host.docker.internal` |
| Runner unhealthy / restarts | `dev-stack.sh logs ingestion`; `airflow_dev` must exist (`dev-stack.sh db`) |
| Test Connection or Browse times out | `GET /api/v1/services/ingestionPipelines/status` (as admin) should return `"platform":"Airflow"` with code 200; the runner must reach `http://openmetadata-server:8585` |
| "rootPath not found on the runner" | The folder is not mounted: check `LIGA_DSL_DIR` / `LIGA_BSL_DIR` and `docker exec liga_dev_ingestion ls /opt/liga` |
| Flare calls fail from the runner | `docker exec liga_dev_ingestion curl -s -o /dev/null -w '%{http_code}' <FLARE_URL>` |
| BSL Designer: "rejected the login" / SSL errors | Check the username and password; for a self-signed certificate set Verify SSL to `ignore`. From the runner: `docker exec liga_dev_ingestion curl -sk -o /dev/null -w '%{http_code}' https://<host>:3955/api/v3/api-docs` |
| Service form shows no connection fields; "No filter patterns are available" | The bundled schemas under `openmetadata-ui/.../ui/public/jsons/connectionSchemas/` lack the connector: run `yarn parse-schema` in the UI folder after any connection-schema change, restart `dev-stack.sh ui` (Vite lists `public/` only at startup), and commit the generated JSONs. The :8585 UI needs a server image built after that |
| UI on :3000: "does not provide an export named 'default'" (e.g. `generated/antlr/EntityLinkParser.js`) | Generated files were rewritten while Vite was running (`yarn install` / `js-antlr` / `make generate`) and Vite cached the half-written, empty file. `touch` the file (e.g. `touch src/generated/antlr/*.js`) or restart `dev-stack.sh ui`, then reload |
| `yarn start`: "There are no scenarios" | That is Ubuntu's `cmdtest` `yarn`; use `dev-stack.sh ui`, or `npm install -g yarn@1.22.22` under the nvm Node |
| `yarn start`: engine "node" is incompatible | Node is older than the UI's `.nvmrc`: `nvm install 22.23.5` |
| **Load environments**: "Failed to trigger workflow … airflow API returned Bad Request … Missing parameter … environment / databaseServiceName / storageServiceName" | The runner validates the browse request against the full connection schema. Fixed in the UI (`browsableConfig` in `rest/ligaSourceAPI.ts`): use the :3000 dev UI or an image built from PR #1. The "Extra parameter … MountedVolume" lines in that error are pydantic trying the other `dslSource` branch; ignore them |
| **Preview** fails with a 400 / unknown action | The server or runner predates the `PREVIEW` action: run `2.1.2-liga.2` (or later) for **both** images |
| `mvn` in a terminal leaves stale classes in `openmetadata-spec/target` (e.g. a new enum value missing) | The VS Code Java language server builds the same `target/` and races the terminal build. Check the generated source right after `mvn -pl openmetadata-spec generate-sources`, or pause the Java extension; image builds use `clean package` and are unaffected |
| Login fails | Default admin is `admin@open-metadata.org` / `admin`; a changed password lives in the OpenMetadata database, so `down -v` does not reset it |
| Port already in use | Stop the other stack (e.g. `docker/development`) or the host server on 8585 |
| Start from scratch | `dev-stack.sh down -v`, then drop and recreate the OpenMetadata database and `airflow_dev` |
