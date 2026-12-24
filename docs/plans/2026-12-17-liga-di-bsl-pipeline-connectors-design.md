# Liga-DI and Liga-BSL Pipeline Connectors — Design & Implementation Plan

| | |
|---|---|
| Status | IMPLEMENTED (P0–P5), not yet run against a live OpenMetadata / Flare — see §17 |
| Date | 2026-12-17 |
| Base branch | `2.1.2` |
| Source POCs | `/home/zchen/ominte/ligameta-poc/dsllineage`, `/home/zchen/ominte/ligameta-poc/bsllineage` @ `4b9db3b` (read-only: copied, never modified) |

## 1. Summary

Add two first-class pipeline service types to OpenMetadata — **Liga-DI** (DI DSL pipelines deployed on
Flare 4) and **Liga-BSL** (BSL modules) — so an end user can pick them as tiles under
*Settings → Services → Pipelines → Add*, configure them in a typed form, browse what to ingest
(Flare environments / pipelines, or folders on a mounted volume), and run them as normal Metadata
agents. Each run parses the DSL text with the POC engines (copied into the ingestion tree), and
publishes pipelines, tables, containers, `locationId` and table/column lineage through the standard
ingestion sink. Entities that already exist are updated in place and versioned by OpenMetadata.

## 2. Decisions taken in review (2026-12-17)

| # | Decision |
|---|---|
| D1 | **Option B** — first-class service types (not the generic `CustomPipeline` + `sourcePythonClass`). |
| D2 | Two separate service types: `LigaDI` (display **Liga-DI**) and `LigaBSL` (display **Liga-BSL**). |
| D3 | Code is **imported (copied)** from `ligameta-poc`; nothing in `ligameta-poc` is changed. |
| D4 | Liga-DI DSL source: **Flare 4 API by default**, mounted volume optional. |
| D5 | Liga-BSL DSL source: **mounted volume by default**; a BSL online API is reserved in the schema and the fetcher interface now, implemented when the API exists. A BSL *definition* is a **subfolder** containing multiple `.dsl` files. *As built (2026-12-24): the BSL Designer source is implemented — see §17.* |
| D6 | User selects a Flare **environment** (stage, prod, …) from a list, or **browses** the mounted volume to pick DSL files / BSL subfolders — from the service form. |
| D7 | Tables/containers: **check existence; if present update, else create** — for all exported objects. Versioning comes from OpenMetadata entity versioning (§9.5). |
| D8 | Keep the **`locationId`** custom property — the cross-pipeline / cross-service join key. |
| D9 | Target **database and storage services are created automatically when missing** (`CustomDatabase` / `CustomStorage`, as the POC did); existing services are never modified (§9.4). |
| D10 | Copied POC Python files carry the **Collate Community License** header used throughout `ingestion/` (§10.3). |
| D11 | Tables/containers that disappear from the DSL are **not** soft-deleted in this iteration (§9.7). |
| D12 | DevOps / deployment mounts the DSL/BSL volume on every Airflow and K8s runner **at the same path** (§9.9). |
| D13 | Flare `getMasterEnv` is the source of **names and values** of the `${VAR}` environment variables wherever the response carries them (§9.2). *As built (2026-12-23): on the Flare 4 build in use, `getMasterEnv` lists names only; values come from the portal environment's `parameters` (`/environments/getEnvironment/{id}`) — see §17.* |

## 3. Goals / non-goals

**Goals**
- Liga-DI and Liga-BSL selectable in the UI with their own logo, form, Test Connection and docs panel.
- Runner-side fetching (Flare API or volume) — the ingestion runner, not the user's laptop, reads the DSL.
- Parity with the POC output: same entities, same names/FQNs, same lineage edges, same `locationId`.
- Idempotent re-runs: existing entities updated, history kept in entity versions.

**Non-goals (this iteration)**
- Pipeline run status / observability from Flare (deployment state ≠ run status). Possible later.
- Deleting tables/containers this connector created once the DSL no longer mentions them (pipelines are
  soft-deleted by the standard mechanism; tables/containers are not — §9.7).
- The BSL online API client (schema slot + interface only).
- Changing the POC repos or their console.

## 4. Background — what exists today

### 4.1 OpenMetadata
- `CustomPipeline` exists (`customPipelineConnection.json`) but only offers a free-text class name and
  untyped options, skips Test Connection — rejected (D1).
- Connector import convention: `metadata.ingestion.source.pipeline.<type.lower()>.{connection,metadata,service_spec}`
  (`ingestion/src/metadata/utils/importer.py`). So `LigaDI` → package `ligadi`, `LigaBSL` → `ligabsl`.
- `PipelineServiceSource` (`ingestion/.../source/pipeline/pipeline_service.py`) — topology runner,
  `yield_pipeline`, `yield_pipeline_lineage_details`, bulk lineage hook, stale-pipeline deletion.
- Sink (`ingestion/.../sink/metadata_rest.py`) accepts every `Create*Request` (PUT create-or-update),
  `PatchRequest(original_entity, new_entity)` (JSON patch), `OMetaCustomProperties` (registers a custom
  property on an entity type), `AddLineageRequest`, `OMetaLineageRequest` (lineage with override).
- **Automation workflows** (`entity/automations/workflow.json`, types `TEST_CONNECTION`,
  `QUERY_RUNNER`, …): the UI posts a request, the *ingestion runner* executes it
  (`metadata.automations.execute_runner.run_workflow` is a `singledispatch` on the request type), the UI
  polls the workflow for the response. This is how the UI can list Flare environments or a folder on the
  runner's volume without the server touching either (§8).
- Connection forms are RJSF via `FormBuilderV1`, which accepts custom `widgets`; per-type `uiSchema` is
  built in `utils/PipelineServiceUtils.ts#getPipelineConfig`.
- `antlr4-python3-runtime==4.9.2` is already pinned in `ingestion/setup.py` — the POC parsers run on it
  (bsllineage already does). The rest of the POC imports are stdlib (+ `requests` for Flare).

### 4.2 POCs

