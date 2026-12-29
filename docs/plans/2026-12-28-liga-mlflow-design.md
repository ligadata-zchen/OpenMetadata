# Liga-MLflow — MLflow 2.x / 3.x: Investigation, Design & Implementation Plan

| | |
|---|---|
| Status | IMPLEMENTED on `feat/liga-aifabric` (unit-tested, live read-only checks; first agent run pending new images) |
| Date | 2026-12-28 |
| Base | `feature/liga-di-bsl-pipelines` (OpenMetadata `2.1.2` + Liga) |
| Target | AI Fabric MLflow **2.16.2** (`jphub/mlflow-server-ldapad`, image `ligadatainc/dismain:mlflowld3`); must also work with MLflow 3.x |
| Reference | POC `ligameta-poc/ligameta/aifabric/` (`mlflow_client.py`, `lineage.py`, `datasets.py`, `routes.py`) @ `4b9db3b` |
| Related | [AI Fabric / Liga-JupyterHub design](2026-12-28-liga-aifabric-jupyterhub-design.md) — environments, notebook lineage helper, shared layer |

## 1. Summary

A new **Liga-MLflow** ML model service type, configured and run from the OpenMetadata UI like
Liga-DI / Liga-BSL. It publishes ML models from the MLflow registry, experiments as pipelines with
their runs, and lineage data → experiment → model (plus environment → experiment with
Liga-JupyterHub). It talks to MLflow over its **REST API** with a small HTTP client, so one code path
serves **MLflow 2.x and 3.x** — no version selector and no per-version Python libraries.

## 2. Decisions

| # | Decision |
|---|---|
| D1 | MLflow over its **REST API** (`/api/2.0/mlflow`) with a `requests` client (port of the POC client), not the `mlflow` library. MLflow 3 additions are used only where the server has them (404 = absent). |
| D2 | **New service type `LigaMLflow`** (ML model service); the upstream MLflow connector stays untouched (upgrade-safe, like Liga-DI/BSL). |
| D3 | Scope of the first iteration = the POC's MLflow scope: **models + experiments + runs + lineage**. |
| D4 | Experiments go to a **pipeline service created when missing** (`CustomPipeline`), as Liga creates its target services. It is only a container: **no URL, credentials or agent of its own** — the Liga-MLflow service's one form and one agent fill it. Name defaults to `<Liga-MLflow service>_experiments`. |
| D5 | Runner URL: the **`MLFLOW_API_URL`** host (standard API; works from the local stack and Kubernetes); the in-cluster service is an alternative. |
| D6 | Environment → experiment lineage is drawn here (runs know their image), against Liga-JupyterHub environments that carry their images in `ligaImages`. |
| D7 | Read-only against MLflow; credentials are `format: password` fields (encrypted, masked), never logged. |

## 3. Findings (probed read-only, 2026-12-28)

| # | Finding |
|---|---|
| F1 | `MLFLOW_API_URL` = `http://mlflowapi.ldpcato.local:8686/api/2.0/mlflow` serves the standard REST API; `/version` → **2.16.2**. Basic auth (`MLFLOW_TRACKING_USERNAME`/`PASSWORD`); 401 without it. |
| F2 | The UI gateway (`http://mlflow.ldpcato.local:8686/mlflow`, `--static-prefix`) serves only `ajax-api/2.0`; the in-cluster service `mlflow-server-ldapad.jphub:5000` serves the standard API too. The POC client tries `api/2.0` and falls back to `ajax-api/2.0` on a route 404. |
| F3 | Content: 20 registered models, 161 versions (Production 2, Staging 7, Archived 69, none 83; no aliases), 44 experiments, 227 recent runs (FINISHED 200, FAILED 26, RUNNING 1). |
| F4 | 171/227 runs carry the 2.x `mlflow.log-model.history` tag (signature, flavors); `logged-models` → 404 (2.x). |
| F5 | Run dataset inputs are all `code` (notebook data, not stored tables); no run has `aifabric.*` tags yet — data and environment lineage resolve nothing until the notebook helper is installed (see the AI Fabric design). |
| F6 | The **`mlflow` 3.x library** (3.14, pinned by the upstream connector) adds `tag.mlflow.prompt.is_prompt != 'true'` to every registered-model search; the 2.16.2 server matches **no** model for it (0 instead of 20). A client-library default, not a server difference — a REST client avoids it. |
| F7 | The upstream MLflow connector (`source/mlmodel/mlflow`) has no credential fields, requires `registryUri`, and publishes ML models only (no experiments, runs or lineage). |

