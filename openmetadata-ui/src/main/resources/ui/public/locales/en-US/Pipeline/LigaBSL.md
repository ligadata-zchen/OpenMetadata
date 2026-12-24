# Liga-BSL
In this section, we provide guides and references to use the Liga-BSL connector.

Liga-BSL reads BSL modules - a subfolder holding several DSL files, or a top-level BSL of the BSL Designer with its sub-BSLs - and publishes one pipeline per module, the landing zones and tables it reads and writes, and the table and column lineage between them. Each table and container also gets a `locationId` custom property: a stable id of its physical location that joins lineage across pipelines and services, including with Liga-DI.

## Requirements

- **Mounted Volume**: the deployment team mounts the BSL volume read-only **at the same path on every ingestion runner** (Airflow workers, and the ingestion job pods when the Kubernetes runner is used).
- **BSL Designer**: the ingestion runner can reach the BSL Designer URL, and the user can read BSLs. Nothing is written to the BSL Designer.
- The target database and storage services are created as Custom Database / Custom Storage services when they do not exist. Tables and containers that already exist are updated, never duplicated; one owned by another connector only gets its `locationId` and lineage.

## Connection Details

$$section
### BSL Source $(id="dslSource")
Where the BSL is read from: a **Mounted Volume** on the ingestion runner (default), or the **BSL Designer** online.
$$

$$section
### Root Path $(id="rootPath")
Directory of the mounted BSL volume on the ingestion runner. Browsing and reading never leave it.
$$

$$section
### Selected Files / Folders $(id="selections")
BSL module folders under the Root Path. Click **Browse**, open folders, and **Select** the modules: a folder shows how many DSL files it holds directly. Leave empty to read every module.
$$

$$section
### File Pattern $(id="filePattern")
Glob of the DSL files to read. Defaults to `*.dsl`.
$$

$$section
### Env Vars File $(id="envVarsFile")
`envVars.json` (with an `EnvKV` object) holding the values of the `${VAR}` placeholders, relative to the Root Path. A folder merges every JSON file in it.
$$

$$section
### BSL Designer URL $(id="hostPort")
Base URL of the BSL Designer, e.g. `https://host:3955`. Its API is served under `/api`; a URL ending in `/api` is used as is.
$$

$$section
### Username $(id="username")
BSL Designer user (email).
$$

$$section
### Password $(id="password")
BSL Designer password. Stored encrypted.
$$

$$section
### BSLs $(id="bsls")
Top-level BSLs to ingest. Click **Browse** to list them, **Preview** to see a BSL's DSL files, and **Select** the BSLs. A BSL is stored by name, and every run reads its latest version together with its sub-BSLs. Leave empty to read every top-level BSL.
$$

$$section
### Timeout $(id="timeout")
HTTP timeout in seconds.
$$

$$section
### Verify SSL $(id="verifySSL")
`validate` checks the certificate against the CA certificate below, `ignore` skips the check (for a self-signed certificate), `no-ssl` uses the default certificate store.
$$

$$section
### SSL Config $(id="sslConfig")
CA certificate used when Verify SSL is `validate`.
$$

$$section
### Module Mode $(id="moduleMode")
`perModule` analyses every folder that holds DSL files on its own and publishes it as one pipeline; `singleUnit` analyses all selected files together.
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
`${VAR}` values that take precedence over Flare and the env vars file. For a BSL Designer source they are the only values.
$$

$$section
### Include DSL Objects $(id="includeDslObjects")
Publish BSL schemas, caches, entities and segments as tables. On by default: BSL modules carry their lineage through these objects.
$$

$$section
### Default Pipeline Filter Pattern $(id="pipelineFilterPattern")
Regex to only include or exclude modules by name.
$$