| Module | DI vs BSL | Fate in the connector |
|---|---|---|
| `parse.py`, `definitions.py`, `lineage.py`, `entities.py`, `exprs.py`, `model.py`, `build.py`, `grammar/*.g4` | **Diverged** (grammar fork, ~2k diff lines in lineage) | Copied per type into `ligadi/engine/`, `ligabsl/engine/` |
| `envvars.py`, `location_identity.py` | Identical | Copied once into `liga_common/` |
| `emit.py` (`target_of`, `om_name`, `om_data_type`, `_Emitter`) | Small diff (88 lines) | Ported once into `liga_common/om_mapper.py`; per-type differences become flags |
| `omclient.py` (REST plan, `PUT`/`PATCH`, 2.0.1 workarounds) | Identical | **Replaced** by sink records (§9) — not copied |
| `cli.py`, `scripts/*` | — | Not copied; `setup_location_custom_property.py` logic becomes `prepare()` (§9.6) |
| `ligameta/meta/flare.py` (`FlareClient`) | — | Ported into `liga_common/flare_client.py`, settings from the connection instead of `.env` |
| `tests/dsllineage`, `tests/bsllineage` | — | Ported into `ingestion/tests/unit/topology/pipeline/liga/` |

## 5. Architecture

```
 UI  Settings ▸ Services ▸ Pipelines ▸ Add ▸ [Liga-DI] [Liga-BSL]
      │  form = ligaDIConnection.json / ligaBSLConnection.json (+ Liga widgets)
      │      [Load environments] [Load pipelines] [Browse volume]
      │                 │  automation workflow LIGA_SOURCE_BROWSE (§8)
      │                 ▼
      │      ingestion runner ── Flare portal / DIEnvService, or mounted volume
      │
      ├─ Test Connection ─► automation TEST_CONNECTION ─► ligadi|ligabsl/connection.py
      └─ Metadata agent  ─► Airflow / K8s runner
                               MetadataWorkflow ─► LigaDISource | LigaBSLSource (LigaSourceBase)
                                 1 fetch units      FlareDIFetcher | VolumeFetcher | BslApiFetcher*
                                 2 ${VAR} resolve   env vars: Flare masterEnv ▸ volume envVars.json ▸ form overrides
                                 3 build_catalog    ligadi.engine | ligabsl.engine   (POC logic, unchanged)
                                 4 map              liga_common.om_mapper   → Liga model (tables/containers/pipelines/edges)
                                 5 reconcile        exists? → PatchRequest : Create*Request   (+ locationId)
                                 6 lineage          OMetaLineageRequest(override) / AddLineageRequest
                               ─► metadata-rest sink ─► OpenMetadata API
```
`*` reserved, not implemented yet.

### 5.1 Service granularity
**One OpenMetadata service per Flare environment** (e.g. `Liga-DI prod`, `Liga-DI stage`). The same
pipeline name is deployed to several environments; separate services keep pipeline FQNs unique and let
stale-deletion work per environment. Liga-BSL: one service per BSL root (typically one per environment).

### 5.2 Unit of analysis
The POC analyses all files of one invocation as **one unit** (definitions cross files).
- **Liga-DI**: unit = all selected pipelines of the environment (Flare) / all selected files (volume).
- **Liga-BSL**: unit = **one subfolder (module)**; each module is analysed separately
  (`analyze_all.py` semantics), `moduleMode: singleUnit` analyses all selected folders together.

## 6. Naming

| Thing | Liga-DI | Liga-BSL |
|---|---|---|
| `PipelineServiceType` enum | `LigaDI` | `LigaBSL` |
| Display name / tile | Liga-DI | Liga-BSL |
| Connection schema | `connections/pipeline/ligaDIConnection.json` | `connections/pipeline/ligaBSLConnection.json` |
| Python package | `metadata.ingestion.source.pipeline.ligadi` | `metadata.ingestion.source.pipeline.ligabsl` |
| Test connection def | `testConnections/pipeline/ligaDI.json` | `testConnections/pipeline/ligaBSL.json` |
| Docs panel | `public/locales/en-US/Pipeline/LigaDI.md` | `.../LigaBSL.md` |
| Icon | `assets/img/service-icon-liga-di.svg` | `assets/img/service-icon-liga-bsl.svg` |

## 7. Connection schemas

Shared definitions live in `connections/pipeline/liga/` (pattern already used by `airbyte/`, `nifi/`).

### 7.1 `liga/flareSource.json` (Liga-DI default)
```json
{
  "$id": "https://open-metadata.org/schema/entity/services/connections/pipeline/liga/flareSource.json",
  "title": "Flare 4 API",
  "javaType": "org.openmetadata.schema.services.connections.pipeline.liga.FlareSource",
  "type": "object",
  "properties": {
    "sourceType": {"type": "string", "enum": ["Flare"], "default": "Flare"},
    "portalUrl": {"title": "Flare Portal URL", "description": "UI portal base, e.g. http://host:8686/dataflare (login, environments, getDeployedDSL).", "type": "string", "format": "uri"},
    "diBaseUrl": {"title": "DI Base URL", "description": "DIEnvService base; per environment <base>/<env-segment>/DIEnvService.", "type": "string", "format": "uri"},
    "diUrlMap": {"title": "DI URL Overrides", "description": "Environment name or id → DIEnvService URL.", "type": "object", "additionalProperties": {"type": "string"}},
    "username": {"type": "string"},
    "password": {"type": "string", "format": "password"},
    "token": {"title": "Portal Token", "description": "Used instead of username/password; re-login on 401 when both are set.", "type": "string", "format": "password"},
    "diAuthHeader": {"title": "DI Authorization Header", "description": "e.g. 'Basic …'. Empty = reuse the portal bearer token.", "type": "string", "format": "password"},
    "environment": {"title": "Environment", "description": "Flare environment id (picked from the list).", "type": "string"},
    "environmentName": {"title": "Environment Name", "type": "string"},
    "pipelines": {"title": "Pipelines", "description": "Deployed pipeline names to ingest; empty = all deployed pipelines.", "type": "array", "items": {"type": "string"}, "uniqueItems": true},
    "timeout": {"type": "integer", "default": 60},
    "verifySSL": {"$ref": "../../../../../security/ssl/verifySSLConfig.json#/definitions/verifySSL", "default": "validate"},
    "sslConfig": {"$ref": "../../../../../security/ssl/verifySSLConfig.json#/definitions/sslConfig"}
  },
  "required": ["portalUrl", "environment"],
  "additionalProperties": false
}
```
Login, path templates and DI URL derivation follow `ligameta/meta/flare.py` (`/authentication/login`
with base64 body, `/environments/getEnvironments`, `/pipeline/getDeployedPipelines`,
`/masterEnv/getMasterEnv`, `/pipeline/getDeployedDSL/{id}/{envId}/{version}`); the paths are constants,
not form fields.