## 4. Why not a version selector or per-version libraries

- Both majors are the `mlflow` pip package: two versions cannot be installed in one environment.
  Loading them dynamically would need one virtualenv per version and a subprocess bridge — fragile,
  and still exposed to library defaults like F6.
- The server REST API is stable across majors; MLflow 3's differences are additive endpoints and
  data shapes (`logged-models`, `models:/<id>` sources), detectable per call.

## 5. Architecture

```
 UI  Settings ▸ Services ▸ ML Models ▸ Add ▸ [Liga-MLflow]
         │ form ligaMLflowConnection.json
         ├─ Test Connection ─► runner ─► MLflow REST
         └─ Metadata agent ─► runner
              LigaMlflowSource (MlModelServiceSource)
                1 experiments node: pipeline service · pipelines · run statuses · data lineage
                2 models node: ML models · experiment → model lineage
                3 environment → experiment lineage (by run image)
              ─► metadata-rest sink ─► OpenMetadata
```

### 5.1 Where it appears in the UI

OpenMetadata groups services into fixed categories, each with its own tab in **Settings → Services**
and its own entity types. An ML model service can only hold ML models, so Liga-MLflow spans two
tabs:

| What | Service category (tab) | Entities |
|---|---|---|
| Registered models | **ML Models** — the Liga-MLflow service | ML model per registered model |
| Experiments and runs | **Pipelines** — a pipeline service the connector creates when missing (`experimentPipelineServiceName`) | pipeline per experiment, runs as pipeline runs |

Lineage connects them across categories (experiment → model), and Explore / search find both.

**The end user configures MLflow once.** URL and credentials live only in the Liga-MLflow form,
and its one metadata agent writes both the ML models and the experiments/runs. The experiments
pipeline service is created by that agent as a plain `CustomPipeline` service — a container with no
connection details and no agent of its own (like the database and storage services Liga-DI
creates). Its name defaults to `<Liga-MLflow service>_experiments`, so the field can stay empty.
Notes for users, also in the docs panel:
- Do not add an agent to the experiments pipeline service; refresh it by running the Liga-MLflow agent.
- Deleting the Liga-MLflow service does not delete the experiments service (the connector never deletes services it created).

JupyterHub environments live in their own Liga-JupyterHub pipeline service; OpenMetadata has no
"environment" or "notebook" entity type and this build has no custom entity types, so a pipeline
service carries them — see §4a of the [AI Fabric / Liga-JupyterHub design](2026-12-28-liga-aifabric-jupyterhub-design.md).

## 6. Connection schema — `connections/mlmodel/ligaMLflowConnection.json`

