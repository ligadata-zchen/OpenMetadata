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
 * Liga-BSL connection: BSL modules, one subfolder of DSL files per module.
 */
export interface LigaBSLConnection {
    /**
     * Where the BSL is read from: a mounted volume (default) or the BSL API once it is
     * available.
     */
    dslSource: BSLSource;
    /**
     * Publish BSL schemas, caches, entities and segments as tables. BSL modules carry their
     * lineage through these objects.
     */
    includeDslObjects?: boolean;
    /**
     * perModule analyses every folder that holds DSL files on its own; singleUnit analyses all
     * selected files together.
     */
    moduleMode?: ModuleMode;
    /**
     * Regex to only include/exclude modules that matches the pattern.
     */
    pipelineFilterPattern?:      FilterPattern;
    publish:                     PublishOptions;
    supportsMetadataExtraction?: boolean;
    /**
     * Service Type
     */
    type: LigaBSLType;
}

/**
 * Where the BSL is read from: a mounted volume (default) or the BSL API once it is
 * available.
 *
 * Read DSL files from a volume mounted at the same path on every ingestion runner.
 *
 * Read BSLs from the BSL Designer online. Each selected top-level BSL, with its sub-BSLs,
 * is one module; its latest version is read on every run.
 */
export interface BSLSource {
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
    sourceType:  SourceType;
    /**
     * Names of the top-level BSLs to ingest, as picked from the list. Empty ingests every
     * top-level BSL.
     */
    bsls?: string[];
    /**
     * Base URL of the BSL Designer, e.g. https://host:3955. Its API is served under /api.
     */
    hostPort?: string;
    /**
     * BSL Designer password.
     */
    password?:  string;
    sslConfig?: Config;
    /**
     * HTTP timeout in seconds.
     */
    timeout?: number;
    /**
     * BSL Designer user (email).
     */
    username?:  string;
    verifySSL?: VerifySSL;
}

/**
 * Mounted volume source type.
 *
 * BSL Designer source type.
 */
export enum SourceType {
    BslAPI = "BslApi",
    Volume = "Volume",
}

/**
 * Client SSL configuration
 *
 * OpenMetadata Client configured to validate SSL certificates.
 */
export interface Config {
    /**
     * The CA certificate used for SSL validation.
     */
    caCertificate?: string;
    /**
     * The SSL certificate used for client authentication.
     */
    sslCertificate?: string;
    /**
     * The private key associated with the SSL certificate.
     */
    sslKey?: string;
}

/**
 * Client SSL verification. Make sure to configure the SSLConfig if enabled.
 */
export enum VerifySSL {
    Ignore = "ignore",
    NoSSL = "no-ssl",
    Validate = "validate",
}

/**
 * perModule analyses every folder that holds DSL files on its own; singleUnit analyses all
 * selected files together.
 *
 * How the selected BSL folders are analysed.
 */
export enum ModuleMode {
    PerModule = "perModule",
    SingleUnit = "singleUnit",
}

/**
 * Regex to only include/exclude modules that matches the pattern.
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
export enum LigaBSLType {
    LigaBSL = "LigaBSL",
}
