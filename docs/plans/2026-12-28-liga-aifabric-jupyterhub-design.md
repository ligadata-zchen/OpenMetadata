# AI Fabric in OpenMetadata & Liga-JupyterHub — Investigation, Design & Implementation Plan

| | |
|---|---|
| Status | IMPLEMENTED on `feat/liga-aifabric` (unit-tested, live read-only checks; first agent run pending new images) |
| Date | 2026-12-28 |
| Base | `feature/liga-di-bsl-pipelines` (OpenMetadata `2.1.2` + Liga) |
| Reference | POC `ligameta-poc/ligameta/aifabric/` (`jupyterhub`, `environments`, `datasets`, `openwebui`, `notebook/aifabric_lineage`) @ `4b9db3b` |
| Related | [Liga-MLflow design](2026-12-28-liga-mlflow-design.md) — ML models, experiments, runs, MLflow 2.x/3.x |

## 1. Goal and scope

Track the AI Fabric in OpenMetadata the way the Liga connectors track Flare and BSL: which
**notebook environments** exist, which **experiments** ran in them on which **data**, and which
**models** they produced — with lineage across it, ingested by normal agents from the UI.

| AI Fabric part | How | Document |
|---|---|---|
| MLflow (models, experiments, runs) | **Liga-MLflow** service type | [Liga-MLflow design](2026-12-28-liga-mlflow-design.md) |
| JupyterHub (environments, user servers) | **Liga-JupyterHub** service type | this document (§6) |
| Notebook lineage (environment → experiment, data → experiment) | `aifabric_lineage` notebook helper | this document (§7) |
| JupyterLab notebooks | later, optional | §10 |
| LLMs and agents (Open WebUI, Ollama) | OpenMetadata's **native** `llmService` / `llmModel` / `aiApplication` — no Liga connector | §3, §10 |

## 2. The AI Fabric today (probed read-only, 2026-12-28)

| System | Version | Access | Content |
|---|---|---|---|
| MLflow | 2.16.2 | `MLFLOW_API_URL` (`mlflowapi…:8686/api/2.0/mlflow`), basic auth | 20 registered models, 161 versions, 44 experiments, 227 recent runs |
| JupyterHub (z2jh, KubeSpawner) | 4.1.6 | `AI_FABARIC_URL` (`aifabric…:8686/hub`), LDAP authenticator, namespace `jphub` | 6 spawn profiles; the login account is admin; 4 users; 0 servers running at probe time |
| Open WebUI | 0.14.3 | `OPENWEB_URL`, sign-in → bearer token | 47 models: 36 OpenAI-compatible, 1 Ollama, 9 workspace agents, 1 pipe; knowledge bases |
| Ollama | 0.21.0 | through Open WebUI's `/ollama` proxy, or `OLLAMA_LOCAL` (+ `OLLAMA_HOST_HEADER`) | 2 local models: `qwen2.5-coder:7b-instruct-q8_0`, `qwen3:4b-instruct` |

JupyterHub details:
- **Profiles** (spawn page): Datascience (Small-16Gx2, default) · Datascience (medium-32Gx4) · Tensorflow (Small 16G / 2 core) · Tensorflow (medium 32G / 4 core) · PySpark (medium 32G / 4 core) · PySpark (large 64G / 8 core).
- **Images**: DaemonSet `continuous-image-puller`, init containers `image-pull-singleuser-profilelist-<N>` = image of profile N (e.g. `profilelist-0` = `ligadatainc/dismain:datasciencel4`), `image-pull-singleuser` = default image.
- The profile list is also in the hub's Kubernetes secret `hub` (`values.yaml`), but that secret holds the cookie secret, DB password and proxy token — **not** to be read by the connector.
- Ingestion image already has `requests`, `beautifulsoup4`, `lxml`, `kubernetes`.

## 3. What OpenMetadata 2.1.2 offers

| Need | OpenMetadata | State in OSS 2.1.2 |
|---|---|---|
| ML models | `mlmodelService`, `mlmodel` | Full (UI pages, ingestion) |
| Experiments, runs, environments | `pipelineService`, `pipeline`, pipeline status | Full |
| LLMs | `llmService` (types incl. Ollama, CustomLLM, OpenAI), `llmModel` | Schemas, REST, search indexes, lineage map, summary panel; **no ingestion pipeline type, connector, service form or detail pages** |
| AI agents | `aiApplication` (Agent/Chatbot/RAG…, primaryModel, knowledgeBases, tools) | Same as LLMs |
| Notebooks | — | No entity type |

## 4. Decisions

