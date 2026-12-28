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
 * Read BSLs from the BSL Designer online. Each selected top-level BSL, with its sub-BSLs,
 * is one module; its latest version is read on every run.
 */
export interface BslAPISource {
    /**
     * Names of the top-level BSLs to ingest, as picked from the list. Empty ingests every
     * top-level BSL.
     */
    bsls?: string[];
    /**
     * Base URL of the BSL Designer, e.g. https://host:3955. Its API is served under /api.
     */
    hostPort: string;
    /**
     * BSL Designer password.
     */
    password:   string;
    sourceType: BslAPISourceType;
    sslConfig?: Config;
    /**
     * HTTP timeout in seconds.
     */
    timeout?: number;
    /**
     * BSL Designer user (email).
     */
    username:   string;
    verifySSL?: VerifySSL;
}

/**
 * BSL Designer source type.
 */
export enum BslAPISourceType {
    BslAPI = "BslApi",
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
