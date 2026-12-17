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