| # | Decision |
|---|---|
| D1 | Two Liga connectors — **Liga-MLflow** and **Liga-JupyterHub** — with a shared `liga_aifabric` layer. No Liga-OpenWebUI/Ollama: LLMs and agents belong to the native entities. |
| D2 | **New service type `LigaJupyterHub`** (pipeline service) — OpenMetadata has no environment or notebook entity type and no custom entity types; why a pipeline service in §4a. |
| D3 | Profiles from the **spawn page** (hub login, as the POC), images from the **image-puller DaemonSet** (Kubernetes, read-only, optional), users/servers from the **hub REST API**. Never the hub secret. |
| D4 | Hub API access with the login session (the account is admin) or a dedicated **API token** (`read:users`, `read:servers`) when one exists — token preferred. |
| D5 | Environments carry their image(s) in a `ligaImages` custom property; **Liga-MLflow** draws environment → experiment lineage from the runs' image tags. |
| D6 | JupyterLab notebooks after this iteration (needs an access decision). |
| D7 | Read-only against JupyterHub and Kubernetes; credentials are `format: password` fields, never logged. |

## 4a. Where things appear in the UI — and why Liga-JupyterHub is a pipeline service

OpenMetadata groups services into fixed categories, each with its own tab in **Settings → Services**
and its own entity types: Database, Messaging, Dashboard, Pipeline, ML Model, Storage, Search, API,
Drive, Metadata, Security, LLM, MCP.

| Connector | Service category (tab) | Entities |
|---|---|---|
| Liga-MLflow | **ML Models** | ML model per registered model |
| Liga-MLflow (experiments) | **Pipelines** — a pipeline service the Liga-MLflow agent creates when missing (`<service>_experiments`); no connection or agent of its own, so MLflow is configured once | pipeline per experiment, runs as pipeline runs |
| Liga-JupyterHub | **Pipelines** | pipeline per spawn profile (environment), user server starts as pipeline runs |

Lineage crosses categories (environment → experiment → model), and Explore / search find every
entity regardless of its tab.

**OpenMetadata has no "environment" or "notebook" entity type, and this build has no custom entity
types, so one of these categories has to carry environments.** Pipeline is the only one that gives
environments a proper detail page, a run history **and** lineage to the MLflow experiments — which
is the point of tracking them:

| Category | Fit for JupyterHub environments |
|---|---|
| **Pipeline** (chosen) | An environment is a reusable runtime definition that runs sessions — pipeline + run history matches. A lineage node, so environment → experiment edges work (experiments are pipelines too); full UI (detail page, runs, owners, tags) and the standard ingestion framework. Caveat: the name — an environment is not strictly a pipeline. |
| Drive (directory / file) | Not for environments (images, CPU / memory are not files). A good home later for **JupyterLab notebooks**: folders per user or project, `.ipynb` as files. |
| ML Model | Holds models only. |
| LLM / MCP | For AI models and tool servers; no ingestion support in OSS 2.1.2. |
| Metadata | For other catalogs (Atlas, Amundsen), not shown as entities. |
| Storage (Container) | Object storage paths, not runtime containers (see below). |

**Why not Container (reviewed 2026-12-29, after the first live run).** A JupyterHub environment
resembles a Docker container, but an OpenMetadata *Container* is a storage asset, not a runtime
container: `entity/data/container.json` defines it as "an abstraction for any path (including the
top level eg. bucket in S3) storing data in an Object store such as S3, GCP, Azure". It belongs to a
storage service (S3, ADLS, GCS, CustomStorage) and its fields describe stored data (`prefix`,
`fullPath`, `fileFormats`, `numberOfObjects`, `size`, `dataModel`), with nothing for an image,
resources or instances. As Containers, environments would:

- be listed under Storage and in Explore as data assets, next to buckets;
- lose the run history (user server starts), which only pipelines have;
- share a category with the landing zones Liga-DI / Liga-BSL publish as Containers (where data sits),
  mixing compute with data locations;
- gain nothing in lineage: pipeline → pipeline edges (environment → experiment) already work.

Pipeline stays; task type and description can say "notebook environment" more explicitly if wanted.

Considered and rejected: putting the environments into the same pipeline service as the MLflow
experiments — two source systems and two agents writing into one service blurs ownership.

## 5. Cross-source lineage

