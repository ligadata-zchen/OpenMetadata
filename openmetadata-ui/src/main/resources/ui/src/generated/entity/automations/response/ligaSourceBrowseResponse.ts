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
 * Items a Liga source offers, or the text of one DSL. Never carries secrets or environment
 * variable values.
 */
export interface LigaSourceBrowseResponse {
    /**
     * PREVIEW: the DSL text as stored (${VAR} placeholders unresolved), or an HDFS dataset's
     * schema and first rows.
     */
    content?: string;
    /**
     * DISCOVER: the cluster settings.
     */
    discovery?: AmbariDiscovery;
    /**
     * Why the listing failed, when it did.
     */
    error?: string;
    /**
     * Listed items.
     */
    items?: BrowseItem[];
    /**
     * The listing was cut at the item limit, or the PREVIEW content at the size limit.
     */
    truncated?: boolean;
}

/**
 * DISCOVER: the cluster settings.
 *
 * Cluster settings read from Ambari (DISCOVER).
 */
export interface AmbariDiscovery {
    /**
     * Ambari cluster name.
     */
    cluster?: string;
    /**
     * hbase.rootdir.
     */
    hbaseRootDir?: string;
    /**
     * WebHDFS endpoints, started NameNodes first.
     */
    namenodeUrls?: string[];
    /**
     * HDFS nameservice (HA).
     */
    nameservice?: string;
    /**
     * Cluster settings that need attention.
     */
    problems?: string[];
    /**
     * Ranger Admin URL (policymgr_external_url).
     */
    rangerUrl?: string;
    /**
     * Kerberos realm.
     */
    realm?: string;
    /**
     * Stack and version, e.g. LDP-4.1.4.
     */
    stack?: string;
    /**
     * NameNode HTTP authentication: kerberos or simple.
     */
    webhdfsAuthentication?: string;
}

/**
 * One environment, pipeline, folder, file or BSL.
 */
export interface BrowseItem {
    /**
     * Description reported by the source.
     */
    description?: string;
    /**
     * Folder: number of DSL files directly inside it. A BSL module is a folder with at least
     * one.
     */
    dslFileCount?: number;
    /**
     * HDFS dataset: file format detected from the data (parquet, orc, text, ...).
     */
    format?: string;
    /**
     * Identifier of the item: environment id, pipeline name, relative path or BSL id.
     */
    id: string;
    /**
     * Item kind.
     */
    kind: Kind;
    /**
     * Display name.
     */
    name: string;
    /**
     * HDFS dataset: partition keys (key=value folders).
     */
    partitionKeys?: string[];
    /**
     * Path relative to the volume root path.
     */
    path?: string;
    /**
     * Environment or pipeline status reported by Flare.
     */
    status?: string;
    /**
     * Deployed pipeline version, or latest BSL version.
     */
    version?: string;
}

/**
 * Item kind.
 */
export enum Kind {
    Bsl = "bsl",
    Dataset = "dataset",
    Environment = "environment",
    File = "file",
    Folder = "folder",
    Pipeline = "pipeline",
}
