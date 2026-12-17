# Liga-DI
In this section, we provide guides and references to use the Liga-DI connector.

Liga-DI reads the DI DSL of the pipelines deployed on a Flare 4 environment and publishes the pipelines, the landing zones and Hive tables they read and write, and the table and column lineage between them. Each table and container also gets a `locationId` custom property: a stable id of its physical location that joins lineage across pipelines and services.

## Requirements

- Create **one Liga-DI service per Flare environment** (stage, prod, ...): the same pipeline is deployed to several environments.
- The ingestion runner must reach the Flare portal and the environment's DIEnvService.
- With a **Mounted Volume** source, the deployment team mounts the DSL volume read-only **at the same path on every ingestion runner** (Airflow workers, and the ingestion job pods when the Kubernetes runner is used).
- The target database and storage services are created as Custom Database / Custom Storage services when they do not exist. Tables and containers that already exist are updated, never duplicated; one owned by another connector (a Hive table, say) only gets its `locationId` and lineage.

## Connection Details

$$section
### DSL Source $(id="dslSource")
Where the DSL is read from: the **Flare 4 API** (default) or a **Mounted Volume** on the ingestion runner.
$$

$$section
### Flare Portal URL $(id="portalUrl")
The Flare UI portal API, e.g. `http://flare-host:8686/dataflare`. Used to log in, list the environments and download the deployed DSL.
$$

$$section
### DI Base URL $(id="diBaseUrl")
Base of the DIEnvService URLs, e.g. `http://flare-host:8686`. The service of an environment is `<DI Base URL>/env-<x>/DIEnvService` for namespace `flare4-<x>`.
$$

$$section
### DI URL Overrides $(id="diUrlMap")
DIEnvService URL per environment name or id, for environments whose URL does not follow the pattern above.
$$

$$section
### Username $(id="username")
Flare portal user.
$$

$$section
### Password $(id="password")
Flare portal password.
$$

$$section
### Portal Token $(id="token")
A Flare portal token, used instead of logging in. When Username and Password are also set, a rejected token triggers a login.
$$

$$section
### DI Authorization Header $(id="diAuthHeader")
Authorization header for DIEnvService, e.g. `Basic ...`. Leave empty to reuse the portal token.
$$

$$section
### Environment $(id="environment")
The Flare environment to ingest. Fill in the Flare connection details above, then click **Browse** and **Select** an environment from the list.
$$

$$section
### Pipelines $(id="pipelines")
Deployed pipelines to ingest. Leave empty to ingest every deployed pipeline of the environment, or click **Browse** to pick some.
$$

$$section
### Root Path $(id="rootPath")
Directory of the mounted DSL volume on the ingestion runner. Browsing and reading never leave it.
$$

$$section
### Selected Files / Folders $(id="selections")
DSL files or folders under the Root Path. Click **Browse** to open folders and **Select** them. Leave empty to read every DSL file.
$$

$$section
### File Pattern $(id="filePattern")
Glob of the DSL files to read. Defaults to `*.dsl`.
$$

$$section
### Env Vars File $(id="envVarsFile")
`envVars.json` (with an `EnvKV` object) holding the values of the `${VAR}` placeholders, relative to the Root Path. A folder merges every JSON file in it. With the Flare API the values come from the environment's master environment instead.
$$

$$section
### Publish Options $(id="publish")
Where the tables and containers the DSL reads and writes are published.
$$

$$section
### Database Service $(id="databaseServiceName")
Database service of the Hive tables and the jdbc / kafka origins. Created as a Custom Database service when it does not exist.
$$

$$section
### Storage Service $(id="storageServiceName")
Storage service of the landing zones and file destinations. Created as a Custom Storage service when it does not exist.
$$

$$section
### Database Name $(id="databaseName")
Database the DSL tables are published in.
$$

$$section
### Default Schema Name $(id="defaultSchemaName")
Schema used when a destination does not name a `<schema>.<table>`.
$$

$$section
### Update Columns Of Entities Not Created By Liga $(id="updateExistingColumns")
Off by default: a table or container another connector owns keeps its columns and only gets its `locationId` and lineage.
$$

$$section
### Overwrite locationId $(id="locationIdOverwrite")
Off by default: an entity that already carries a different `locationId` keeps it, and the run reports the difference.
$$

$$section
### Include Stages $(id="includeStages")
Publish the per-stage tables and hops as well, instead of linking sources straight to targets.
$$

$$section
### Column Lineage $(id="columnLineage")
Publish column level lineage. Off publishes table level lineage only.
$$

$$section
### Environment Variable Overrides $(id="envVarOverrides")
`${VAR}` values that take precedence over Flare and the env vars file.
$$

$$section
### Include DSL Objects $(id="includeDslObjects")
Publish DSL schemas, caches, entities and segments as tables too.
$$

$$section
### Default Pipeline Filter Pattern $(id="pipelineFilterPattern")
Regex to only include or exclude pipelines by name.
$$