### 7.2 `liga/volumeSource.json`
```json
{
  "title": "Mounted Volume",
  "javaType": "org.openmetadata.schema.services.connections.pipeline.liga.VolumeSource",
  "type": "object",
  "properties": {
    "sourceType": {"type": "string", "enum": ["Volume"], "default": "Volume"},
    "rootPath": {"title": "Root Path", "description": "Directory on the ingestion runner (mounted volume). Browsing never leaves it.", "type": "string"},
    "selections": {"title": "Selected Files / Folders", "description": "Paths relative to Root Path. Liga-DI: .dsl files or folders; Liga-BSL: module subfolders. Empty = everything under Root Path.", "type": "array", "items": {"type": "string"}, "uniqueItems": true},
    "filePattern": {"title": "File Pattern", "type": "string", "default": "*.dsl"},
    "envVarsFile": {"title": "Env Vars File", "description": "envVars.json (EnvKV) relative to Root Path.", "type": "string", "default": "envVars/envVars.json"}
  },
  "required": ["rootPath"],
  "additionalProperties": false
}
```

### 7.3 `liga/bslApiSource.json` (reserved)
```json
{
  "title": "BSL API (not yet available)",
  "javaType": "org.openmetadata.schema.services.connections.pipeline.liga.BslApiSource",
  "type": "object",
  "properties": {
    "sourceType": {"type": "string", "enum": ["BslApi"], "default": "BslApi"},
    "hostPort": {"type": "string", "format": "uri"},
    "token": {"type": "string", "format": "password"},
    "environment": {"type": "string"},
    "modules": {"type": "array", "items": {"type": "string"}, "uniqueItems": true}
  },
  "additionalProperties": true
}
```
Selecting it fails Test Connection with "BSL API not available yet" until the fetcher lands.

### 7.4 `liga/publishOptions.json` (shared target + behaviour)
```json
{
  "title": "Publish Options",
  "javaType": "org.openmetadata.schema.services.connections.pipeline.liga.PublishOptions",
  "type": "object",
  "properties": {
    "databaseServiceName": {"title": "Database Service", "description": "Database service for Hive destinations / jdbc and kafka origins. Created as CustomDatabase when it does not exist.", "type": "string"},
    "storageServiceName": {"title": "Storage Service", "description": "Storage service for landing-zone origins and file destinations. Created as CustomStorage when it does not exist.", "type": "string"},
    "databaseName": {"type": "string", "default": "dsl"},
    "defaultSchemaName": {"type": "string", "default": "dsl"},
    "updateExistingColumns": {"title": "Update Columns Of Entities Not Created By Liga", "description": "Off: entities owned by another connector (e.g. Hive) only get locationId and lineage.", "type": "boolean", "default": false},
    "locationIdOverwrite": {"title": "Overwrite locationId", "description": "Off: an existing different locationId is kept (POC OM_LOCATION_OVERWRITE=false).", "type": "boolean", "default": false},
    "includeStages": {"type": "boolean", "default": false},
    "collapseStages": {"type": "boolean", "default": true},
    "columnLineage": {"type": "boolean", "default": true},
    "envVarOverrides": {"title": "Environment Variable Overrides", "description": "${VAR} values that win over Flare masterEnv / envVars.json.", "type": "object", "additionalProperties": {"type": "string"}}
  },
  "required": ["databaseServiceName", "storageServiceName"],
  "additionalProperties": false
}
```

### 7.5 `ligaDIConnection.json`
```json
{
  "$id": "https://open-metadata.org/schema/entity/services/connections/pipeline/ligaDIConnection.json",
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "title": "LigaDIConnection",
  "description": "Liga-DI: DI DSL pipelines deployed on Flare 4.",
  "type": "object",
  "javaType": "org.openmetadata.schema.services.connections.pipeline.LigaDIConnection",
  "definitions": {"ligaDIType": {"type": "string", "enum": ["LigaDI"], "default": "LigaDI"}},
  "properties": {
    "type": {"$ref": "#/definitions/ligaDIType", "default": "LigaDI"},
    "dslSource": {"title": "DSL Source", "oneOf": [{"$ref": "liga/flareSource.json"}, {"$ref": "liga/volumeSource.json"}]},
    "publish": {"title": "Publish Options", "$ref": "liga/publishOptions.json"},
    "includeDslObjects": {"type": "boolean", "default": false},
    "pipelineFilterPattern": {"$ref": "../../../../type/filterPattern.json#/definitions/filterPattern", "title": "Default Pipeline Filter Pattern"},
    "supportsMetadataExtraction": {"$ref": "../connectionBasicType.json#/definitions/supportsMetadataExtraction"}
  },
  "required": ["type", "dslSource", "publish"],
  "additionalProperties": false
}
```

### 7.6 `ligaBSLConnection.json`
Same shape with `type: LigaBSL`, `dslSource.oneOf: [volumeSource, bslApiSource]` (volume first =
default), `includeDslObjects` default **true** (BSL modules define no `pipeline` blocks — without
schemas/caches/entities the POC produces zero edges), plus:
```json
"moduleMode": {"title": "Module Mode", "type": "string", "enum": ["perModule", "singleUnit"], "default": "perModule"}
```

### 7.7 `pipelineService.json`
Add `LigaDI`, `LigaBSL` to `pipelineServiceType.enum` and `javaEnums`, and the two `$ref`s to
`pipelineConnection.config.oneOf`.

## 8. Browsing from the form — automation workflow `LIGA_SOURCE_BROWSE`

Only the runner can reach Flare (cluster network) and the mounted volume, so listing runs there.

### 8.1 Schemas
- `workflow.json`: add `LIGA_SOURCE_BROWSE` to `workflowType`; add the request/response refs to the
  `request` / `response` `oneOf`s.
