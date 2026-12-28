# Liga-DI / Liga-BSL — pipeline plugin changes (Python ingestion)

| | |
|---|---|
| Base | OpenMetadata `2.1.2-release` (`6818e729e4f`) |
| Branch | `feature/liga-di-bsl-pipelines` |
| Commits | `ab0123c7c2a` (ingestion part), `e4c3971efe9` |
| Companion | [Server-side changes](2026-12-17-liga-server-side.md) |
| Design | [`docs/plans/2026-12-17-liga-di-bsl-pipeline-connectors-design.md`](../plans/2026-12-17-liga-di-bsl-pipeline-connectors-design.md) |
| Source POCs | `ligameta-poc/dsllineage`, `ligameta-poc/bsllineage` @ `4b9db3b` (copied, never modified) |

## Summary

These commits add two ingestion connectors, `metadata.ingestion.source.pipeline.ligadi` and
`...ligabsl`, plus the shared package `liga_common`. Each one runs as a standard Metadata agent.
A run fetches the DSL (Flare 4 API or mounted volume) and resolves `${VAR}`s. It then parses the DSL
with the POC engine, maps the result into OpenMetadata entities and creates or patches them. Finally
it publishes table and column lineage through the standard `metadata-rest` sink. The runner also
answers the server's `LIGA_SOURCE_BROWSE` requests.

## `ab0123c7c2a` — feat(pipeline): Liga-DI and Liga-BSL pipeline services

### 1. Shared package `ingestion/src/metadata/ingestion/source/pipeline/liga_common/`