```
 Table/Container ──► Experiment (pipeline, Liga-MLflow) ──► ML model (Liga-MLflow)
                         ▲
 Environment (pipeline, Liga-JupyterHub) ─┘
```
- **Environment → experiment**: runs tagged with the notebook image (`aifabric.image`, `JUPYTER_IMAGE_SPEC`), set by the notebook helper (§7); matched to `ligaImages`.
- **Table/container ↔ experiment**: run dataset inputs and the helper's `aifabric.inputs/outputs` tags, resolved exactly (`om:<fqn>`, `hive:db.table`, `hbase:ns:table`, `hdfs:/path`) — never by fuzzy match.
- **Experiment → ML model**: a model version's source run.

## 6. Liga-JupyterHub

### 6.1 Architecture

```
 UI  Settings ▸ Services ▸ Pipelines ▸ Add ▸ [Liga-JupyterHub]
         │ form ligaJupyterHubConnection.json
         ├─ Test Connection ─► runner ─► hub (+ Kubernetes)
         └─ Metadata agent ─► runner
              LigaJupyterHubSource (PipelineServiceSource)
                pipelines: one per profile (+ ligaImages) · statuses: one per user server start
              ─► metadata-rest sink ─► OpenMetadata
```

### 6.2 Connection schema — `connections/pipeline/ligaJupyterHubConnection.json`

```json
{
  "$id": "https://open-metadata.org/schema/entity/services/connections/pipeline/ligaJupyterHubConnection.json",
  "title": "LigaJupyterHubConnection",
  "javaType": "org.openmetadata.schema.services.connections.pipeline.LigaJupyterHubConnection",
  "definitions": {"ligaJupyterHubType": {"type": "string", "enum": ["LigaJupyterHub"], "default": "LigaJupyterHub"}},
  "properties": {
    "type": {"$ref": "#/definitions/ligaJupyterHubType", "default": "LigaJupyterHub"},
    "hubUrl": {"title": "JupyterHub URL", "description": "Hub base, e.g. http://aifabric:8686 (the /hub prefix is added).", "type": "string", "format": "uri"},
    "username": {"title": "Username", "description": "Hub account used to read the spawn page; an admin also lists users and servers.", "type": "string"},
    "password": {"title": "Password", "type": "string", "format": "password"},
    "apiToken": {"title": "API Token", "description": "Hub API token (scopes read:users, read:servers) for users and servers, instead of the login.", "type": "string", "format": "password"},
    "kubernetes": {"title": "Kubernetes", "type": "object", "properties": {
      "enabled": {"type": "boolean", "default": false, "description": "Read profile images from the image-puller DaemonSet (read-only, in-cluster or kubeconfig)."},
      "namespace": {"type": "string", "default": "jphub"},
      "imagePullerName": {"type": "string", "default": "continuous-image-puller"}
    }, "additionalProperties": false},
    "includeServers": {"title": "Include User Servers", "description": "Record user server starts as pipeline runs of their environment.", "type": "boolean", "default": true},
    "timeout": {"type": "integer", "default": 30},
    "verifySSL": {"$ref": "../../../../security/ssl/verifySSLConfig.json#/definitions/verifySSL", "default": "no-ssl"},
    "sslConfig": {"$ref": "../../../../security/ssl/verifySSLConfig.json#/definitions/sslConfig"},
    "pipelineFilterPattern": {"$ref": "../../../../type/filterPattern.json#/definitions/filterPattern"},
    "supportsMetadataExtraction": {"$ref": "../connectionBasicType.json#/definitions/supportsMetadataExtraction"}
  },
  "required": ["type", "hubUrl"],
  "additionalProperties": false
}
```
`pipelineService.json`: add `LigaJupyterHub` to the enum, javaEnums and `config.oneOf`.

### 6.3 Clients — `ligajupyterhub/`

| Module | Calls |
|---|---|
| `hub_client.py` (port of POC `jupyterhub.py`) | `GET /hub/api/` (version) · form login (`GET /hub/login` for `_xsrf`, `POST /hub/login`), session reused, re-login on 403/redirect · `GET /hub/spawn` → profiles (BeautifulSoup: display name, description, `limits_from_text` for CPU/memory/GPU, default flag, order) · `GET /hub/api/users?state=active` with session + `X-XSRFToken`, or `Authorization: token <apiToken>` → users with servers (name, started, last activity, pending, url, `state` when admin) |
| `k8s_client.py` (optional) | `AppsV1Api.read_namespaced_daemon_set(imagePullerName)` → `profilelist-<N>` = image of profile N, `singleuser` = default image; pods `component=singleuser-server` for node and resources of running servers |

### 6.4 Source and mapping — `ligajupyterhub/metadata.py`

`LigaJupyterHubSource(PipelineServiceSource)`; standard pipeline topology.

