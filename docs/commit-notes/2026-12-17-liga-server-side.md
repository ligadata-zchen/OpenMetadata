# Liga-DI / Liga-BSL — server-side changes (spec, Java, UI)

| | |
|---|---|
| Base | OpenMetadata `2.1.2-release` (`6818e729e4f`) |
| Branch | `feature/liga-di-bsl-pipelines` |
| Commits | `ab0123c7c2a` (server-side part), `b31ee7d8679` |
| Companion | [Pipeline plugin changes](2026-12-17-liga-pipeline-plugin.md) |
| Design | [`docs/plans/2026-12-17-liga-di-bsl-pipeline-connectors-design.md`](../plans/2026-12-17-liga-di-bsl-pipeline-connectors-design.md) |

## Summary

The server learns two new pipeline service types, `LigaDI` and `LigaBSL`, and a new automation
workflow, `LIGA_SOURCE_BROWSE`. The browse workflow lets the service form list Flare environments,
deployed pipelines and mounted-volume folders. The server stores and authorizes these requests,
encrypts their secrets and hands them to the ingestion runner. It never contacts Flare or the volume
itself.

No database migration is needed: services and workflows are stored as JSON documents, and the new
types only extend existing enums.

## `ab0123c7c2a` — feat(pipeline): Liga-DI and Liga-BSL pipeline services

### 1. JSON Schemas (`openmetadata-spec`) — the source of truth

| File | Change |
|---|---|
| `entity/services/pipelineService.json` | Adds `LigaDI` and `LigaBSL` to `pipelineServiceType` (`enum` + `javaEnums`), and both connection `$ref`s to `pipelineConnection.config.oneOf` |
| `entity/services/connections/pipeline/ligaDIConnection.json` (new) | `type`, `dslSource` (oneOf Flare 4 API / mounted volume), `publish`, `includeDslObjects` (default false), `pipelineFilterPattern` |
| `entity/services/connections/pipeline/ligaBSLConnection.json` (new) | Same shape. `dslSource` is a oneOf of volume (default) and BSL API (reserved). `includeDslObjects` defaults to true. Adds `moduleMode` (`perModule` / `singleUnit`) |
| `connections/pipeline/liga/flareSource.json` (new) | Portal URL, DI base URL, `diUrlMap`, username/password/token, DI auth header (all secrets use `format: password`), environment, pipelines, timeout, SSL |
| `connections/pipeline/liga/volumeSource.json` (new) | `rootPath`, `selections`, `filePattern` (`*.dsl`), `envVarsFile` |
| `connections/pipeline/liga/bslApiSource.json` (new) | Reserved slot for a future BSL API |
| `connections/pipeline/liga/publishOptions.json` (new) | Target database/storage service names, database/schema defaults, `updateExistingColumns`, `locationIdOverwrite`, stage options, `columnLineage`, `envVarOverrides` |
| `entity/automations/workflow.json` | Adds the `LIGA_SOURCE_BROWSE` workflow type, plus the request/response refs in the `oneOf` lists |
| `entity/automations/ligaSourceBrowseRequest.json` (new) | `action` (`LIST_ENVIRONMENTS` / `LIST_PIPELINES` / `LIST_FOLDER`), `connectionType`, `connection`, `serviceName`, `path` |
| `entity/automations/response/ligaSourceBrowseResponse.json` (new) | `items[]` (id, name, kind, path, version, status, `dslFileCount`), `truncated`, `error` |
| `src/main/antlr4/com/ligadata/{didsl,bsl}/DIDSL{,Lex}.g4` (new) | Stripped POC grammars (Java actions removed). Only the Python parsers are generated from them; see `b31ee7d8679` |

Java POJOs, Pydantic models and TS types are generated from these files and were not hand-edited.

### 2. Java backend (`openmetadata-service`)

