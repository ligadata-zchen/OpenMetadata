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
 * Liga-HDFS: datasets in HDFS folders of an Ambari-managed Hadoop cluster (LDP / ODP), read
 * with WebHDFS and a Kerberos login.
 */
export interface LigaHDFSConnection {
    ambari?: Ambari;
    /**
     * Regex to include or exclude datasets by HDFS path.
     */
    containerFilterPattern?: FilterPattern;
    /**
     * Folders to catalog. Use Browse to pick them; datasets are looked for under each one.
     */
    hdfsRoots?: string[];
    kerberos:   Kerberos;
    /**
     * How many folder levels under each HDFS folder are searched for datasets.
     */
    maxDepth?: number;
    /**
     * WebHDFS endpoints, e.g. http://nn1:50070 or a Knox / HttpFS URL ending in /webhdfs/v1.
     * Empty: discovered from Ambari.
     */
    namenodeUrls?: string[];
    /**
     * Read the columns of Parquet / ORC datasets from one file's footer.
     */
    readSchema?:                 boolean;
    sslConfig?:                  Config;
    supportsMetadataExtraction?: boolean;
    /**
     * HTTP timeout in seconds.
     */
    timeout?: number;
    /**
     * Service Type
     */
    type:       LigaHDFSType;
    verifySSL?: VerifySSL;
}

/**
 * Ambari of the Hadoop cluster, read-only: the source of NameNode, HBase, Ranger and
 * Kerberos settings.
 */
export interface Ambari {
    /**
     * Ambari server, e.g. https://ambari-host:8443.
     */
    ambariUrl: string;
    /**
     * Ambari cluster name. Empty: the only cluster Ambari manages.
     */
    clusterName?: string;
    /**
     * Password of the Ambari user.
     */
    password?: string;
    /**
     * Ambari user with read access (Cluster User role). Empty: log in with the Kerberos ticket
     * (Ambari SPNEGO).
     */
    username?: string;
}

/**
 * Regex to include or exclude datasets by HDFS path.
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
 * Kerberos login of the Liga Hadoop connectors (always on). The keytab is a file mounted on
 * the ingestion runner from a secret; it is never stored in OpenMetadata.
 */
export interface Kerberos {
    /**
     * Path of the principal's keytab on the ingestion runner (a mounted secret). Empty: use the
     * runner's ticket cache, kept fresh by the Kerberos renewer sidecar.
     */
    keytabPath?: string;
    /**
     * Path of krb5.conf on the ingestion runner.
     */
    krb5ConfPath?: string;
    /**
     * Kerberos principal of the ingestion account, e.g. om_ingest@LDP.REALM or
     * om_ingest/host@LDP.REALM.
     */
    principal: string;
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
export enum LigaHDFSType {
    LigaHDFS = "LigaHDFS",
}

/**
 * Client SSL verification. Make sure to configure the SSLConfig if enabled.
 */
export enum VerifySSL {
    Ignore = "ignore",
    NoSSL = "no-ssl",
    Validate = "validate",
}