| OpenMetadata | Value |
|---|---|
| Pipeline per profile | name = slug of the display name (stable); displayName = display name; description: profile description, image (+ choices), CPU / memory / GPU, default, pre-pulled; task `notebook-server` (type `jupyter`); `sourceUrl` = spawn page; extension `ligaImages` = image(s), `ligaSource` |
| Pipeline status per server start | `executionId` = `<user>/<server>/<started>`; timestamp = started; Pending while running (`ready`), Successful once stopped; parameters: user, server name, last activity, node, image, resources |
| Profile of a server | `state.profile` / image match (admin), else unattributed (logged) |

Stale profiles are soft-deleted by the standard `markDeletedPipelines`. Custom properties
(`ligaImages` string on pipeline, `ligaSource`) registered in `prepare()`, idempotent.

### 6.5 Test Connection — `testConnections/pipeline/ligaJupyterHub.json`

| Step | Mandatory | Check |
|---|---|---|
| `CheckAccess` | yes | `/hub/api/` version + login or token |
| `GetEnvironments` | yes | spawn page profiles (count) |
| `GetServers` | no | users/servers listed (needs admin or token scopes) |
| `GetImages` | no | image-puller DaemonSet read (only when Kubernetes is enabled) |

## 7. Notebook lineage helper (`aifabric_lineage`)

Loaded into every kernel, the POC helper tags each MLflow run with the notebook image, user and
server (`aifabric.image`, `aifabric.user`, `aifabric.server`) and offers `log_inputs()` /
`log_outputs()` for data references (`hive:db.table`, `hbase:ns:table`, `hdfs:/path`, `om:<fqn>`).
Today no run carries these tags, so environment and data lineage stay empty until it is installed.

- Port `notebook/aifabric_lineage.py` + `ipython_config.py` to `ingestion/src/metadata/ingestion/source/liga_aifabric/notebook/` (Collate header), behaviour unchanged.
- Deployment guide: copy to `/opt/aifabric` and `/etc/ipython/ipython_config.py` in the singleuser images (or a postStart hook).
- Data scientists call `log_inputs/log_outputs` where automatic capture is not possible.

## 8. Shared layer and conventions

- `ingestion/src/metadata/ingestion/source/liga_aifabric/` (not a service type): HTTP session helpers (basic, bearer, form login with re-login), paging, the dataset reference parser and OpenMetadata resolver (exact / unique-suffix only), the notebook helper, `PROVENANCE.md` for ported POC code.
- REST clients rather than heavy libraries where a REST call suffices; version differences handled per call (404 = feature absent).
- Read-only against every AI Fabric system; credentials as `format: password` fields (encrypted, masked), never logged.
- Bounded caches; create-or-patch reconciliation so unchanged reruns create no new versions.
- Schema-first; regenerate Python / TS / bundled schemas; Collate header on ingestion files.

## 9. Backend, UI, tests (Liga-JupyterHub)

| Area | Change |
|---|---|
| Spec | `ligaJupyterHubConnection.json`; `pipelineService.json` enum/oneOf; regenerate |
| Service | `testConnections/pipeline/ligaJupyterHub.json`; no secret converter needed (`kubernetes` holds no secret); Java IT: round-trip with masked `password`/`apiToken` |
| UI | tile + icon, display name, `PipelineServiceUtils` loader, docs panel `public/locales/en-US/Pipeline/LigaJupyterHub.md`, beta list |
| Ingestion | `source/pipeline/ligajupyterhub/`, `source/liga_aifabric/`; example workflow `examples/workflows/ligajupyterhub.yaml` |
| Docs | `liga-local-debug.md` (`AI_FABARIC_*` keys, form steps); deployment guide (RBAC for the optional Kubernetes read: `get` daemonsets, `list` pods in `jphub`; notebook helper) |

| Test level | What |
|---|---|
| Unit — client | login with `_xsrf`, re-login, token mode, spawn page parsing (fixture HTML captured from the hub), users/servers shapes, image-puller mapping |
| Unit — mapping | profile → pipeline (slug stability), `ligaImages`, server → status, unattributed servers |
| Topology | fake hub (+ fake Kubernetes): records, stale profile deletion |
| Live (read-only) | AI Fabric hub: 6 environments with images; servers when running |
| Java IT / Playwright | service CRUD with masked secrets; form renders, Test Connection |

## 10. Phases and later work

