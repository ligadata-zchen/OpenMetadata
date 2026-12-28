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
 * Liga-JupyterHub: notebook environments (spawn profiles with image and resources) and user
 * servers of a JupyterHub.
 */
export interface LigaJupyterHubConnection {
    /**
     * Hub API token (scopes read:users, read:servers) for users and servers, instead of the
     * login.
     */
    apiToken?: string;
    /**
     * Hub base, e.g. http://aifabric:8686 (the /hub prefix is added).
     */
    hubUrl: string;
    /**
     * Record user server starts as pipeline runs of their environment.
     */
    includeServers?: boolean;
    kubernetes?:     Kubernetes;
    /**
     * Password of the hub account.
     */
    password?: string;
    /**
     * Regex to only include or exclude environments by name.
     */
    pipelineFilterPattern?:      FilterPattern;
    sslConfig?:                  Config;
    supportsMetadataExtraction?: boolean;
    /**
     * HTTP timeout in seconds.
     */
    timeout?: number;
    /**
     * Service Type
     */
    type: LigaJupyterHubType;
    /**
     * Hub account used to read the spawn page; an admin also lists users and servers.
     */
    username?:  string;
    verifySSL?: VerifySSL;
}

/**
 * Optional read-only access to the hub's Kubernetes namespace, for the profile images.
 */
export interface Kubernetes {
    /**
     * Read the profile images from the image-puller DaemonSet (in-cluster service account, else
     * the runner's kubeconfig).
     */
    enabled?: boolean;
    /**
     * Name of the continuous image-puller DaemonSet.
     */
    imagePullerName?: string;
    /**
     * Namespace of the JupyterHub deployment.
     */
    namespace?: string;
}

/**
 * Regex to only include or exclude environments by name.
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
export enum LigaJupyterHubType {
    LigaJupyterHub = "LigaJupyterHub",
}

/**
 * Client SSL verification. Make sure to configure the SSLConfig if enabled.
 */
export enum VerifySSL {
    Ignore = "ignore",
    NoSSL = "no-ssl",
    Validate = "validate",
}