- `entity/automations/ligaSourceBrowseRequest.json`
  ```json
  {"title": "LigaSourceBrowseRequest",
   "javaType": "org.openmetadata.schema.entity.automations.LigaSourceBrowseRequest",
   "type": "object",
   "properties": {
     "action": {"type": "string", "enum": ["LIST_ENVIRONMENTS", "LIST_PIPELINES", "LIST_FOLDER"]},
     "connection": {"description": "LigaDI or LigaBSL connection as typed in the form.", "$ref": "../services/pipelineService.json#/definitions/pipelineConnection"},
     "serviceName": {"$ref": "../../type/basic.json#/definitions/entityName"},
     "path": {"description": "LIST_FOLDER: path relative to rootPath ('' = root).", "type": "string", "default": ""}
   },
   "required": ["action", "connection"], "additionalProperties": false}
  ```
- `entity/automations/response/ligaSourceBrowseResponse.json`
  ```json
  {"title": "LigaSourceBrowseResponse", "type": "object",
   "properties": {
     "items": {"type": "array", "items": {"type": "object", "properties": {
       "id": {"type": "string"}, "name": {"type": "string"},
       "kind": {"type": "string", "enum": ["environment", "pipeline", "folder", "file"]},
       "path": {"type": "string"}, "version": {"type": "string"}, "status": {"type": "string"},
       "dslFileCount": {"type": "integer"}, "description": {"type": "string"}}}},
     "truncated": {"type": "boolean"}, "error": {"type": "string"}}}
  ```

### 8.2 Runner
`ingestion/src/metadata/automations/liga_browse.py`, registered on `run_workflow`:
- `LIST_ENVIRONMENTS` → `FlareClient.environments()` (id, name, status; never URLs with credentials).
- `LIST_PIPELINES` → `FlareClient.pipelines(env)` (latest version per id; name, version, status).
- `LIST_FOLDER` → entries of `rootPath/path`; `realpath` must stay under `realpath(rootPath)` (no `..`,
  no symlink escape), directories + `*.dsl` files only, per-folder `dslFileCount` (a BSL module = a
  folder with `dslFileCount > 0`), capped at 1000 entries (`truncated`).
- Read-only. Errors go to `response.error`; secrets never appear in the response.
- Imported from `execute_runner` so the `singledispatch` registration happens at startup.

### 8.3 Backend
- `WorkflowResource`: add `case LIGA_SOURCE_BROWSE` to the authorization switch with the same rule as
  `TEST_CONNECTION` (user can create/edit pipeline services).
- `WorkflowClassConverter`: convert/encrypt the `connection` inside `LigaSourceBrowseRequest` the way it
  does for `TestServiceConnectionRequest`.
- Workflows are transient: the UI deletes the workflow after reading the response (same as test
  connection).

### 8.4 UI flow
1. User fills Flare URL + credentials → **Load environments** → dropdown (stage / prod / …) →
   writes `dslSource.environment` + `environmentName`.
2. **Load pipelines** (optional) → multi-select → `dslSource.pipelines` (empty = all).
3. Volume: **Browse** → folder navigator (breadcrumb + list) under `rootPath` → selected files / BSL
   module folders → `dslSource.selections`.

## 9. Ingestion source

### 9.1 Layout
```
ingestion/src/metadata/ingestion/source/pipeline/
  liga_common/                      # shared, not a service type
    __init__.py
    PROVENANCE.md                   # POC path + commit per copied file, copy rules
    envvars.py                      # copy (identical in both POCs)
    location_identity.py            # copy (identical); imports adapted to the engine model protocol
    flare_client.py                 # port of ligameta/meta/flare.py, settings from FlareSource
    fetchers.py                     # DslUnit, DslFetcher ABC, FlareDIFetcher, VolumeFetcher, BslApiFetcher (stub)
    om_mapper.py                    # port of emit.py: target_of, om_name, om_data_type, _Emitter → LigaModel
    reconcile.py                    # exists? → PatchRequest : Create*Request; locationId merge
    custom_properties.py            # ensure locationId / ligaSource / ligaVersion properties
    base_source.py                  # LigaSourceBase(PipelineServiceSource)
    browse.py                       # shared listing used by connection.py and automations/liga_browse.py
  ligadi/
    __init__.py
    engine/                         # copy of dsllineage/dsllineage/{parse,definitions,lineage,entities,exprs,model,build}.py
    connection.py                   # LigaDIConnection client + test_connection steps
    metadata.py                     # LigaDISource(LigaSourceBase)
    service_spec.py
  ligabsl/
    engine/                         # copy of bsllineage/bsllineage/...
    connection.py
    metadata.py                     # LigaBSLSource(LigaSourceBase)
    service_spec.py
ingestion/src/metadata/generated/antlr/liga/{didsl,bsl}/   # generated parsers (§10.2)
```

### 9.2 Fetchers
```python
@dataclass(frozen=True)
class DslFile:
    name: str          # relative path or "<pipeline>.dsl"
    text: str

@dataclass(frozen=True)
class DslUnit:
    name: str                          # DI: environment name; BSL: module folder name
    files: tuple[DslFile, ...]
    env_vars: Mapping[str, str]        # resolved ${VAR} table
    facts: Mapping[str, Mapping[str, Any]]   # per pipeline: flareId, version, status, createdBy

class DslFetcher(ABC):
    def units(self) -> Iterator[DslUnit]: ...
    def test_access(self) -> None: ...
```
- **FlareDIFetcher**: login → environment → `getDeployedPipelines` (latest version per id, skip
  `version -1`) → filter by `pipelines` + `pipelineFilterPattern` → `getDeployedDSL` per pipeline →
  env vars from `getMasterEnv` (below) → one `DslUnit` for the environment. Per-pipeline failures
  become `StackTraceError`s in the workflow status; the run continues.
- **Env vars from Flare (D13)**: `GET <DIEnvService>/masterEnv/getMasterEnv` → `envVariables[]`. Each
  entry gives a name (`name` / `key` / `varName`) and, where present, a value (`value` / `val` /
  `defaultValue`); names are normalised to the `${NAME}` placeholder form the POC `EnvKV` uses. Entries
  without a value are reported once as a warning and left for `envVarOverrides`. Values are used only for
  substitution: they are never logged, never written to entity descriptions (only the resolved paths the
  POC already records), and never returned by `LIGA_SOURCE_BROWSE`. Unlike the POC console's
  `FlareClient.environment()` (which returns names only, for display), the connector's
  `flare_client.env_variables(env) -> dict[str, str]` returns the values to the fetcher.
- **VolumeFetcher**: reads `rootPath` + `selections` + `filePattern`; DI → one unit; BSL `perModule` →
  one unit per folder that directly contains `.dsl` files (the POC module rule), `singleUnit` → one.
  Env vars from `envVarsFile` (`EnvKV`).