| Phase | Scope | Done when |
|---|---|---|
| M1, M2 | Liga-MLflow models, then experiments/runs/lineage | see the Liga-MLflow design |
| J1 | Liga-JupyterHub: schema, hub client, profiles, servers, Test Connection, UI | 6 environments with images |
| N1 | Notebook helper packaging + deployment guide | a notebook-started run carries `aifabric.image/user/server`; `log_inputs` tags resolve to OpenMetadata tables |
| L1 | Environment → experiment lineage (Liga-MLflow, needs M2, J1, N1) | a notebook-started run links its environment to its experiment |
| H | Java ITs, Playwright, docs, images | PRs merged, images built |

M1 → M2; J1 and N1 independent; L1 last.

**Later / not in scope**
- **LLMs and agents** (Open WebUI, Ollama): native `llmService` / `llmModel` / `aiApplication`. OSS 2.1.2 has no LLM ingestion pipeline type or connector, so populating them is a separate decision (e.g. an LLM metadata pipeline type plus an Ollama/Open WebUI source on the native types).
- **JupyterLab notebooks** (per-user notebooks as tasks): needs an access decision — the contents API through the hub per running server (admin token), or the shared home volume.

## 11. Risks

| Risk | Mitigation |
|---|---|
| Spawn page HTML changes with a hub/KubeSpawner upgrade | Parser tested on a captured page; Test Connection fails clearly; Kubernetes images still work |
| Hub login vs LDAP lockout | One login per run, session reused; token mode preferred |
| No lineage until runs carry tags | Notebook helper (N1); unresolved references reported, never guessed |
| JupyterHub data is user-related (usernames, server names) | Publish only what the mapping needs; owners decided per deployment |
| Cluster access for the runner | Optional; read-only RBAC in `jphub`, documented in the deployment guide |

## 12. File inventory (Liga-JupyterHub and shared layer)

**New**
```
openmetadata-spec/.../connections/pipeline/ligaJupyterHubConnection.json
openmetadata-service/.../testConnections/pipeline/ligaJupyterHub.json
ingestion/src/metadata/ingestion/source/pipeline/ligajupyterhub/{__init__,hub_client,k8s_client,connection,metadata,service_spec}.py
ingestion/src/metadata/ingestion/source/liga_aifabric/{__init__,http,datasets,PROVENANCE.md}, notebook/{aifabric_lineage.py,ipython_config.py}
ingestion/src/metadata/examples/workflows/ligajupyterhub.yaml
ingestion/tests/unit/topology/pipeline/ligajupyterhub/**, resources (hub spawn page fixture)
openmetadata-ui/.../public/locales/en-US/Pipeline/LigaJupyterHub.md
openmetadata-ui/.../assets/img/service-icon-liga-jupyterhub.svg
```
**Changed**
```
openmetadata-spec/.../entity/services/pipelineService.json
openmetadata-ui/.../utils/{PipelineServiceUtils,ServiceIconUtils,EntityUtils.interface}.ts, constants/ServiceType.constant.ts
openmetadata-ui/.../src/generated/**, public/jsons/** (regenerated)
.github/java-tests/impact-map.json, docs/index.md, docs/liga-local-debug.md, docs/liga-pipelines-deployment.md
```

## 13. Implementation notes (2026-12-28)

Differences from the plan above, found while building against the live hub (JupyterHub 4.1.6, read-only):

- **Hub URL**: `AI_FABARIC_URL` is the spawn page (`.../hub/spawn`). The client keeps the path before `/hub` and drops the rest, so the root, `/hub` and `/hub/spawn` all work, and a host named `hub...` is not mistaken for the prefix.
- **Spawn page parsing** uses `lxml.html` (a declared ingestion dependency), not BeautifulSoup (not declared). The fixture `tests/unit/resources/liga/jupyterhub_spawn.html` is the live profile markup plus one profile with an image choice.
- **Runs**: `GET /hub/api/users?state=active` only shows servers that are up, so a run is written Pending. A later agent run closes it (Successful, `endTime` = the server's last activity) once the server is gone, by reading back the Pending runs of the last 30 days.
- **Servers**: a server belongs to its `user_options.profile`, else to the profile whose image it runs; any other server is logged and not recorded.
- **Secrets**: `sslConfig` is registered with `NestedConfigClassConverter`, as for Liga-MLflow.
- 31 unit tests: parsing, client (form login, session renewal, XSRF header, token, non-admin), mapping, source, test-connection checks.
- **First live run (2026-12-29, images `2.1.2-liga.8`, service `AIFabric_conn`)**: successful in 4.5 s.
  Source step 12 records, sink 18 written, 0 errors. Six environment pipelines, one per spawn profile,
  with description, CPU / memory and `ligaSource`. No `ligaImages` (Kubernetes access off, and the
  profiles offer no image choice) and no runs (no active user server at the time).
