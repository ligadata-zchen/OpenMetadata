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
 * Read DSL files from a volume mounted at the same path on every ingestion runner.
 */
export interface VolumeSource {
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
    rootPath: string;
    /**
     * Paths relative to Root Path. Liga-DI: DSL files or folders; Liga-BSL: module subfolders.
     * Empty selects everything under Root Path.
     */
    selections?: string[];
    sourceType:  VolumeSourceType;
}

/**
 * Mounted volume source type.
 */
export enum VolumeSourceType {
    Volume = "Volume",
}