- **BslApiFetcher**: raises `NotImplementedError("BSL API not available yet")`; contract: list modules,
  return each module's files as one `DslUnit`.
- Env var precedence: `publish.envVarOverrides` > Flare masterEnv / `envVars.json`. Substitution is the
  POC `envvars.py` (line numbers preserved, unresolved placeholders reported as warnings).

### 9.3 `LigaSourceBase`
```python
class LigaSourceBase(PipelineServiceSource):
    engine: ClassVar[LigaEngine]              # build_catalog_from_text + model kinds, set by subclass
    def prepare(self):                         # ensure custom properties; fetch + build + map all units
    def get_pipelines_list(self): ...          # LigaPipeline items from the mapped model
    def get_pipeline_name(self, p): ...
    def yield_pipeline(self, p): ...           # CreatePipelineRequest (tasks = stages / module files)
    def yield_pipeline_lineage_details(self, p): ...   # edges attributed to p
    def yield_pipeline_status(self, p): ...    # nothing (non-goal)
```
Topology: subclass `PipelineServiceTopology` and insert a node **`liga_asset` before `pipeline`**,
producer `get_liga_assets`, stages for `DatabaseService`, `StorageService` (only when missing, D9),
`Database`, `DatabaseSchema`, `Table`, `Container` (each yields a `Create*Request` or a `PatchRequest`). The sink writes synchronously, so every table/container exists
before the first lineage edge is resolved.

**Pipelines per type**
- Liga-DI: one `Pipeline` per DSL `pipeline` object; tasks = stages; `sourceUrl` = Flare portal link
  when Flare; Flare facts (id, version, status, createdBy) in description and `ligaVersion`.
- Liga-BSL: one `Pipeline` **per module** (BSL has no `pipeline` blocks), tasks = module files
  (`entity`, `entity.upd.state1`, `populate.caches`, …), so every BSL edge is attributed to a pipeline.

### 9.4 Mapping (POC → sink records)

| POC (`omclient.build_plan`) | Connector |
|---|---|
| `PUT` database/storage/pipeline service (skip if exists) | D9: `metadata.get_by_name` first; when missing, `CreateDatabaseServiceRequest` (`serviceType: CustomDatabase`, `connection.config.type: CustomDatabase`) / `CreateStorageServiceRequest` (`CustomStorage`), description `Created by <Liga-DI\|Liga-BSL> service <name>`. An existing service is never updated, so its real connection is never overwritten. The pipeline service is the Liga service itself. |
| `PUT /v1/databases`, `/v1/databaseSchemas` | `CreateDatabaseRequest`, `CreateDatabaseSchemaRequest` — only when missing |
| `PUT /v1/tables` | §9.5 (create or patch) |
| `PUT /v1/containers` (`prefix`, `dataModel`) | §9.5 |
| `PATCH` extension / description fix (2.0.1 bugs) | Folded into the `PatchRequest` (§9.5) — always a patch for existing entities, so the bug does not matter |
| `PUT /v1/pipelines` | `CreatePipelineRequest` |
| `PUT /v1/lineage` (FQN → id lookup) | `OMetaLineageRequest(override_lineage=True)` per pipeline (removes edges the DSL no longer has); ids via `metadata.get_by_name` |

Names, FQNs, data types, routing (`target_of`), stage collapsing, schema-name lower-casing and the
description facts are the POC's, unchanged — parity is tested (§12.2).

### 9.5 Exists → update, else create; versioning (D7)
For each mapped table/container, `metadata.get_by_name(fqn, fields=["columns", "extension", "description", "dataModel"])`:

| State | Action |
|---|---|
| Missing | `Create*Request` with columns, description facts, `extension = {locationId, ligaSource}` |
| Exists, `extension.ligaSource` set (**Liga-managed**) | `PatchRequest(original, new, override_metadata=True)`: columns, displayName, description facts, extension |
| Exists, not Liga-managed (e.g. ingested by Hive/HDFS) | `PatchRequest` limited to `extension.locationId` and the `- locationId:` description line (POC merge semantics); columns only if `updateExistingColumns` |

`locationId` merge: set when absent; when a different value exists keep it unless `locationIdOverwrite`
(POC `OM_LOCATION_OVERWRITE`), and log a warning with both values.

**Versioning** is OpenMetadata's built-in entity versioning: every create/patch that changes something
bumps the entity version (0.1 → 0.2; a backward-incompatible change such as a removed column bumps the
major), stores a `changeDescription`, and shows it in the entity's *Versions* tab and activity feed. No
extra storage is needed. In addition:
- the Flare pipeline version is recorded on the `Pipeline` as `extension.ligaVersion` and in its
  description, so the OpenMetadata version history of a pipeline lines up with Flare deployments;
- unchanged re-runs produce no new versions (the patch is empty).

### 9.6 Custom properties (D8)
`prepare()` yields `OMetaCustomProperties` (idempotent) for:

| Property | Type | Entity types | Purpose |
|---|---|---|---|
| `locationId` | integer | table, container | FNV-1a 64-bit of the location key (POC `location_identity.py`), the cross-pipeline/service join key |
| `ligaSource` | string | table, container, pipeline | `Liga-DI:<service>` / `Liga-BSL:<service>` — marks Liga-managed entities (§9.5) |
| `ligaVersion` | string | pipeline | Flare deployed version / BSL module file hash |

If the ingestion bot lacks permission to edit types, the run logs one error and continues without
extensions; Test Connection step `CheckCustomProperties` (non-mandatory) reports it up front. The
2.0.1 quirks noted in `setup_location_custom_property.py` (propertyType reference needs `name`/`fqn`,
`?fields=customProperties`) are handled by `OMetaCustomProperties` / ometa; verify on 2.1.2.

### 9.7 Stale handling
- Pipelines: standard `markDeletedPipelines` — pipelines of this service not seen in the run are
  soft-deleted.
- Lineage: per-pipeline override removes edges no longer produced.
- Tables/containers: never deleted by this connector in this iteration (D11) — they may be shared with
  other connectors. A later iteration can soft-delete Liga-managed ones (`extension.ligaSource` = this
  service) that no run produced.
- Auto-created target services (D9) are never deleted by the connector.

