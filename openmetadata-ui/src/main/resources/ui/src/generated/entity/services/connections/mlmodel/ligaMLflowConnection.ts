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
 * Liga-MLflow: ML models, experiments and runs of an MLflow 2.x or 3.x server, read over
 * its REST API.
 */
export interface LigaMLflowConnection {
    /**
     * MLflow server base, e.g. http://mlflowapi:8686. /api/2.0/mlflow is appended; a base under
     * --static-prefix falls back to ajax-api/2.0.
     */
    apiUrl: string;
    /**
     * Liga-JupyterHub service whose environments the runs' notebook images are matched to
     * (environment to experiment lineage). Empty: no environment lineage.
     */
    environmentServiceName?: string;
    /**
     * Regex to only fetch experiments with names matching the pattern.
     */
    experimentFilterPattern?: FilterPattern;
    /**
     * Pipeline service the experiments are published into; created as CustomPipeline (no
     * connection, no agent) when missing. Empty: <this service name>_experiments.
     */
    experimentPipelineServiceName?: string;
    /**
     * Publish experiments as pipelines with their recent runs, and the lineage between them and
     * the models.
     */
    includeExperiments?: boolean;
    /**
     * Most recent runs of each experiment recorded as pipeline runs.
     */
    maxRunsPerExperiment?: number;
    /**
     * Regex to only fetch ML models with names matching the pattern.
     */
    mlModelFilterPattern?: FilterPattern;
    /**
     * MLflow password (basic auth).
     */
    password?:                   string;
    sslConfig?:                  Config;
    supportsMetadataExtraction?: boolean;
    /**
     * HTTP timeout in seconds.
     */
    timeout?: number;
    /**
     * Bearer token, instead of username and password.
     */
    token?: string;
    /**
     * Service Type
     */
    type: LigaMLflowType;
    /**
     * MLflow UI base for links to models, experiments and runs, e.g. http://mlflow:8686/mlflow.
     * Defaults to the API URL.
     */
    uiUrl?: string;
    /**
     * MLflow user (basic auth).
     */
    username?:  string;
    verifySSL?: VerifySSL;
}

/**
 * Regex to only fetch experiments with names matching the pattern.
 *
 * Regex to only fetch entities that matches the pattern.
 *
 * Regex to only fetch ML models with names matching the pattern.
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
 * Service Type
 *
 * Service type.
 */
export enum LigaMLflowType {
    LigaMLflow = "LigaMLflow",
}

/**
 * Client SSL verification. Make sure to configure the SSLConfig if enabled.
 */
export enum VerifySSL {
    Ignore = "ignore",
    NoSSL = "no-ssl",
    Validate = "validate",
}