| File | Change | Why |
|---|---|---|
| `resources/automations/WorkflowResource.java` | Adds a `LIGA_SOURCE_BROWSE` case to the trigger authorization switch (`authorizeLigaSourceBrowseTrigger`). The test-connection check is extracted into a shared `authorizeConnectionUse` | A browse runs on the runner with the credentials it carries, so it needs the same `EDIT_ALL` permission on the pipeline service as a test connection |
| same | `buildFromStoredLigaConnection` | A browse sent from an existing service's form carries masked secrets. The stored connection supplies the real ones, after authorizing the caller |
| same | `requireLigaSecretsReenteredOnRetarget` | Stops a browse aimed at a different endpoint from borrowing the stored secrets (the same guard test connection uses) |
| same | `nullifyConnectionConfig` | On an authorization failure, also strips the connection from browse requests, not only from test-connection requests |
| `secrets/converter/LigaSourceBrowseRequestClassConverter.java` (new) | Types `connection.config` as `LigaDIConnection` / `LigaBSLConnection` and rejects every other connection type | The password masker and secrets manager only walk typed objects. Rejecting other types stops the browse workflow being used to run arbitrary connections on the runner |
| `secrets/converter/ClassConverterFactory.java` | Registers `NestedConfigClassConverter`s for `dslSource` (DI: Flare/Volume; BSL: Volume/BslApi) and the browse-request converter | Flare passwords and tokens inside the `oneOf` are encrypted and masked like every other connector's |
| `secrets/converter/WorkflowClassConverter.java` | Maps `LIGA_SOURCE_BROWSE` to `LigaSourceBrowseRequest` | Lets the workflow request deserialize into its typed class |
| `resources/json/data/testConnections/pipeline/ligaDI.json` (new) | Steps: `CheckAccess`, `GetPipelines`, `ParseDsl`, `CheckTargetServices` (all mandatory), `CheckCustomProperties` (optional) | Test Connection definition |
| `resources/json/data/testConnections/pipeline/ligaBSL.json` (new) | Same steps, with `GetModules` in place of `GetPipelines` | |
| `test/.../LigaSourceBrowseRequestClassConverterTest.java` (new) | Checks that the Flare and volume sources are typed, other connection types are rejected, and a workflow carries a typed browse request | |

### 3. UI (`openmetadata-ui`, shipped in the server image)

| File | Change |
|---|---|
| `components/.../ServiceConfig/LigaSourcePicker/` (new) | `LigaSourcePicker` RJSF field (`ui:field`). It keeps the default input and chips and adds **Load environments**, **Load pipelines** and **Browse** (a folder navigator under `rootPath`). A field is used rather than a widget because string arrays render through `CoreArrayField`, which ignores `ui:widget` |
| `components/.../ServiceConfig/ConnectionConfigForm.tsx` | Passes the Liga field and `formContext` (current form data and service type) to `FormBuilderV1` |
| `rest/ligaSourceAPI.ts` (new) | `browseLigaSource`: create workflow → trigger → poll → always delete it |
| `utils/PipelineServiceUtils.ts` | Loads the two connection schemas and binds the picker in a per-type `uiSchema` |
| `constants/LigaSource.constants.ts` (new), `constants/ServiceType.constant.ts` | Browse constants. Both types are added to the beta list |
| `utils/ServiceIconUtils.ts`, `assets/img/service-icon-liga-{di,bsl}.svg` | Tile logos |
| `utils/EntityUtils.interface.ts` | Display names `Liga-DI`, `Liga-BSL` |
| `public/locales/en-US/Pipeline/LigaDI.md`, `LigaBSL.md` | Form docs panels, including the volume-mount requirement |
| `src/generated/**` | Regenerated from the schemas |
| Tests | `LigaSourcePicker.test.tsx`, `ligaSourceAPI.test.ts` |

### 4. Repo plumbing

| File | Change |
|---|---|
| `docker/development/docker-compose.yml` | Commented example of the read-only DSL/BSL volume mounts on the ingestion container |
| `docs/index.md`, `docs/plans/…design.md` | Design doc and index entry |

## `b31ee7d8679` — build: keep Liga grammars out of the Java ANTLR build

`openmetadata-spec/pom.xml`: the `antlr4-maven-plugin` now has `<excludes>com/ligadata/**</excludes>`.
Both Liga grammars are named `DIDSL` and were meant only for the Python parsers. Without the
exclusion the Maven build tried to compile them into Java and failed on the duplicate grammar name.

## Verification

- `openmetadata-service` compiles. 41 converter tests pass: `LigaSourceBrowseRequestClassConverterTest`,
  `WorkflowClassConverterTest`, `ClassConverterFactoryTest` and `NestedSecretConverterCoverageTest`.
  Spotless is clean and the impact map is complete.
- UI: 9 picker/browse API tests and 149 related service-config, pipeline and icon tests pass.
  ESLint reports 0 errors and 2 intended sequential-call warnings. Prettier is clean. `tsc` reports
  only the 38 errors that already exist on the base branch.

## Not done yet

- Java IT (`openmetadata-integration-tests`) for Liga service CRUD (connection round-trip, masked
  secrets) and `LIGA_SOURCE_BROWSE` authorization.
- Playwright spec for the service form.
- A live run of the built server against the dev Docker stack.