### 9.9 Deployment — mounted volume (D12)
- DevOps mounts the DSL/BSL volume **read-only** at the **same path on every runner**: the Airflow
  workers and, with the K8s pipeline runner, the ingestion job pod template (mounting it only on the
  scheduler is not enough). Suggested convention: `/opt/liga/dsl` (Liga-DI) and `/opt/liga/bsl`
  (Liga-BSL); `rootPath` in the service form is that path.
- `LIGA_SOURCE_BROWSE` runs on the same runners, so browsing shows exactly what the agent will read.
- Test Connection `CheckAccess` fails with "rootPath not found on the runner" when the mount is missing.
- The docs panels (`LigaDI.md`, `LigaBSL.md`) and the example YAMLs state the mount requirement;
  `docker/development/docker-compose*.yml` gets a commented example volume for local testing.

### 9.8 Test Connection
`testConnections/pipeline/ligaDI.json`

| Step | Mandatory | Check |
|---|---|---|
| `CheckAccess` | yes, short-circuit | Flare login + `getEnvironments`, or `rootPath` readable |
| `GetPipelines` | yes | ≥1 deployed pipeline in the environment / ≥1 `.dsl` in the selection |
| `ParseDsl` | yes | fetch + parse one DSL with the engine, no syntax errors |
| `CheckTargetServices` | yes | database + storage services exist, or the bot is allowed to create them (D9) |
| `CheckCustomProperties` | no | `locationId` registered or registrable |

`ligaBSL.json`: same with `GetModules` instead of `GetPipelines`; `BslApi` source fails `CheckAccess`
with "not available yet".

## 10. Importing the POC code (D3)

### 10.1 Copy rules
- Copy files verbatim from `ligameta-poc` @ `4b9db3b`; record each in `liga_common/PROVENANCE.md`
  (source path, commit, sha256).
- Allowed edits: import paths (`from ._antlr` → `metadata.generated.antlr.liga.didsl`), the license
  header, and removing CLI/print/`.env` code. No logic changes — logic fixes go to the POC first, then are
  re-copied.
- `scripts/liga/sync_from_poc.py --check` compares copied files (minus the allowed header/import edits)
  with the POC tree and fails on drift; used in a unit test when the POC path is present, skipped
  otherwise.
- Ruff/pyright: exclude `*/ligadi/engine/*`, `*/ligabsl/engine/*` and `generated/antlr/liga/**` from
  format/lint so re-syncs produce clean diffs.

### 10.2 Parsers
- Store the **stripped** grammars (Java action blocks removed, the output of POC `gen_parser.py`) at
  `openmetadata-spec/src/main/antlr4/com/ligadata/didsl/DIDSL{,Lex}.g4` and `.../bsl/DIDSL{,Lex}.g4`.
