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
 * Read the deployed DI DSL pipelines of one Flare 4 environment through the Flare portal
 * and DIEnvService APIs.
 */
export interface FlareSource {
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
    environment: string;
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
    portalUrl:  string;
    sourceType: FlareSourceType;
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
}

/**
 * Flare 4 API source type.
 */
export enum FlareSourceType {
    Flare = "Flare",
}