```json
{
  "$id": "https://open-metadata.org/schema/entity/services/connections/mlmodel/ligaMLflowConnection.json",
  "title": "LigaMLflowConnection",
  "javaType": "org.openmetadata.schema.services.connections.mlmodel.LigaMLflowConnection",
  "definitions": {"ligaMLflowType": {"type": "string", "enum": ["LigaMLflow"], "default": "LigaMLflow"}},
  "properties": {
    "type": {"$ref": "#/definitions/ligaMLflowType", "default": "LigaMLflow"},
    "apiUrl": {"title": "MLflow API URL", "description": "MLflow server base, e.g. http://mlflowapi:8686. /api/2.0/mlflow is appended; a base under --static-prefix falls back to ajax-api/2.0.", "type": "string", "format": "uri"},
    "uiUrl": {"title": "MLflow UI URL", "description": "For links to models, experiments and runs. Defaults to the API URL.", "type": "string", "format": "uri"},
    "username": {"title": "Username", "type": "string"},
    "password": {"title": "Password", "type": "string", "format": "password"},
    "token": {"title": "Token", "description": "Bearer token, instead of username/password.", "type": "string", "format": "password"},
    "timeout": {"type": "integer", "default": 30},
    "verifySSL": {"$ref": "../../../../security/ssl/verifySSLConfig.json#/definitions/verifySSL", "default": "no-ssl"},
    "sslConfig": {"$ref": "../../../../security/ssl/verifySSLConfig.json#/definitions/sslConfig"},
    "includeExperiments": {"title": "Include Experiments", "description": "Publish experiments as pipelines and their recent runs.", "type": "boolean", "default": true},
    "experimentPipelineServiceName": {"title": "Experiments Pipeline Service", "description": "Pipeline service the experiments are published into; created as CustomPipeline (no connection, no agent) when missing. Empty: <this service name>_experiments.", "type": "string"},
    "maxRunsPerExperiment": {"title": "Runs Per Experiment", "type": "integer", "default": 50},
    "environmentServiceName": {"title": "Environment Service", "description": "Liga-JupyterHub service whose environments the runs' images are matched to (environment → experiment lineage). Empty: no environment lineage.", "type": "string"},
    "mlModelFilterPattern": {"$ref": "../../../../type/filterPattern.json#/definitions/filterPattern"},
    "experimentFilterPattern": {"$ref": "../../../../type/filterPattern.json#/definitions/filterPattern"},
    "supportsMetadataExtraction": {"$ref": "../connectionBasicType.json#/definitions/supportsMetadataExtraction"}
  },
  "required": ["type", "apiUrl"],
  "additionalProperties": false
}
```
`mlmodelService.json`: add `LigaMLflow` to `mlModelServiceType` (enum + javaEnums) and the `$ref` to
`mlModelConnection.config.oneOf`.

## 7. REST client — `ligamlflow/client.py` (port of POC `mlflow_client.py`)

| Call | Used for |
|---|---|
| `GET /version` (server root) | Test Connection, logged as the server version |
| `GET registered-models/search` (paged, **no filter**) | Models — the 3.x library's prompt filter is not sent; MLflow 3 prompts (tag `mlflow.prompt.is_prompt=true`) are skipped client-side |
| `GET model-versions/search` `filter=name='…'` (paged) | Versions, stages, aliases, source, run |
| `POST experiments/search` (`ACTIVE_ONLY`, paged) | Experiments |
| `POST runs/search` (`experiment_ids`, `order_by start_time DESC`, `max_results` = runs per experiment) | Recent runs |
| `GET runs/get` | A representative version's run that is older than the recent window |
| `GET logged-models/{id}` *(3.x; skipped on 404)* | Signature and params of a `models:/<id>` source |

- Auth: basic auth or `Authorization: Bearer`. Base `…/api/2.0/mlflow`; on a route 404 (not
  `RESOURCE_DOES_NOT_EXIST`) retry once with `ajax-api/2.0` and remember it (bounded, per client).
- Errors: `MlflowError` with HTTP status; 401 → "rejected the login", 404 → "API not found at …".
- `flat_run` (POC): params, metrics, tags (minus `mlflow.log-model.*`), source, user, logged models
  and flavors (from the 2.x tag), dataset inputs.

## 8. Source — `ligamlflow/metadata.py`

`LigaMlflowSource(MlModelServiceSource)` with a topology subclass:

| Node | Producer | Stages (record type) |
|---|---|---|
| `experiment` (before `mlmodel`) | `get_experiments` (filtered) | `CreatePipelineServiceRequest` once if missing · `CreatePipelineRequest` per experiment · `OMetaPipelineStatus` per recent run · data lineage `AddLineageRequest` · `Barrier` |
| `mlmodel` | `get_mlmodels` (filtered) | `CreateMlModelRequest` · experiment → model `AddLineageRequest` |
| (post) | — | environment → experiment `AddLineageRequest` (needs `environmentServiceName`) |

Data is fetched once in `prepare()` (experiments, recent runs per experiment, models, versions,
missing representative runs) into bounded structures; stages map from it. Create-or-patch through
the sink, so an unchanged rerun creates no new versions; run statuses are keyed by run id.

## 9. Mapping (POC `lineage.build`)

| OpenMetadata field | Value |
|---|---|
| ML model `name` / `displayName` | registered model name (entity-safe) / original |
| `description` | model description; version table (version, stage, status, source run, aliases; ≤ 30 rows); representative version; that run's metrics (≤ 12) |
| representative version | Production → Staging → newest (`primary_version`) |
| `algorithm` | run tag `estimator_class` (last segment) → first non-`python_function` flavor → `estimator_name` → `unknown` |
| `mlHyperParameters` | representative run params (≤ 50, values ≤ 256 chars) |
| `mlFeatures` | signature inputs: 2.x tag `mlflow.log-model.history`; 3.x `logged-models` |
| `mlStore.storage` | representative version `source` |
| `sourceUrl` | `<uiUrl>/#/models/<name>` |
| Pipeline (experiment) | name = experiment name (trimmed `/`); description: id, runs (finished), users, artifact location; `sourceUrl` `<uiUrl>/#/experiments/<id>` |
| Pipeline status (run) | `executionId` = run id; timestamp/endTime; FINISHED → Successful, FAILED/KILLED → Failed, RUNNING/SCHEDULED → Pending; parameters = params (≤ 60) + `metric:*` (≤ 40) + run name, user, source; error = `mlflow.note.content`; inputs/outputs = resolved datasets |
| Lineage experiment → model | first version whose source run is in the experiment |
| Lineage data → experiment → data | run dataset inputs (not `code`/`numpy`/`pandas`) and tags `aifabric.inputs/outputs`, resolved exactly (`om:<fqn>`; `hive:db.table`, `hbase:ns:table` by unique FQN suffix) — unresolved references reported as warnings |
| Lineage environment → experiment | run tags `aifabric.image` / `JUPYTER_IMAGE_SPEC` / `mlflow.docker.image` matched to an environment pipeline's `ligaImages` in `environmentServiceName` |

Custom property (registered in `prepare()`, idempotent): `ligaSource` on mlmodel and pipeline.
The dataset reference parser and resolver live in the shared `liga_aifabric` layer.

## 10. Test Connection — `testConnections/mlmodel/ligaMLflow.json`

| Step | Mandatory | Check |
|---|---|---|
| `CheckAccess` | yes | `/version` + one authenticated call |
| `GetModels` | yes | registered models listed (count) |
| `GetExperiments` | no | experiments listed (count) |
| `CheckPipelineService` | no | experiments service exists or can be created |

## 11. Backend and UI changes

| Area | Change |
|---|---|
| Spec | `ligaMLflowConnection.json`; `mlmodelService.json` enum/oneOf; regenerate (Python, Java, TS, `yarn parse-schema`) |
| Service | `testConnections/mlmodel/ligaMLflow.json`; no secret converter needed (flat fields); Java IT: service round-trip with masked `password`/`token` |
| UI | tile + icon (`ServiceIconUtils`), display name, `MlModelServiceUtils` schema loader, docs panel `public/locales/en-US/MlModel/LigaMLflow.md`, beta list |
| Ingestion | `source/mlmodel/ligamlflow/`; example workflow `examples/workflows/ligamlflow.yaml` |
| Docs | `liga-local-debug.md` (`MLFLOW_API_URL`, `MLFLOW_TRACKING_*`, form steps) |

## 12. Tests