- New Makefile target `py_liga_antlr` (both grammars are called `DIDSL`, so they cannot share
  `py_antlr`'s glob/output dir):
  ```make
  py_liga_antlr:  ## Generate the Python parsers for the Liga DI DSL and BSL grammars
  	antlr4 -Dlanguage=Python3 -visitor -o ingestion/src/metadata/generated/antlr/liga/didsl -Xexact-output-dir openmetadata-spec/src/main/antlr4/com/ligadata/didsl/*.g4
  	antlr4 -Dlanguage=Python3 -visitor -o ingestion/src/metadata/generated/antlr/liga/bsl   -Xexact-output-dir openmetadata-spec/src/main/antlr4/com/ligadata/bsl/*.g4
  ```
  and add it to `make generate`. Uses the repo's pinned ANTLR 4.9.2 CLI (`install_antlr_cli`).

### 10.3 Licensing (D10)
Every copied and new Python file under `ingestion/` gets the Collate Community License 1.0 header,
copied from a sibling file (e.g. `ingestion/src/metadata/automations/runner.py`). The header is one of
the allowed edits in §10.1; `sync_from_poc.py --check` strips it before comparing. Generated ANTLR
parsers keep the generator's header, like the existing `generated/antlr` output.

## 11. Backend (Java) changes

| File | Change |
|---|---|
| `openmetadata-service/src/main/resources/json/data/testConnections/pipeline/ligaDI.json`, `ligaBSL.json` | Test connection definitions (§9.8) |
| `secrets/converter/LigaDIConnectionClassConverter.java`, `LigaBSLConnectionClassConverter.java` | Resolve `dslSource` `oneOf` (Flare/Volume/BslApi) so passwords/tokens are encrypted — same pattern as `WherescapeConnectionClassConverter` |
| `secrets/converter/ClassConverterFactory.java` | Register both converters |
| `secrets/converter/WorkflowClassConverter.java` | Handle `LigaSourceBrowseRequest` |
| `resources/automations/WorkflowResource.java` | `LIGA_SOURCE_BROWSE` authorization case |
| `.github/java-tests/impact-map.json` | Own the new classes and ITs |

POJOs, enums and Pydantic/TS types are generated (`make generate`).

## 12. Tests

### 12.1 Unit (pytest, `ingestion/tests/unit/topology/pipeline/liga/`)
- Ported POC suites: `test_parse`, `test_definitions`, `test_lineage`, `test_envvars`, `test_emit`,
  `test_corpus` (DI) and `test_bsl`, `test_bsl_project` (BSL). Fixtures copied under
  `tests/unit/resources/liga/{dsls,bsls}`.
- `test_fetchers.py`: Volume DI/BSL unit building, path confinement, env-var precedence; Flare via a
  `requests` mock (HTTP boundary only): login, token refresh on 401, latest-version pick, `-1` skip.
- `test_reconcile.py`: missing → create; Liga-managed → full patch; foreign → locationId-only patch;
  locationId keep vs overwrite; missing target services → `Create*ServiceRequest`, existing → no record.
- `test_flare_env_vars.py`: `getMasterEnv` name/value shapes → `${NAME}` table; entries without a value
  warned and filled from overrides; values absent from logs and browse responses.
- `test_browse.py`: `LIST_FOLDER` cannot escape `rootPath` (`..`, symlink), cap + `truncated`.

### 12.2 Golden parity
Run `LigaSourceBase` (volume, no server) on `dsls/CCN_CDR.dsl`, `dsls/DPI_CDR.dsl` and `bsls/vas`, collect
the sink records, and compare entity FQNs, columns, `locationId`s and lineage edges with the POC's
`out/**/om/requests.json`.

### 12.3 Integration
- Python: workflow against the dev Docker OpenMetadata (`docker/development`) — run twice; assert entity
  versions bump only when the DSL changes, lineage edges with pipeline attribution, `locationId` on a
  pre-existing (foreign) table without changed columns.
- Java IT: create `LigaDI` / `LigaBSL` services through the API (connection round-trip, secrets
  masked); `LIGA_SOURCE_BROWSE` workflow authorization.
- Playwright: add Liga-DI service (volume source, browse, select, save), connection form renders, docs
  panel shows.

## 13. UI changes

| File | Change |
|---|---|
| `utils/PipelineServiceUtils.ts` | Loaders for `ligaDIConnection.json` / `ligaBSLConnection.json`; per-type `uiSchema` binding the Liga widgets (`dslSource.environment` → `LigaEnvironmentWidget`, `dslSource.pipelines` → `LigaPipelinesWidget`, `dslSource.selections` → `LigaVolumeBrowserWidget`) |
| `components/Settings/Services/ServiceConfig/ConnectionConfigForm.tsx` | Pass the Liga widgets + `formContext` (current form data, service type) to `FormBuilderV1` |
| `components/Settings/Services/ServiceConfig/LigaSourceWidgets/` (new) | The three widgets + `useLigaSourceBrowse` hook (add → trigger → poll → delete workflow via `rest/workflowAPI.ts`); built from `openmetadata-ui-core-components` (Select, Button, list), no Ant Design |
| `utils/ServiceIconUtils.ts` + `assets/img/service-icon-liga-{di,bsl}.svg` | Logos |
| `utils/EntityUtils.interface.ts` | Display names `Liga-DI`, `Liga-BSL` |
| `public/locales/en-US/Pipeline/LigaDI.md`, `LigaBSL.md` | Form docs panel |
| `locale/languages/*.json` | Widget strings (`yarn i18n`) |
| `constants/ServiceType.constant.ts` | Add both to the beta list |
| `generated/**` | From `make generate` |

## 14. Implementation phases

| Phase | Scope | Done when |
|---|---|---|
| **P0 Engine import** | Grammars + `py_liga_antlr`; copy engines, `envvars`, `location_identity`; `PROVENANCE.md` + sync check; port POC unit tests | Ported POC tests green on 4.9.2 runtime, Python 3.10 |
| **P1 Spec + backend** | §7 schemas, `pipelineService.json`, `make generate`; test-connection defs; class converters; Java IT for service CRUD | Services can be created via API; generated models compile |
| **P2 Source (volume)** | `liga_common` mapper / reconcile / target-service auto-create / custom properties / base source; `LigaDISource`, `LigaBSLSource`; `VolumeFetcher`; example YAMLs `examples/workflows/ligadi.yaml`, `ligabsl.yaml` | Golden parity (§12.2) green; `metadata ingest -c ligadi.yaml` against Docker OM shows pipelines, tables, containers, lineage, locationId; second run creates no new versions |
| **P3 Flare** | `flare_client.py` (incl. `env_variables` with values, D13), `FlareDIFetcher`, test connection | Ingest from a real Flare environment (stage) |
| **P4 Browse** | `LIGA_SOURCE_BROWSE` schemas, runner handler, `WorkflowResource`, `WorkflowClassConverter` | Workflow returns environments / pipelines / folders; escape tests green |
| **P5 UI** | Tiles, icons, forms, widgets, docs panels, i18n; Playwright | User creates both services, picks an env / browses a folder, tests the connection and runs the agent from the UI |
| **P6 Hardening** | Python + Java ITs, `java-affected-tests`, checkstyles, docs, `docs/index.md` | PR ready |

P2 can be demoed before P1 lands by running `LigaDISource` through a `CustomPipeline` service
(`sourcePythonClass`), since the source class is the same.

## 15. Risks and resolved questions

| # | Item | Mitigation |
|---|---|---|
| R1 | Ingestion bot may not be allowed to register custom properties | Non-mandatory Test Connection step + one-time admin action documented in `LigaDI.md` |
| R2 | `PatchRequest` column semantics (`ALLOWED_COLUMN_FIELDS`) may skip some column changes on Liga-managed tables | Covered by `test_reconcile.py` + IT; fall back to `Create*Request` PUT for Liga-managed entities if needed |
| R3 | Some `getMasterEnv` entries may lack a value (e.g. secrets masked by Flare) | D13: values are taken wherever present; missing ones are warned once and filled from `envVarOverrides`; field names verified against stage in P3 |
| R4 | Runner must reach Flare portal and the per-env DIEnvService | `diUrlMap` overrides; Test Connection reports which URL failed |
| R5 | Same pipeline name in several Flare environments | One service per environment (§5.1) |
| R6 | Ingestion bot may lack permission to create database/storage services (D9) | `CheckTargetServices` reports it; the admin grants it or creates the two services once |

| Question | Resolution (2026-12-17) |
|---|---|
| Q1 Create missing target services? | Yes, automatically when missing — D9 |
| Q2 License header for copied code? | Collate Community License, as in `ingestion/` — D10 |
| Q3 Soft-delete vanished tables/containers? | Not in this iteration — D11 |
| Q4 Who mounts the volume, same path everywhere? | DevOps / deployment; same path on every runner — D12, §9.9 |

## 16. File inventory

**New**
```
openmetadata-spec/src/main/resources/json/schema/entity/services/connections/pipeline/ligaDIConnection.json
openmetadata-spec/src/main/resources/json/schema/entity/services/connections/pipeline/ligaBSLConnection.json
openmetadata-spec/src/main/resources/json/schema/entity/services/connections/pipeline/liga/{flareSource,volumeSource,bslApiSource,publishOptions}.json
openmetadata-spec/src/main/resources/json/schema/entity/automations/ligaSourceBrowseRequest.json
openmetadata-spec/src/main/resources/json/schema/entity/automations/response/ligaSourceBrowseResponse.json
openmetadata-spec/src/main/antlr4/com/ligadata/{didsl,bsl}/DIDSL{,Lex}.g4
openmetadata-service/src/main/resources/json/data/testConnections/pipeline/{ligaDI,ligaBSL}.json
openmetadata-service/src/main/java/org/openmetadata/service/secrets/converter/{LigaDI,LigaBSL}ConnectionClassConverter.java
ingestion/src/metadata/ingestion/source/pipeline/{liga_common,ligadi,ligabsl}/**
ingestion/src/metadata/automations/liga_browse.py
ingestion/src/metadata/examples/workflows/{ligadi,ligabsl}.yaml
ingestion/tests/unit/topology/pipeline/liga/**, ingestion/tests/unit/resources/liga/**
scripts/liga/sync_from_poc.py
openmetadata-ui/.../ui/src/components/Settings/Services/ServiceConfig/LigaSourceWidgets/**
openmetadata-ui/.../ui/src/assets/img/service-icon-liga-{di,bsl}.svg
openmetadata-ui/.../ui/public/locales/en-US/Pipeline/{LigaDI,LigaBSL}.md
```
**Changed**
```
openmetadata-spec/.../entity/services/pipelineService.json
openmetadata-spec/.../entity/automations/workflow.json
Makefile (py_liga_antlr, generate)
ingestion/pyproject.toml (ruff/pyright excludes)
docker/development/docker-compose*.yml (commented example DSL/BSL volume, §9.9)
ingestion/src/metadata/automations/execute_runner.py (import liga_browse)
openmetadata-service/.../secrets/converter/{ClassConverterFactory,WorkflowClassConverter}.java
openmetadata-service/.../resources/automations/WorkflowResource.java
.github/java-tests/impact-map.json
openmetadata-ui/.../utils/{PipelineServiceUtils,ServiceIconUtils,EntityUtils.interface}.ts
openmetadata-ui/.../constants/ServiceType.constant.ts
openmetadata-ui/.../components/Settings/Services/ServiceConfig/ConnectionConfigForm.tsx
openmetadata-ui/.../locale/languages/*.json
docs/index.md
```

## 17. Implementation notes (2026-12-17)

Where the build differs from the plan above, the code wins:

| Plan | As built | Why |
|---|---|---|
| Port `emit.py` once into `liga_common/om_mapper.py` | `emit.py` is copied verbatim into each engine; `om_mapper.py` ports `omclient.py`'s request bodies (identical in both POCs) and consumes `emit.to_openmetadata`'s payload | `emit.py` differs between DI and BSL (composite keys, `dataFolders`, column lineage on container edges); copying keeps every POC logic file byte-identical |
| `make py_liga_antlr` target | `scripts/generate_ingestion_models.py` (`make generate`) also compiles `com/ligadata/{didsl,bsl}/DIDSL.g4` into `metadata/generated/antlr/liga/{didsl,bsl}` | `make generate` is the one generation entry point |
| Golden parity against the POC's `out/**/requests.json` | `scripts/liga/sync_from_poc.py` runs the POC itself (`build_plan`) and writes `ingestion/tests/unit/resources/liga/golden/*.plan.json` | the committed `out/` files predate later POC changes |
| Per-pipeline lineage override | the ingestion agent's own `overrideLineage` flag (standard `yield_pipeline_lineage`) | stays user-controllable like every pipeline connector |
| Separate class converters per Liga type | `NestedConfigClassConverter` entries for `dslSource`, plus `LigaSourceBrowseRequestClassConverter` | the registry already types `oneOf` properties |
| Three RJSF widgets | one RJSF *field* `LigaSourcePicker` (`ui:field`, action in `ui:options`) that keeps the default input / chips and adds Browse | string arrays render through `CoreArrayField`, which ignores `ui:widget` |
| Browse lifecycle in a hook | `rest/ligaSourceAPI.ts` (`browseLigaSource`): create → trigger → poll → always delete | layer rules: `*.utils.ts` stays pure, `utils/` may not import `components/` |
| D13: env-var values from `getMasterEnv` | values from the portal environment's `parameters` (`/environments/getEnvironment/{id}`); masterEnv supplies the names, and its values win where present | this Flare build's `getMasterEnv` returns `envVariables` as bare names with no values (PR #3) |
| D5: BSL online API reserved (`BslApiFetcher` stub) | **BSL Designer** source: `liga/bslApiSource.json` (URL, username, password, `bsls`, SSL); `bsl_client.py` reads `GET /api/bsl/all/latest` and `GET /api/bsl/{id}/{version}/dsl`; one module unit / pipeline per top-level BSL with its sub-BSLs, latest version, stored by name; browse `LIST_BSLS`, preview by name | the BSL Designer API exists (OpenAPI at `/api/v3/api-docs`); its DSL tree maps onto the volume's module folders |

Behaviour worth knowing:

- Tables, databases and schemas go through the sink's bulk buffer; the source yields a `Barrier` after the schemas and after the assets, so lineage never resolves an id before its entity is written.
- After a create, a follow-up `PatchRequest` restores `extension` / description only if the server dropped them (the POC's 2.0.1 finding); it is empty otherwise.
- Browse requests from the form of an existing service reuse its stored secrets (same unmask path and "re-enter secrets on retarget" guard as test connection).
- Flare env-var values are used for substitution only; never logged, stored in descriptions or returned by browse.

### Verification done

- Python: `ingestion/tests/unit/topology/pipeline/liga/` — 178 passed (golden parity for DI + BSL `vas`, reconcile under the sink's real patch rules, volume / Flare / env vars, browse + runner dispatch, end-to-end topology over BSL `OOB` with a fake OpenMetadata API, POC drift check with `LIGA_POC_ROOT`); 111 skips are the copied POC suites' own (Compiler checkout / slow corpus). ruff clean.
- Java: `openmetadata-service` compiles; `LigaSourceBrowseRequestClassConverterTest`, `WorkflowClassConverterTest`, `ClassConverterFactoryTest`, `NestedSecretConverterCoverageTest` — 41 passed; spotless clean; impact map complete.
- UI: picker + browse API tests 9 passed; related service-config / pipeline / icon tests 149 passed; ESLint 0 errors (2 intended sequential-call warnings), Prettier clean; `tsc` reports only the 38 errors already present on the base branch.

### Not done yet

- A live run: build the server and ingestion image with these changes, create both services from the UI, Test Connection, Browse, run the agents (twice — the second run must create no new versions) against the dev Docker stack and a Flare stage environment. R3 (Flare `envVariables` field names) and R6 (bot permission to create services / custom properties) are confirmed there.
- Java IT for `LIGA_SOURCE_BROWSE` authorization and Liga service CRUD (`openmetadata-integration-tests`), and a Playwright spec for the service form.
- `make generate-reference-docs` is already stale on the base branch, independent of this change.
