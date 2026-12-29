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
 * Liga-Ranger: Apache Ranger policies of an Ambari-managed Hadoop cluster (LDP / ODP),
 * read-only, attached to the Hive tables, HDFS containers and HBase tables they cover, with
 * governance findings.
 */
export interface LigaRangerConnection {
    ambari?: Ambari;
    /**
     * Report sensitive columns (PII tags) without a masking policy, and entities with no policy
     * at all.
     */
    governanceChecks?: boolean;
    /**
     * OpenMetadata Liga-HBase database services whose tables Ranger `hbase` policies are
     * matched to.
     */
    hbaseServiceNames?: string[];
    /**
     * OpenMetadata Liga-HDFS storage services whose containers Ranger `hdfs` path policies are
     * matched to.
     */
    hdfsServiceNames?: string[];
    /**
     * OpenMetadata database services holding the Hive tables Ranger `hive` policies are matched
     * to.
     */
    hiveServiceNames?: string[];
    /**
     * Ranger Admin, e.g. http://ranger-host:6080 (Ambari: admin-properties
     * policymgr_external_url).
     */
    hostPort: string;
    kerberos: Kerberos;
    /**
     * Password of the Ranger user.
     */
    password?: string;
    /**
     * Regex to include or exclude Ranger services (repositories) by name.
     */
    rangerServiceFilterPattern?: FilterPattern;
    sslConfig?:                  Config;
    supportsMetadataExtraction?: boolean;
    /**
     * HTTP timeout in seconds.
     */
    timeout?: number;
    /**
     * Service Type
     */
    type: LigaRangerType;
    /**
     * Ranger user with the Auditor role, for a Ranger Admin without Kerberos (SPNEGO) login.
     * Empty: log in with the Kerberos ticket.
     */
    username?:  string;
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
 * Regex to include or exclude Ranger services (repositories) by name.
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
export enum LigaRangerType {
    LigaRanger = "LigaRanger",
}

/**
 * Client SSL verification. Make sure to configure the SSLConfig if enabled.
 */
export enum VerifySSL {
    Ignore = "ignore",
    NoSSL = "no-ssl",
    Validate = "validate",
}