| File | Role |
|---|---|
| `base_source.py` | `LigaSourceBase(PipelineServiceSource)` and `LigaPipelineTopology`. The topology inserts a `liga_asset` node before `pipeline`, which yields target services, databases, schemas, tables and containers. A `Barrier` follows the schemas and another follows the assets, so lineage never resolves an id before its entity is written. It yields pipelines and their `ligaVersion` extension, then lineage. Run status is not ingested |
| `fetchers.py` | `DslFile`, `DslUnit`, `PipelineFacts`, the `DslFetcher` ABC, `FlareDIFetcher`, `VolumeFetcher`, `BslApiFetcher` (raises "BSL API not available yet") and `build_fetcher` |
| `flare_client.py` | Port of `ligameta/meta/flare.py`, configured from the connection rather than `.env`: login (base64 body), re-login on 401, environments, deployed pipelines (latest version, `-1` skipped), `getDeployedDSL`, and `env_variables(env)` with **values** from `getMasterEnv` |
| `volume.py` | Volume walking and `selections`/`filePattern`. Confined to `realpath(rootPath)`, so neither `..` nor symlinks can escape it |
| `engine.py` | `LigaEngine` adapter over the per-type copied engines |
| `om_mapper.py` | Ports `omclient.py`'s request bodies (identical in both POCs) and consumes `emit.to_openmetadata`'s payload to build the Liga model: assets, pipelines, lineage specs |
| `reconcile.py` | Create-or-patch rules (below) and `follow_up_patch`. After a create, the follow-up patch restores `extension`/description only if the server dropped them (the POC's 2.0.1 finding) |
| `custom_properties.py` | `ensure_liga_properties`: registers `locationId` (integer; table, container), `ligaSource` (string; table, container, pipeline) and `ligaVersion` (string; pipeline). It is idempotent, and a permission failure is logged once without stopping the run |
| `connection.py` | Shared `test_connection` steps: `CheckAccess`, `GetPipelines`/`GetModules`, `ParseDsl`, `CheckTargetServices`, `CheckCustomProperties` |
| `browse.py` | Shared listing for `LIST_ENVIRONMENTS` / `LIST_PIPELINES` / `LIST_FOLDER`. Folders return directories and `*.dsl` files only, with `dslFileCount`. Listings are capped at 1000 entries (`truncated`). Errors go into the response, and secrets never do |
| `PROVENANCE.md` | POC path, commit and sha256 of every copied file, plus the copy rules |

**Reconcile rules** (on a lookup of the existing entity by FQN):

| State | Record |
|---|---|
| Missing | `Create*Request` with columns, description facts and `extension = {locationId, ligaSource}` |
| Exists and Liga-managed (`extension.ligaSource` set) | `PatchRequest` covering columns, displayName, description and extension |
| Exists and owned by another connector (e.g. Hive) | `PatchRequest` limited to `locationId` and its description line. Columns change only when `updateExistingColumns` is on |
| `locationId` differs | The existing value is kept unless `locationIdOverwrite` is on. Both values are logged |
| Target database/storage service missing | Created as `CustomDatabase` / `CustomStorage`. An existing service is never modified |

Unchanged re-runs produce empty patches, so entity versions do not change.

### 2. Per-type packages

| Path | Contents |
|---|---|
| `ligadi/engine/` | Verbatim copy of `dsllineage/dsllineage/`: `parse`, `definitions`, `lineage`, `entities`, `exprs`, `model`, `build`, `emit`, `envvars`, `location_identity`. The only edits are import paths and the license header |
| `ligabsl/engine/` | Verbatim copy of `bsllineage/bsllineage/` (the BSL grammar fork and its lineage) |
| `ligadi/`, `ligabsl/`: `connection.py`, `metadata.py`, `service_spec.py` | `LigaDISource` / `LigaBSLSource` (subclasses of `LigaSourceBase`), test-connection binding, service spec |

`emit.py` is copied into each engine instead of being merged into one shared module, because the DI
and BSL versions differ (composite keys, `dataFolders`, column lineage on container edges). Copying
it keeps every POC logic file byte-identical to its source.

Pipelines per type:
- **Liga-DI**: one `Pipeline` per DSL `pipeline` block; tasks are its stages. Flare id, version,
  status and creator go into the description, and the version also goes into `ligaVersion`.
- **Liga-BSL**: one `Pipeline` per module (BSL has no `pipeline` blocks); tasks are the module files,
  so every BSL edge is attributed to a pipeline.

### 3. Automation runner

| File | Change |
|---|---|
| `ingestion/src/metadata/automations/liga_browse.py` (new) | Registers `LigaSourceBrowseRequest` on the `run_workflow` singledispatch. It patches the workflow response with status `Successful` or, when the response carries an error, `Failed` |
| `ingestion/src/metadata/automations/execute_runner.py` | Imports `liga_browse` at startup so the registration takes effect |

### 4. Code generation and tooling

| File | Change |
|---|---|
| `scripts/generate_ingestion_models.py` | `make generate` compiles `com/ligadata/{didsl,bsl}/DIDSL.g4` into `metadata/generated/antlr/liga/{didsl,bsl}` with ANTLR 4.9.2. Each grammar gets its own package because both are named `DIDSL` |
| `scripts/liga/sync_from_poc.py` (new) | `--check` compares the copies with the POC tree (ignoring header and import edits) and fails on drift. It also runs the POC's `build_plan` to regenerate the golden files |
| `ingestion/pyproject.toml`, `.pre-commit-config.yaml` | Exclude the verbatim engine copies and their ported tests from ruff/pyright, so re-syncs produce clean diffs |

### 5. Examples and tests

- `ingestion/src/metadata/examples/workflows/ligadi.yaml`, `ligabsl.yaml`: runnable workflow configs.
- `ingestion/tests/unit/topology/pipeline/liga/`:
  - Ported POC suites under `ligadi/` and `ligabsl/`: parse, definitions, lineage, envvars, emit,
    corpus, plus `bsl` and `bsl_project` for BSL.
  - `test_liga_golden_parity.py`: sink records match the POC plan for DI and for BSL `vas`.
  - `test_liga_reconcile.py`: create, managed patch and foreign patch, run under the sink's real patch rules.
  - `test_liga_sources.py`: volume, Flare (HTTP mocked at the `requests` boundary only) and env-var precedence.
  - `test_liga_browse.py`: path confinement, the 1000-entry cap and runner dispatch.
  - `test_liga_source.py`: end-to-end topology over BSL `OOB` against a fake OpenMetadata API.
  - `test_liga_poc_sync.py`: the drift check, which runs when `LIGA_POC_ROOT` is set.
- `ingestion/tests/unit/resources/liga/`: the DSL/BSL corpora, `envVars.json` and the golden
  `ligadi.plan.json` / `ligabsl_vas.plan.json`.

### Licensing

Every new or copied Python file under `ingestion/` carries the Collate Community License 1.0 header.
Generated ANTLR parsers keep the generator's header.

## `e4c3971efe9` — build(ingestion): compile Liga grammars in Dockerfile.ci; add deployment guide

| File | Change |
|---|---|
| `ingestion/Dockerfile.ci` | After the core ANTLR step, loops over `didsl` and `bsl` to compile `DIDSL.g4` into `generated/antlr/liga/<grammar>` and add `__init__.py`. Without this step the ingestion image has no Liga parsers and every Liga run fails on import |
| `docs/liga-pipelines-deployment.md` (new), `docs/index.md` | Build the server and ingestion images and roll them onto the `ometadata` Helm releases: pull secret, DSL volume on the Airflow api-server and workers, verification, rollback |

## Deployment requirements

- Mount the DSL/BSL volume **read-only at the same path on every runner**: the Airflow workers and the
  K8s ingestion job pod template. Mounting it only on the scheduler is not enough. Suggested paths are
  `/opt/liga/dsl` and `/opt/liga/bsl`.
- Runners must be able to reach the Flare portal and each environment's DIEnvService (`diUrlMap`
  overrides the per-environment URLs).
- The ingestion bot needs permission to create database/storage services and custom properties. If it
  lacks them, an admin can create these once.

## Verification

- `ingestion/tests/unit/topology/pipeline/liga/`: 178 passed. The 111 skips belong to the copied POC
  suites themselves (they need a Compiler checkout or are slow corpus runs). Ruff is clean.

## Not done yet

- Live run against the dev Docker stack and a Flare stage environment. Each agent must run twice, and
  the second run must create no new versions. The live run also confirms the `getMasterEnv` field
  names (R3) and the bot's permissions (R6).
- Python integration test against `docker/development`.
