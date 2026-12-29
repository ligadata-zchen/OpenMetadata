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
 * Liga-HBase: namespaces and tables of HBase on an Ambari-managed Hadoop cluster (LDP /
 * ODP), read from the HBase layout on HDFS with WebHDFS and a Kerberos login (no HBase REST
 * or Thrift server needed).
 */
export interface LigaHBaseConnection {
    ambari?: Ambari;
    /**
     * Name of the database HBase namespaces are cataloged under.
     */
    databaseName?: string;
    /**
     * hbase.rootdir, e.g. /apps/hbase/data. Empty: discovered from Ambari (hbase-site).
     */
    hbaseRootDir?: string;
    /**
     * Also catalog the `hbase` system namespace (meta, namespace tables).
     */
    includeSystemNamespace?: boolean;
    kerberos:                Kerberos;
    /**
     * WebHDFS endpoints, e.g. http://nn1:50070. Empty: discovered from Ambari.
     */
    namenodeUrls?: string[];
    /**
     * Regex to include or exclude namespaces.
     */
    schemaFilterPattern?:        FilterPattern;
    sslConfig?:                  Config;
    supportsMetadataExtraction?: boolean;
    /**
     * Regex to include or exclude tables.
     */
    tableFilterPattern?: FilterPattern;
    /**
     * HTTP timeout in seconds.
     */
    timeout?: number;
    /**
     * Service Type
     */
    type:       LigaHBaseType;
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
 * Regex to include or exclude namespaces.
 *
 * Regex to only fetch entities that matches the pattern.
 *
 * Regex to include or exclude tables.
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
export enum LigaHBaseType {
    LigaHBase = "LigaHBase",
}

/**
 * Client SSL verification. Make sure to configure the SSLConfig if enabled.
 */
export enum VerifySSL {
    Ignore = "ignore",
    NoSSL = "no-ssl",
    Validate = "validate",
}
