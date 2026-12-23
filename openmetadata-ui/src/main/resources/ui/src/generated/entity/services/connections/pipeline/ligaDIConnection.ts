/*
 *  Copyright 2026 Collate.
 *  Licensed under the Apache License, Version 2.0 (the "License");
 *  you may not use this file except in compliance with the License.
 *  You may obtain a copy of the License at
 *  http://www.apache.org/licenses/LICENSE-2.0
 *  Unless required by applicable law or agreed to in writing, software
 *  distributed under the License is distributed on an "AS IS" BASIS,
 *  WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 *  See the License for the specific language governing permissions and
 *  limitations under the License.
 */
/**
 * Liga-DI connection: DI DSL pipelines deployed on Flare 4.
 */
export interface LigaDIConnection {
    /**
     * Where the DI DSL is read from: the Flare 4 API (default) or a mounted volume.
     */
    dslSource: DSLSource;
    /**
     * Publish DSL schemas, caches, entities and segments as tables as well.
     */
    includeDslObjects?: boolean;
    /**
     * Regex to only include/exclude pipelines that matches the pattern.
     */
    pipelineFilterPattern?:      FilterPattern;
    publish:                     PublishOptions;
    supportsMetadataExtraction?: boolean;
    /**
     * Service Type
     */
    type: LigaDIType;
}

/**
 * Where the DI DSL is read from: the Flare 4 API (default) or a mounted volume.
 *
 * Read the deployed DI DSL pipelines of one Flare 4 environment through the Flare portal
 * and DIEnvService APIs.
 *
 * Read DSL files from a volume mounted at the same path on every ingestion runner.
 */
export interface DSLSource {
    /**
     * Authorization header for DIEnvService, e.g. 'Basic ...'. Empty reuses the portal bearer
     * token.
     */
    diAuthHeader?: string;
    /**
     * DIEnvService base URL. The service of an environment is <DI Base
     * URL>/env-<x>/DIEnvService for namespace flare4-<x>.
     */
    diBaseUrl?: string;
    /**
     * DIEnvService URL per environment name or id, used before the derived URL.
     */
    diUrlMap?: { [key: string]: string };
    /**
     * Name of the Flare environment (stage, prod, ...) to ingest, as picked from the list; an
     * environment id also works.
     */
    environment?: string;
    /**
     * Name of the selected Flare environment.
     */
    environmentName?: string;
    /**
     * Flare portal password.
     */
    password?: string;
    /**
     * Deployed pipeline names to ingest. Empty ingests every deployed pipeline of the
     * environment.
     */
    pipelines?: string[];
    /**
     * Flare UI portal base URL used for login, environments and getDeployedDSL, e.g.
     * http://host:8686/dataflare.
     */
    portalUrl?: string;
    sourceType: ESourceType;
    /**
     * HTTP timeout in seconds.
     */
    timeout?: number;
    /**
     * Flare portal token used instead of logging in. When username and password are also set, a
     * rejected token triggers a login.
     */
    token?: string;
    /**
     * Flare portal user.
     */
    username?: string;
    /**
     * Verify the TLS certificates of the Flare endpoints.
     */
    verifySSL?: boolean;
    /**
     * envVars.json (EnvKV) with the ${VAR} values, relative to Root Path or absolute. A
     * directory merges every JSON file in it.
     */
    envVarsFile?: string;
    /**
     * Glob of the DSL files to read.
     */
    filePattern?: string;
    /**
     * Directory of the mounted volume on the ingestion runner. Browsing and reading never leave
     * it.
     */
    rootPath?: string;
    /**
     * Paths relative to Root Path. Liga-DI: DSL files or folders; Liga-BSL: module subfolders.
     * Empty selects everything under Root Path.
     */
    selections?: string[];
}

/**
 * Flare 4 API source type.
 *
 * Mounted volume source type.
 */
export enum ESourceType {
    Flare = "Flare",
    Volume = "Volume",
}

/**
 * Regex to only include/exclude pipelines that matches the pattern.
 *
 * Regex to only fetch entities that matches the pattern.
 */
export interface FilterPattern {
    /**
     * List of strings/regex patterns to match and exclude only database entities that match.
     */
    excludes?: string[];
    /**
     * List of strings/regex patterns to match and include only database entities that match.
     */
    includes?: string[];
}

/**
 * Where and how the objects found in the DSL are published.
 */
export interface PublishOptions {
    /**
     * Publish column level lineage. Off publishes table level lineage only.
     */
    columnLineage?: boolean;
    /**
     * Database the DSL tables are published in.
     */
    databaseName?: string;
    /**
     * Database service for Hive destinations and jdbc / kafka origins. Created as
     * CustomDatabase when it does not exist.
     */
    databaseServiceName: string;
    /**
     * Schema used when a destination does not name a <schema>.<table>.
     */
    defaultSchemaName?: string;
    /**
     * ${VAR} values that take precedence over Flare masterEnv and the env vars file.
     */
    envVarOverrides?: { [key: string]: string };
    /**
     * Publish the per-stage tables and hops as well.
     */
    includeStages?: boolean;
    /**
     * Off: an existing, different locationId is kept and reported.
     */
    locationIdOverwrite?: boolean;
    /**
     * Storage service for landing-zone origins and file destinations. Created as CustomStorage
     * when it does not exist.
     */
    storageServiceName: string;
    /**
     * Off: tables and containers owned by another connector only get the locationId and lineage.
     */
    updateExistingColumns?: boolean;
}

/**
 * Service Type
 *
 * Service type.
 */
export enum LigaDIType {
    LigaDI = "LigaDI",
}