| Level | What |
|---|---|
| Unit — client | auth (basic, bearer), paging, `ajax-api` fallback, 401/404 messages, prompt-model skip, `logged-models` 404 vs present — fake MLflow at the HTTP boundary shaped like 2.16.2 and 3.x |
| Unit — mapping | representative version, algorithm order, version table, statuses, limits, data reference resolution (exact/unique only), environment match by image |
| Topology | fake OpenMetadata + fake MLflow (2.16 and 3.x): records, Barriers, idempotent rerun |
| Live (read-only) | AI Fabric MLflow: 20 models, 44 experiments, statuses, experiment → model lineage; rerun creates no versions |
| Java IT / Playwright | service CRUD with masked secrets; form renders, Test Connection |

## 13. Phases

| Phase | Scope | Done when |
|---|---|---|
| M1 | Schema, client, models node, Test Connection, UI tile | 20 models ingested from the AI Fabric server |
| M2 | Experiments node: pipelines, statuses, data lineage, experiment → model | 44 experiment pipelines with run statuses; experiment → model edges |
| L1 | Environment → experiment lineage (with Liga-JupyterHub and the notebook helper — see the AI Fabric design) | a notebook-started run links its environment to its experiment |
| H | Java IT, Playwright, docs, images | PR merged, images built |

## 14. Risks

| Risk | Mitigation |
|---|---|
| Large MLflow servers | `maxRunsPerExperiment`, filters, paging; only recent runs become statuses |
| No data/environment lineage until runs carry tags | Notebook helper; unresolved references reported, never guessed |
| MLflow 3 changes | Additive endpoints probed per call; tests against a 3.x-shaped fake |
| `--static-prefix` gateways | `ajax-api/2.0` fallback; Test Connection names the URL that failed |

## 15. File inventory

**New**
```
openmetadata-spec/.../connections/mlmodel/ligaMLflowConnection.json
openmetadata-service/.../testConnections/mlmodel/ligaMLflow.json
ingestion/src/metadata/ingestion/source/mlmodel/ligamlflow/{__init__,client,connection,metadata,service_spec}.py
ingestion/src/metadata/examples/workflows/ligamlflow.yaml
ingestion/tests/unit/topology/mlmodel/ligamlflow/**, resources (MLflow 2.16 / 3.x responses)
openmetadata-ui/.../public/locales/en-US/MlModel/LigaMLflow.md
openmetadata-ui/.../assets/img/service-icon-liga-mlflow.svg
```
**Changed**
```
openmetadata-spec/.../entity/services/mlmodelService.json
openmetadata-ui/.../utils/{MlModelServiceUtils,ServiceIconUtils,EntityUtils.interface}.ts, constants/ServiceType.constant.ts
openmetadata-ui/.../src/generated/**, public/jsons/** (regenerated)
.github/java-tests/impact-map.json, docs/index.md, docs/liga-local-debug.md
```

## 16. Implementation notes (2026-12-28)

- Built as designed; 20 unit tests against a fake MLflow shaped like 2.16.2 (`api/2.0`, `--static-prefix`) and 3.x (`logged-models`).
- `sslConfig` is registered with the server's `NestedConfigClassConverter` (`ClassConverterFactory`), so a client key is masked and stored in the secrets manager.
- The notebook helper (`aifabric_lineage`) lives in `liga_aifabric/notebook/`; a test proves the tags it writes are read back as data references.
- **Connection class name (fixed 2026-12-29, `1e73bac`)**: the server (`ReflectionUtil.createConnectionConfigClass`)
  and the ingestion framework (`get_connection_class`) derive the connection class from the service type,
  `<type>Connection` in module `<type>Connection`. Type `LigaMLflow` therefore needs
  `ligaMLflowConnection.json` titled `LigaMLflowConnection`. The first version (`LigaMlflowConnection`)
  failed Test Connection with "the connection could not be converted" (`ClassNotFoundException`).
  Tests on both sides now check the type resolves to its class; the service type itself is unchanged.
