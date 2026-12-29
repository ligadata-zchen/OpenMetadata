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
 * List what a Liga source offers (Flare environments, deployed pipelines, folders of the
 * mounted volume, BSL Designer BSLs, HDFS folders) or preview one item, run on the
 * ingestion runner.
 */
export interface LigaSourceBrowseRequest {
    /**
     * What to list, PREVIEW to read one item, or DISCOVER to read the cluster settings from
     * Ambari.
     */
    action: BrowseAction;
    /**
     * Connection as entered in the service form.
     */
    connection: ConnectionClass;
    /**
     * Service type of the connection: LigaDI, LigaBSL (pipeline), LigaHDFS (storage), LigaHBase
     * (database) or LigaRanger (metadata).
     */
    connectionType: string;
    /**
     * Optional value of the ingestion runner name responsible for running the request
     */
    ingestionRunner?: string;
    /**
     * LIST_FOLDER: folder relative to the volume root path; empty lists the root. PREVIEW: DSL
     * file relative to the volume root path, the deployed pipeline name for a Flare source, or
     * the top-level BSL name for a BSL Designer source. HDFS: an absolute folder path
     * (LIST_FOLDER, empty lists /user/ldprod/) or dataset folder (PREVIEW).
     */
    path?: string;
    /**
     * Secrets Manager Provider to use for fetching secrets.
     */
    secretsManagerProvider?: SecretsManagerProvider;
    /**
     * Name of the existing service the form edits, to reuse its stored secrets.
     */
    serviceName?: string;
    /**
     * Service category of the connection: Pipeline, Storage, Database or Metadata.
     */
    serviceType?: ServiceType;
}

/**
 * What to list, PREVIEW to read one item, or DISCOVER to read the cluster settings from
 * Ambari.
 */
export enum BrowseAction {
    Discover = "DISCOVER",
    ListBsls = "LIST_BSLS",
    ListEnvironments = "LIST_ENVIRONMENTS",
    ListFolder = "LIST_FOLDER",
    ListPipelines = "LIST_PIPELINES",
    Preview = "PREVIEW",
}

/**
 * Connection as entered in the service form.
 *
 * Pipeline Connection.
 *
 * Storage Connection.
 *
 * Database Connection.
 *
 * Metadata Service Connection.
 */
export interface ConnectionClass {
    config?: any[] | boolean | number | null | AirflowConnectionObject | string;
}

/**
 * Airflow Metadata Database Connection Config
 *
 * Wherescape Metadata Database Connection Config
 *
 * SSIS Metadata Database Connection Config
 *
 * Glue Pipeline Connection Config
 *
 * AWS Kinesis Firehose Pipeline Connection Config
 *
 * Airbyte Metadata Database Connection Config
 *
 * Fivetran Metadata Database Connection Config
 *
 * Flink Metadata Connection Config
 *
 * Dagster Metadata Database Connection Config
 *
 * Nifi Metadata Pipeline Connection Config
 *
 * Domo Pipeline Connection Config
 *
 * Custom Pipeline Service connection to build a source that is not supported by
 * OpenMetadata yet.
 *
 * Databricks Connection Config
 *
 * Spline Metadata Database Connection Config
 *
 * Spark Metadata Pipeline Connection Config
 *
 * OpenLineage Connection Config
 *
 * KafkaConnect Connection Config
 *
 * DBTCloud Connection Config
 *
 * Matillion Connection
 *
 * Azure Data Factory Connection Config
 *
 * Stitch Connection
 *
 * Snowplow Pipeline Connection Config
 *
 * MuleSoft Anypoint Platform Connection Config
 *
 * Microsoft Fabric Data Factory Pipeline Connection Config
 *
 * Salesforce Data 360 Pipeline Connection Config
 *
 * SAP BW/4HANA Pipeline Connection Config for Process Chain extraction.
 *
 * Tableau Pipeline Connection Config
 *
 * Liga-DI connection: DI DSL pipelines deployed on Flare 4.
 *
 * Liga-BSL connection: BSL modules, one subfolder of DSL files per module.
 *
 * Liga-JupyterHub: notebook environments (spawn profiles with image and resources) and user
 * servers of a JupyterHub.
 *
 * S3 Connection.
 *
 * ADLS Connection.
 *
 * GCS Connection.
 *
 * Custom Storage Service connection to build a source that is not supported by OpenMetadata
 * yet.
 *
 * Liga-HDFS: datasets in HDFS folders of an Ambari-managed Hadoop cluster (LDP / ODP), read
 * with WebHDFS and a Kerberos login.
 *
 * Google BigQuery Connection Config
 *
 * Google BigTable Connection Config
 *
 * AWS Athena Connection Config
 *
 * Azure SQL Connection Config
 *
 * Clickhouse Connection Config
 *
 * ClickZetta Database Connection Config
 *
 * Databend Database Connection Config
 *
 * Db2 Connection Config
 *
 * Druid Connection Config
 *
 * DynamoDB Connection Config
 *
 * Glue Connection Config
 *
 * Hive SQL Connection Config
 *
 * Impala SQL Connection Config
 *
 * MariaDB Database Connection Config
 *
 * Mssql Database Connection Config
 *
 * Optional. Underlying SSISDB connection. When omitted, the connector runs in file-only
 * mode and run history is not extracted.
 *
 * Microsoft Access Database Connection Config
 *
 * Mysql Database Connection Config
 *
 * SQLite Database Connection Config
 *
 * Oracle Database Connection Config
 *
 * Postgres Database Connection Config
 *
 * TimescaleDB Database Connection Config
 *
 * Presto Database Connection Config
 *
 * Redshift  Connection Config
 *
 * Salesforce Connection Config
 *
 * SAP SuccessFactors Connection Config
 *
 * SingleStore Database Connection Config
 *
 * Snowflake Connection Config
 *
 * Trino Connection Config
 *
 * Vertica Connection Config
 *
 * PinotDB Database Connection Config
 *
 * Datalake Connection Config
 *
 * Domo Database Connection Config
 *
 * Custom Database Service connection to build a source that is not supported by
 * OpenMetadata yet.
 *
 * Sap Hana Database Connection Config
 *
 * MongoDB Connection Config
 *
 * Cassandra Connection Config
 *
 * Couchbase Connection Config
 *
 * Greenplum Database Connection Config
 *
 * Doris Database Connection Config
 *
 * StarRocks Database Connection Config
 *
 * UnityCatalog Connection Config
 *
 * SAS Connection Config
 *
 * Teradata Database Connection Config
 *
 * Sap ERP Database Connection Config
 *
 * Synapse Database Connection Config
 *
 * Exasol Database Connection Config
 *
 * Cockroach Database Connection Config
 *
 * SSAS Metadata Database Connection Config
 *
 * Epic FHIR Connection Config
 *
 * ServiceNow Connection Config
 *
 * Dremio Connection Config supporting both Dremio Cloud (SaaS) and Dremio Software
 * (self-hosted)
 *
 * Microsoft Fabric Warehouse and Lakehouse Connection Config
 *
 * BurstIQ LifeGraph Database Connection Config
 *
 * IBM Informix Database Connection Config
 *
 * IOMETE Connection Config
 *
 * QuestDB Connection Config
 *
 * Salesforce Data 360 (formerly DataCloud) Connection Config
 *
 * SAP BW/4HANA Database Connection Config
 *
 * Neo4j Connection Config
 *
 * Liga-HBase: namespaces and tables of HBase on an Ambari-managed Hadoop cluster (LDP /
 * ODP), read from the HBase layout on HDFS with WebHDFS and a Kerberos login (no HBase REST
 * or Thrift server needed).
 *
 * Amundsen Connection Config
 *
 * Metadata to ElasticSearch Connection Config
 *
 * OpenMetadata Connection Config
 *
 * Atlas Connection Config
 *
 * Alation Connection Config
 *
 * Alation Sink Connection Config
 *
 * Collibra Connection Config
 *
 * Microsoft Purview curated-metadata migration connection. Only governance objects and
 * curated fields on existing OpenMetadata assets are processed.
 *
 * Liga-Ranger: Apache Ranger policies of an Ambari-managed Hadoop cluster (LDP / ODP),
 * read-only, attached to the Hive tables, HDFS containers and HBase tables they cover, with
 * governance findings.
 */
export interface AirflowConnectionObject {
    /**
     * Choose between database connection or REST API connection to fetch metadata from
     * Airflow.
     *
     * Matillion Auth Configuration
     *
     * Choose between local file system path (object) or S3 bucket location (object) for Access
     * database files.
     *
     * Choose between Database connection or HDB User Store connection.
     *
     * Choose between mysql and postgres connection for alation database
     */
    connection?: AlationDatabaseConnection;
    /**
     * Pipeline Service Management/UI URI.
     *
     * Pipeline Service Management/UI URL.
     *
     * Host and port of the Databricks service.
     *
     * Spline REST Server Host & Port.
     *
     * Prefect API base URL. Use https://api.prefect.cloud for Prefect Cloud, or your
     * self-hosted server's URL, e.g. http://localhost:4200.
     *
     * KafkaConnect Service Management/UI URI.
     *
     * Host and port of the Stitch API host
     *
     * MuleSoft Anypoint Platform URL. Use https://anypoint.mulesoft.com for US cloud,
     * https://eu1.anypoint.mulesoft.com for EU cloud, or your on-premises URL.
     *
     * Host and port of the SAP HANA instance underlying BW/4HANA, e.g. hana-host:30015.
     *
     * Tableau Server URL.
     *
     * BigQuery APIs URL.
     *
     * Host and port of the AzureSQL service.
     *
     * Host and port of the Clickhouse service.
     *
     * Complete ClickZetta instance and service host, with an optional port.
     *
     * Host and port of the Databend HTTP query service. The default self-hosted port is 8000.
     *
     * Host and port of the DB2 service.
     *
     * Host and port of the Druid service.
     *
     * Host and port of the Hive service.
     *
     * Host and port of the Impala service.
     *
     * Host and port of the MariaDB service.
     *
     * Host and port of the MSSQL service.
     *
     * Host and port of the MySQL service. For GCP CloudSQL, use the instance connection name in
     * the format 'project_id:region:instance_name'.
     *
     * Host and port of the SQLite service. Blank for in-memory database.
     *
     * Host and port of the Oracle service.
     *
     * Host and port of the source service.
     *
     * Host and port of the TimescaleDB service.
     *
     * Host and port of the Presto service.
     *
     * Host and port of the Redshift service.
     *
     * Host and port of the SingleStore service.
     *
     * Host and port of the Trino service.
     *
     * Host and port of the Vertica service.
     *
     * Host and port of the PinotDB Broker service.
     *
     * Host and port of the MongoDB service when using the `mongodb` connection scheme. Only
     * host when using the `mongodb+srv` scheme.
     *
     * Host and port of the Cassandra service when using the `cassandra` connection scheme. Only
     * host when using the `cassandra+srv` scheme.
     *
     * Host and port of the Doris service.
     *
     * Host and port of the StarRocks service.
     *
     * Host and port of the Teradata service.
     *
     * Host and Port of the SAP ERP instance.
     *
     * Host and port of the Azure Synapse service.
     *
     * Host and port of the Cockrooach service.
     *
     * ServiceNow instance URL (e.g., https://your-instance.service-now.com)
     *
     * Host and port of the Microsoft Fabric SQL endpoint (e.g.,
     * your-workspace.datawarehouse.fabric.microsoft.com:1433).
     *
     * Host and port of the Informix service.
     *
     * Host and port of the IOMETE service, e.g. dev.iomete.cloud:443
     *
     * Host and port of the QuestDB service (default PostgreSQL wire protocol port is 8812).
     *
     * Host and port of the Neo4j server, e.g. `localhost:7687`. The port can be omitted to use
     * 7687.
     *
     * Host and port of the Amundsen Neo4j Connection. This expect a URI format like:
     * bolt://localhost:7687.
     *
     * OpenMetadata Server Config. Must include API end point ex: http://localhost:8585/api
     *
     * Host and port of the Atlas service.
     *
     * Host and port of the Alation service.
     *
     * Host and port of the Collibra service.
     *
     * Ranger Admin, e.g. http://ranger-host:6080 (Ambari: admin-properties
     * policymgr_external_url).
     */
    hostPort?: string;
    /**
     * Pipeline Service Number Of Status
     *
     * Number of past flow run statuses to ingest per flow.
     *
     * Number of recent runs to fetch per flow or extract refresh.
     */
    numberOfStatus?: number;
    /**
     * Regex exclude pipelines.
     *
     * Regex to filter MuleSoft applications by name.
     *
     * Regex to only include/exclude pipelines that matches the pattern.
     *
     * Regex to only include/exclude Process Chains that match the pattern.
     *
     * Regex exclude or include pipelines that match the pattern.
     *
     * Regex to only include/exclude modules that matches the pattern.
     *
     * Regex to only include or exclude environments by name.
     */
    pipelineFilterPattern?: FilterPattern;
    /**
     * Spark metadata is pushed by the Spark Agent; pull-based metadata extraction is not
     * supported.
     */
    supportsMetadataExtraction?: boolean;
    /**
     * Service Type
     *
     * Custom pipeline service type
     *
     * Custom storage service type
     *
     * Custom database service type
     */
    type?: AirflowConnectionType;
    /**
     * Underlying database connection
     *
     * Optional. Underlying SSISDB connection. When omitted, the connector runs in file-only
     * mode and run history is not extracted.
     */
    databaseConnection?: DatabaseConnectionClass;
    /**
     * Underlying storage connection
     */
    packageConnection?: S3ConnectionClass | string;
    awsConfig?:         AWSCredentials;
    /**
     * Name of the Kafka Messaging Service associated with this Firehose Pipeline Service. e.g.
     * local_kafka
     *
     * Name of the Kafka Messaging Service associated with this KafkaConnect Pipeline Service.
     * e.g. local_kafka
     *
     * service type of the messaging source
     */
    messagingServiceName?: string[] | string;
    /**
     * Airbyte API version.
     *
     * Tableau API version. If not provided, the version will be used from the tableau server.
     *
     * SAP SuccessFactors OData API version.
     *
     * OpenMetadata server API version to use.
     */
    apiVersion?: string;
    /**
     * Choose between Basic authentication (for self-hosted) or OAuth 2.0 client credentials
     * (for Airbyte Cloud)
     *
     * Authentication mode to connect to hive.
     */
    auth?: AuthAuthentication | AuthEnum;
    /**
     * Fivetran API Key.
     *
     * API Key for Snowplow Console API
     *
     * API key to authenticate with the SAP ERP APIs.
     */
    apiKey?: string;
    /**
     * Fivetran API Secret.
     */
    apiSecret?: string;
    /**
     * Fivetran API Limit For Pagination.
     */
    limit?: number;
    /**
     * Destination schema holding the Fivetran Platform Connector log table, used to extract
     * per-phase run status. Leave empty to read the schema name from the Fivetran API.
     */
    logSchema?: string;
    /**
     * SSL Configuration for Prefect API connection.
     *
     * SSL Configuration details for DB2 connection. Provide CA certificate for server
     * validation, and optionally client certificate and key for mutual TLS authentication.
     *
     * SSL Configuration details.
     *
     * SSL/TLS certificate configuration for client authentication. Provide CA certificate,
     * client certificate, and private key for mutual TLS authentication.
     *
     * SSL Configuration details. Provide the CA certificate to validate the Informix server
     * certificate. Paste the PEM content directly or upload the certificate file.
     *
     * SSL Configuration for OpenMetadata Server
     */
    sslConfig?: Config;
    /**
     * Client SSL verification. Make sure to configure the SSLConfig if enabled.
     *
     * Boolean marking if we need to verify the SSL certs for KafkaConnect REST API. True by
     * default.
     *
     * Client SSL verification.
     *
     * Flag to verify SSL Certificate for OpenMetadata Server.
     */
    verifySSL?: boolean | VerifySSL;
    /**
     * URL to the Dagster instance
     *
     * DBT cloud Access URL.
     */
    host?: string;
    /**
     * Number of leading segments to remove from asset key paths before resolving to tables. For
     * example, if your asset keys follow the pattern 'project/environment/schema/table' but you
     * only need 'schema/table', set this to 2.
     */
    stripAssetKeyPrefixLength?: number;
    /**
     * Connection Time Limit Between OM and Dagster Graphql API in second
     *
     * HTTP timeout in seconds.
     */
    timeout?: number;
    /**
     * To Connect to Dagster Cloud
     *
     * Generated Token to connect to DBTCloud.
     *
     * Token to connect to Stitch api doc
     */
    token?: string;
    /**
     * We support username/password or client certificate authentication
     */
    nifiConfig?: NifiCredentialsConfiguration;
    /**
     * Access token to connect to DOMO
     */
    accessToken?: string;
    /**
     * API Host to connect to DOMO instance
     */
    apiHost?: string;
    /**
     * Client ID for DOMO
     *
     * Azure Application (client) ID for Service Principal authentication.
     *
     * OAuth2 Client ID. Required when authType is OAuth2Credentials.
     *
     * Azure Application (client) ID for service principal authentication.
     */
    clientId?: string;
    /**
     * URL of your Domo instance, e.g., https://openmetadata.domo.com
     */
    instanceDomain?: string;
    /**
     * Secret token to connect to DOMO
     *
     * Secret Token to connect DOMO
     */
    secretToken?: string;
    /**
     * Additional options appended to the Databend SQLAlchemy connection URL. For a non-TLS HTTP
     * endpoint, such as the default self-hosted port 8000, set sslmode to disable. For a TLS
     * endpoint, set sslmode to enable.
     */
    connectionOptions?: { [key: string]: string };
    /**
     * Source Python Class Name to instantiated by the ingestion workflow
     */
    sourcePythonClass?: string;
    /**
     * Choose between different authentication types for Databricks.
     *
     * Choose between Prefect Cloud or a self-hosted Prefect Server.
     *
     * Types of methods used to authenticate to the tableau instance
     *
     * Choose the ClickZetta authentication configuration.
     *
     * Choose Auth Config Type.
     *
     * Choose Auth Configuration Type.
     *
     * Choose how to authenticate with SAP SuccessFactors OData API.
     *
     * Choose between Dremio Cloud (SaaS) or Dremio Software (self-hosted) authentication.
     *
     * Credential the service principal uses to obtain Microsoft Entra ID access tokens for the
     * Fabric SQL endpoint.
     *
     * Types of methods used to authenticate to the alation instance
     */
    authType?:            AuthenticationType | NoConfigAuthenticationTypes;
    connectionArguments?: { [key: string]: any };
    /**
     * Connection timeout in seconds.
     *
     * The maximum amount of time (in seconds) to wait for a successful connection to the data
     * source. If the connection attempt takes longer than this timeout period, an error will be
     * returned.
     */
    connectionTimeout?: number | number;
    /**
     * Databricks compute resources URL.
     */
    httpPath?: string;
    /**
     * Number of days to look back when fetching lineage data from Databricks system tables
     * (system.access.table_lineage and system.access.column_lineage). Default is 90 days.
     */
    lineageLookBackDays?: number;
    /**
     * Spline UI Host & Port.
     */
    uiHostPort?: string;
    /**
     * Event broker configuration. Choose between Kafka and Kinesis.
     */
    brokerConfig?: BrokerConfiguration;
    /**
     * Map OpenLineage dataset namespaces (or prefixes) to OpenMetadata database service names.
     * Used when multiple services of the same type exist. Example: 'mysql://cluster-a:3306' ->
     * 'mysql-cluster-a'.
     */
    namespaceToServiceMapping?: { [key: string]: string };
    /**
     * We support username/password or No Authentication
     */
    KafkaConnectConfig?: UsernamePasswordAuthentication;
    /**
     * ID of your DBT cloud account
     */
    accountId?: string;
    /**
     * DBT cloud Metadata API URL.
     */
    discoveryAPI?: string;
    /**
     * List of IDs of your DBT cloud environments separated by comma `,`
     */
    environmentIds?: string[];
    /**
     * List of IDs of your DBT cloud jobs seperated by comma `,`
     */
    jobIds?: string[];
    /**
     * Number of runs to fetch from DBT cloud
     */
    numberOfRuns?: number;
    /**
     * List of IDs of your DBT cloud projects seperated by comma `,`
     */
    projectIds?: string[];
    /**
     * Number of days to look back when fetching lineage events from Matillion DPC OpenLineage
     * API.
     */
    lineageLookbackDays?: number;
    /**
     * Available sources to fetch metadata.
     *
     * Available sources to fetch files.
     */
    configSource?: DataLakeConfigurationSource;
    /**
     * The name of your azure data factory.
     */
    factory_name?: string;
    /**
     * The name of your resource group the data factory is associated with.
     */
    resource_group_name?: string;
    /**
     * Number of days in the past to filter pipeline runs.
     */
    run_filter_days?: number;
    /**
     * The azure subscription identifier.
     */
    subscription_id?: string;
    /**
     * Cloud provider where Snowplow is deployed
     */
    cloudProvider?: CloudProvider;
    /**
     * Path to pipeline configuration files for Community deployment
     */
    configPath?: string;
    /**
     * Snowplow Console URL for BDP deployment
     */
    consoleUrl?: string;
    /**
     * Snowplow deployment type (BDP for managed or Community for self-hosted)
     */
    deployment?: SnowplowDeployment;
    /**
     * Snowplow BDP Organization ID
     *
     * Anypoint Platform Organization ID. If not provided, the connector will use the user's
     * default organization.
     *
     * Salesforce Organization ID is the unique identifier for your Salesforce identity
     */
    organizationId?: string;
    /**
     * Choose between Connected App (OAuth 2.0) or Basic Authentication.
     */
    authentication?: AirflowConnectionAuthentication;
    /**
     * Anypoint Platform Environment ID. If not provided, the connector will discover all
     * accessible environments.
     */
    environmentId?: string;
    /**
     * Microsoft Fabric REST API base URL. Change it only for a workspace with workspace-level
     * private link.
     */
    apiEndpoint?: string;
    /**
     * Azure Active Directory authority URI. Defaults to https://login.microsoftonline.com/
     */
    authorityUri?: string;
    /**
     * Azure Application client secret for Service Principal authentication.
     *
     * Azure Application client secret for service principal authentication.
     */
    clientSecret?: string;
    /**
     * Azure Directory (tenant) ID for Service Principal authentication.
     *
     * Azure Directory (tenant) ID for service principal authentication.
     */
    tenantId?: string;
    /**
     * The Microsoft Fabric workspace ID where the pipelines are located.
     */
    workspaceId?: string;
    /**
     * Consumer key provided when you setup your Salesforce connected app
     *
     * Salesforce Consumer Key (Client ID) for OAuth 2.0 authentication. This is obtained from
     * your Salesforce Connected App configuration. Required along with Consumer Secret for
     * OAuth authentication.
     */
    consumerKey?: string;
    /**
     * Consumer secret provided when you setup your Salesforce connected app
     *
     * Salesforce Consumer Secret (Client Secret) for OAuth 2.0 authentication. This is obtained
     * from your Salesforce Connected App configuration. Required along with Consumer Key for
     * OAuth authentication.
     */
    consumerSecret?: string;
    /**
     * Name of the Data 360 database service to use for lineage resolution
     */
    data360DbServiceName?: string;
    /**
     * Optional configuration to toggle the ingestion of Data Lake Object to Data Model Object
     * lineage for every dataspace. This walks all Data Model Objects in the configured Data 360
     * database service, so it is off by default.
     */
    includeBulkLineage?: boolean;
    /**
     * Pagination limit used when fetching Data 360 objects. The default value is 10, and the
     * valid range is 1-200
     *
     * Pagination limit used while querying the SAP ERP API for fetching the entities
     *
     * Pagination limit used when fetching Data 360 objects. The default value is 10, and the
     * valid range is 1-100
     *
     * Pagination limit used for Alation APIs pagination
     */
    paginationLimit?: number;
    /**
     * API version of the Salesforce instance
     */
    salesforceApiVersion?: string;
    /**
     * Your org's My Domain, without `.salesforce.com`, e.g. `mycompany.my` for
     * `mycompany.my.salesforce.com`. The client-credentials flow works only on My Domain:
     * Salesforce rejects `login` and `test`.
     *
     * Domain of Salesforce instance
     */
    salesforceDomain?: string;
    /**
     * JSON object mapping a Data 360 connector or data source name to the OpenMetadata service
     * that holds it, used to resolve the upstream entity of a Data Stream. Example:
     * {"S3_Connector": "my-s3-service"}
     */
    serviceMapping?: string;
    /**
     * Supports Lineage Extraction.
     */
    supportsLineageExtraction?: boolean;
    /**
     * Supports Usage Extraction.
     */
    supportsUsageExtraction?: boolean;
    /**
     * Schema name in HANA where BW/4HANA ABAP metadata tables reside (e.g. SAPHANADB). Check
     * your system with: SELECT SCHEMA_NAME FROM SYS.TABLES WHERE TABLE_NAME = 'RSOADSO'.
     */
    abapSchema?: string;
    /**
     * Password for the HANA database user.
     *
     * Password of the hub account.
     *
     * Password to connect to AzureSQL.
     *
     * Password to connect to Clickhouse.
     *
     * Password to connect to Databend.
     *
     * Password to connect to DB2.
     *
     * Password to connect to Druid.
     *
     * Password to connect to Hive.
     *
     * Password to connect to Impala.
     *
     * Password to connect to MariaDB.
     *
     * Password to connect to MSSQL.
     *
     * Password to connect to SQLite. Blank for in-memory database.
     *
     * Password to connect to Oracle.
     *
     * Password to connect to Presto.
     *
     * Password to connect to Salesforce.
     *
     * Password for BasicAuth authentication. Required when authType is BasicAuth.
     *
     * Password to connect to SingleStore.
     *
     * Password to connect to Snowflake.
     *
     * Password to connect to Vertica.
     *
     * password to connect to the PinotDB.
     *
     * Password to connect to MongoDB.
     *
     * Password to connect to Couchbase.
     *
     * Password to connect to Doris.
     *
     * Password to connect to StarRocks.
     *
     * Password to connect to SAS Viya
     *
     * Password to connect to Teradata.
     *
     * Password to connect to Azure Synapse.
     *
     * Password to connect to Exasol.
     *
     * Password
     *
     * Password to connect to ServiceNow.
     *
     * Password to connect to BurstIQ.
     *
     * Password to connect to Informix.
     *
     * Password to connect to IOMETE.
     *
     * Password to connect to Neo4j.
     *
     * password to connect to the Amundsen Neo4j Connection.
     *
     * password to connect  to the Atlas.
     *
     * Password to connect to the Collibra.
     *
     * Password of the Ranger user.
     */
    password?: string;
    /**
     * HANA database username with access to BW metadata tables.
     *
     * Hub account used to read the spawn page; an admin also lists users and servers.
     *
     * Username to connect to AzureSQL. This user should have privileges to read the metadata.
     *
     * Username to connect to Clickhouse. This user should have privileges to read all the
     * metadata in Clickhouse.
     *
     * Username to connect to ClickZetta.
     *
     * Username to connect to Databend. The user must be able to read system and
     * information_schema metadata.
     *
     * Username to connect to DB2. This user should have privileges to read all the metadata in
     * DB2.
     *
     * Username to connect to Druid. This user should have privileges to read all the metadata
     * in Druid.
     *
     * Username to connect to Hive. This user should have privileges to read all the metadata in
     * Hive.
     *
     * Username to connect to Impala. This user should have privileges to read all the metadata
     * in Impala.
     *
     * Username to connect to MariaDB. This user should have privileges to read all the metadata
     * in MariaDB.
     *
     * Username to connect to MSSQL. This user should have privileges to read all the metadata
     * in MsSQL.
     *
     * Username to connect to MySQL. This user should have privileges to read all the metadata
     * in Mysql.
     *
     * Username to connect to SQLite. Blank for in-memory database.
     *
     * Username to connect to Oracle. This user should have privileges to read all the metadata
     * in Oracle.
     *
     * Username to connect to Postgres. This user should have privileges to read all the
     * metadata in Postgres.
     *
     * Username to connect to TimescaleDB. This user should have privileges to read all the
     * metadata in TimescaleDB.
     *
     * Username to connect to Presto. This user should have privileges to read all the metadata
     * in Postgres.
     *
     * Username to connect to Redshift. This user should have privileges to read all the
     * metadata in Redshift.
     *
     * Username to connect to Salesforce. This user should have privileges to read all the
     * metadata in Salesforce.
     *
     * SAP SuccessFactors user login name. For BasicAuth: used as the credential username. For
     * OAuth2Credentials: used as the SAML NameID — the user on whose behalf the token is
     * requested. The user must exist in the SF system and be permitted to use the OAuth2
     * application.
     *
     * Username to connect to SingleStore. This user should have privileges to read all the
     * metadata in MySQL.
     *
     * Username to connect to Snowflake. This user should have privileges to read all the
     * metadata in Snowflake.
     *
     * Username to connect to Trino. This user should have privileges to read all the metadata
     * in Trino.
     *
     * Username to connect to Vertica. This user should have privileges to read all the metadata
     * in Vertica.
     *
     * username to connect to the PinotDB. This user should have privileges to read all the
     * metadata in PinotDB.
     *
     * Username to connect to MongoDB. This user should have privileges to read all the metadata
     * in MongoDB.
     *
     * Username to connect to Cassandra. This user should have privileges to read all the
     * metadata in Cassandra.
     *
     * Username to connect to Couchbase. This user should have privileges to read all the
     * metadata in Couchbase.
     *
     * Username to connect to Greenplum. This user should have privileges to read all the
     * metadata in Greenplum.
     *
     * Username to connect to Doris. This user should have privileges to read all the metadata
     * in Doris.
     *
     * Username to connect to StarRocks. This user should have privileges to read all the
     * metadata in StarRocks.
     *
     * Username to connect to SAS Viya.
     *
     * Username to connect to Teradata. This user should have privileges to read all the
     * metadata in Teradata.
     *
     * Username to connect to Azure Synapse. This user should have privileges to read all the
     * metadata in Azure Synapse.
     *
     * Username to connect to Exasol. This user should have privileges to read all the metadata
     * in Exasol.
     *
     * Username to connect to Cockroach. This user should have privileges to read all the
     * metadata in Cockroach.
     *
     * Username
     *
     * Username to connect to ServiceNow. This user should have read access to sys_db_object and
     * sys_dictionary tables.
     *
     * Username to connect to BurstIQ. This user should have privileges to read all the metadata
     * in BurstIQ LifeGraph.
     *
     * Username to connect to Informix. This user should have privileges to read all the
     * metadata in Informix.
     *
     * Username to connect to IOMETE.
     *
     * Username to connect to QuestDB.
     *
     * Username to connect to Neo4j. The user needs read access to the graph schema of the
     * database.
     *
     * username to connect to the Amundsen Neo4j Connection.
     *
     * username to connect  to the Atlas. This user should have privileges to read all the
     * metadata in Atlas.
     *
     * Username to connect to the Collibra. This user should have privileges to read all the
     * metadata in Collibra.
     *
     * Ranger user with the Auditor role, for a Ranger Admin without Kerberos (SPNEGO) login.
     * Empty: log in with the Kerberos ticket.
     */
    username?: string;
    /**
     * Ingest the extract refresh tasks of published data sources and workbooks as pipelines,
     * with their refresh jobs as pipeline status. Reading refresh job history requires a site
     * administrator.
     */
    includeExtractRefreshes?: boolean;
    /**
     * Tableau Site Name.
     */
    siteName?: string;
    /**
     * Where the DI DSL is read from: the Flare 4 API (default) or a mounted volume.
     *
     * Where the BSL is read from: a mounted volume (default) or the BSL API once it is
     * available.
     */
    dslSource?: SlSource;
    /**
     * Publish DSL schemas, caches, entities and segments as tables as well.
     *
     * Publish BSL schemas, caches, entities and segments as tables. BSL modules carry their
     * lineage through these objects.
     */
    includeDslObjects?: boolean;
    publish?:           PublishOptions;
    /**
     * perModule analyses every folder that holds DSL files on its own; singleUnit analyses all
     * selected files together.
     */
    moduleMode?: ModuleMode;
    /**
     * Hub API token (scopes read:users, read:servers) for users and servers, instead of the
     * login.
     */
    apiToken?: string;
    /**
     * Hub base, e.g. http://aifabric:8686 (the /hub prefix is added).
     */
    hubUrl?: string;
    /**
     * Record user server starts as pipeline runs of their environment.
     */
    includeServers?: boolean;
    kubernetes?:     Kubernetes;
    /**
     * Bucket Names of the data source.
     */
    bucketNames?: string[];
    /**
     * Console EndPoint URL for S3-compatible services
     */
    consoleEndpointURL?: string;
    /**
     * Regex to only fetch containers that matches the pattern.
     *
     * Regex to include or exclude datasets by HDFS path.
     */
    containerFilterPattern?: FilterPattern;
    supportsProfiler?:       boolean;
    /**
     * Container Name of the data source.
     */
    containerName?: string;
    /**
     * Azure Credentials
     *
     * GCP Credentials
     */
    credentials?: AirflowConnectionCredentials;
    ambari?:      Ambari;
    /**
     * Folders to catalog. Use Browse to pick them; datasets are looked for under each one.
     */
    hdfsRoots?: string[];
    kerberos?:  Kerberos;
    /**
     * How many folder levels under each HDFS folder are searched for datasets.
     */
    maxDepth?: number;
    /**
     * WebHDFS endpoints, e.g. http://nn1:50070 or a Knox / HttpFS URL ending in /webhdfs/v1.
     * Empty: discovered from Ambari.
     *
     * WebHDFS endpoints, e.g. http://nn1:50070. Empty: discovered from Ambari.
     */
    namenodeUrls?: string[];
    /**
     * Read the columns of Parquet / ORC datasets from one file's footer.
     */
    readSchema?: boolean;
    /**
     * Billing Project ID
     */
    billingProjectId?: string;
    /**
     * Cost per TiB for BigQuery usage
     */
    costPerTB?: number;
    /**
     * Regex to only include/exclude databases that matches the pattern.
     *
     * Regex to only include or exclude matching databases.
     *
     * Regex to include or exclude Databend catalogs. Only the `default` catalog is currently
     * ingested.
     *
     * Regex to only include/exclude namespaces (sources/spaces) that match the pattern. In
     * Dremio Cloud, namespaces are mapped as databases.
     */
    databaseFilterPattern?: FilterPattern;
    /**
     * Option to include policy tags as part of column description.
     */
    includePolicyTags?: boolean;
    /**
     * Regex to only include/exclude schemas that matches the pattern.
     *
     * Regex to only include or exclude matching schemas.
     *
     * Regex to include or exclude Databend databases.
     *
     * Regex to only include/exclude schemas that matches the pattern. System schemas
     * (information_schema, _statistics_, sys) are excluded by default.
     *
     * Regex to include/exclude FHIR resource categories
     *
     * Regex to only include/exclude folders that match the pattern. In Dremio Cloud, folders
     * are mapped as schemas.
     *
     * Regex to only include/exclude IOMETE databases (e.g. 'default', 'finance_db') that match
     * the pattern. In IOMETE, a database corresponds to an OpenMetadata schema.
     *
     * Regex to only include/exclude InfoAreas that match the pattern.
     *
     * Regex to include or exclude namespaces.
     */
    schemaFilterPattern?: FilterPattern;
    /**
     * SQLAlchemy driver scheme options.
     *
     * Mongo connection scheme options.
     *
     * Couchbase driver scheme options.
     *
     * Neo4j driver URI scheme. Use `neo4j+s` for Neo4j Aura.
     */
    scheme?: AirflowConnectionScheme;
    /**
     * Regex to only include/exclude stored procedures that matches the pattern.
     */
    storedProcedureFilterPattern?:          FilterPattern;
    supportsAutoPartitionDetection?:        boolean;
    supportsDatabase?:                      boolean;
    supportsDataDiff?:                      boolean;
    supportsDBTExtraction?:                 boolean;
    supportsIncrementalMetadataExtraction?: boolean;
    supportsQueryComment?:                  boolean;
    supportsSystemProfile?:                 boolean;
    /**
     * Regex to only include/exclude tables that matches the pattern.
     *
     * Regex to only include or exclude matching tables.
     *
     * Regex to include or exclude tables and views.
     *
     * Regex to include/exclude FHIR resource types
     *
     * Regex to only include/exclude tables that match the pattern.
     *
     * Regex to only include/exclude dictionaries (tables) that matches the pattern.
     *
     * Regex to only include/exclude InfoProviders (ADSOs, CompositeProviders) that match the
     * pattern.
     *
     * Regex to include or exclude tables.
     */
    tableFilterPattern?: FilterPattern;
    /**
     * Taxonomy location used to fetch policy tags
     */
    taxonomyLocation?: string;
    /**
     * Project IDs used to fetch policy tags
     */
    taxonomyProjectID?: string[];
    /**
     * Location used to query INFORMATION_SCHEMA.JOBS_BY_PROJECT to fetch usage data. You can
     * pass multi-regions, such as `us` or `eu`, or you specific region. Australia and Asia
     * multi-regions are not yet in GA.
     */
    usageLocation?: string;
    /**
     * Catalog ID for Athena. For S3 Tables, use the format 's3tablescatalog/<bucket-name>'. For
     * cross-account Glue catalogs, use the AWS account ID. If not provided, defaults to the
     * caller's AWS account.
     */
    catalogId?: string;
    /**
     * Optional name to give to the database in OpenMetadata. If left blank, we will use default
     * as the database name.
     *
     * ClickZetta workspace to ingest.
     *
     * Optional name to give to the database in OpenMetadata. If left blank, the Glue Catalog ID
     * (your AWS account ID) is used. This only names the database in OpenMetadata, it does not
     * select which Glue database to ingest.
     *
     * Optional name to give to the database in OpenMetadata. If left blank, we will use 'epic'
     * as the database name.
     *
     * Neo4j database to extract metadata from. If left blank, the user's home database is
     * used.
     *
     * Name of the database HBase namespaces are cataloged under.
     */
    databaseName?: string;
    /**
     * S3 Staging Directory. Example: s3://postgres/input/
     */
    s3StagingDir?: string;
    /**
     * Athena workgroup that runs the ingestion queries and whose query history usage and
     * lineage read. When empty, queries run in the default workgroup and query history is read
     * from every enabled workgroup.
     */
    workgroup?: string;
    /**
     * This parameter determines the mode of authentication for connecting to AzureSQL using
     * ODBC. If 'Active Directory Password' is selected, you need to provide the password. If
     * 'Active Directory Integrated' is selected, password is not required as it uses the
     * logged-in user's credentials. This mode is useful for establishing secure and seamless
     * connections with AzureSQL.
     *
     * This parameter determines the mode of authentication for connecting to Azure Synapse
     * using ODBC. If 'Active Directory Password' is selected, you need to provide the password.
     * If 'Active Directory Integrated' is selected, password is not required as it uses the
     * logged-in user's credentials. If 'Active Directory Service Principal' is selected, you
     * need to provide clientId, clientSecret and tenantId. This mode is useful for establishing
     * secure and seamless connections with Azure Synapse.
     */
    authenticationMode?: any[] | boolean | number | null | AuthenticationModeObject | string;
    /**
     * Initial database to connect to. Metadata reading is restricted to this database unless
     * Ingest All Databases is enabled, in which case this database is used as the entry point
     * to discover and scan all databases.
     *
     * Database of the data source.
     *
     * Database of the data source. This is optional parameter, if you would like to restrict
     * the metadata reading to a single database. When left blank, OpenMetadata Ingestion
     * attempts to scan all the databases.
     *
     * Initial Redshift database to connect to. If you want to ingest all databases, set
     * ingestAllDatabases to true.
     *
     * Optional: Restrict metadata ingestion to a specific namespace (source/space). When left
     * blank, all namespaces will be ingested.
     *
     * Database of the data source. This is the name of your Fabric Warehouse or Lakehouse. This
     * is optional parameter, if you would like to restrict the metadata reading to a single
     * database. When left blank, OpenMetadata Ingestion attempts to scan all the databases.
     */
    database?: string;
    /**
     * SQLAlchemy driver for AzureSQL.
     *
     * ODBC driver version in case of pyodbc connection.
     */
    driver?: string;
    /**
     * Ingest data from all databases in Azuresql. You can use databaseFilterPattern on top of
     * this.
     *
     * Ingest data from all databases in Mssql. You can use databaseFilterPattern on top of
     * this.
     *
     * Ingest data from all databases in Postgres. You can use databaseFilterPattern on top of
     * this.
     *
     * Ingest data from all databases in TimescaleDB. You can use databaseFilterPattern on top
     * of this.
     *
     * Ingest data from all databases in Redshift. You can use databaseFilterPattern on top of
     * this.
     *
     * Ingest data from all databases in Greenplum. You can use databaseFilterPattern on top of
     * this.
     *
     * Ingest data from all databases in Azure Synapse. You can use databaseFilterPattern on top
     * of this.
     *
     * Ingest data from all databases (Warehouses and Lakehouses) in Microsoft Fabric. You can
     * use databaseFilterPattern on top of this.
     *
     * Ingest data from all databases in Informix. You can use databaseFilterPattern on top of
     * this.
     */
    ingestAllDatabases?: boolean;
    /**
     * Database Schema of the data source. This is optional parameter, if you would like to
     * restrict the metadata reading to a single schema. When left blank, OpenMetadata Ingestion
     * attempts to scan all the schemas.
     *
     * Optional schema restriction. When omitted, OpenMetadata attempts to scan all schemas.
     *
     * Optional Databend database to ingest. It is also used as the initial database of the
     * connection. When omitted, the connection starts in the `default` database and all
     * accessible Databend databases are scanned as OpenMetadata schemas.
     *
     * databaseSchema of the data source. This is optional parameter, if you would like to
     * restrict the metadata reading to a single databaseSchema. When left blank, OpenMetadata
     * Ingestion attempts to scan all the databaseSchema.
     *
     * Optional name to give to the schema in OpenMetadata. If left blank, we will use default
     * as the schema name
     *
     * IOMETE database to restrict metadata ingestion to (e.g. default, finance_db). This is an
     * optional parameter; if left blank, OpenMetadata attempts to scan all databases in the
     * catalog.
     */
    databaseSchema?: string;
    /**
     * Clickhouse SQL connection duration.
     */
    duration?: number;
    /**
     * Use HTTPS Protocol for connection with clickhouse
     */
    https?: boolean;
    /**
     * Path to key file for establishing secure connection
     */
    keyfile?: string;
    /**
     * Establish secure connection with clickhouse
     */
    secure?: boolean;
    /**
     * Protocol used to connect to ClickZetta.
     *
     * Protocol ( Connection Argument ) to connect to Presto.
     */
    protocol?: string;
    /**
     * Optional ClickZetta table or view used for usage and query-lineage extraction. Set this
     * to information_schema.job_history for workspace-local native history or
     * sys.information_schema.job_history for cross-workspace native history; the connector maps
     * their native columns and scopes them to the configured workspace and schema. Custom
     * tables or views must expose query_text, query_type, user_name, database_name,
     * schema_name, start_time, end_time, duration, aborted, and cost columns.
     *
     * Table name to fetch the query history.
     *
     * Table or view to read lineage and usage query history from, instead of Query Store or the
     * plan-cache DMVs. It must expose the columns database_name, query_text, start_time,
     * end_time, duration, schema_name, query_type, user_name and aborted.
     *
     * Table name to fetch the query history. When set, this overrides the default
     * 'mysql.general_log' (or 'mysql.slow_log' when 'useSlowLogs' is enabled). The custom table
     * must expose columns compatible with the selected log path.
     */
    queryHistoryTable?: string;
    /**
     * ClickZetta virtual cluster used for metadata extraction.
     */
    virtualCluster?: string;
    /**
     * Catalog of the data source(Example: hive_metastore). This is optional parameter, if you
     * would like to restrict the metadata reading to a single catalog. When left blank,
     * OpenMetadata Ingestion attempts to scan all the catalog.
     *
     * Presto catalog
     *
     * Catalog of the data source.
     *
     * Catalog of the data source (e.g. spark_catalog). This is an optional parameter; if left
     * blank, OpenMetadata uses default catalog.
     */
    catalog?: string;
    /**
     * Policy agent configuration for access control extraction.
     */
    policyAgentConfig?: PolicyAgentConfig;
    /**
     * CLI Driver version to connect to DB2. If not provided, the latest version will be used.
     */
    clidriverVersion?: string;
    /**
     * License to connect to DB2.
     */
    license?: string;
    /**
     * License file name to connect to DB2.
     */
    licenseFileName?: string;
    /**
     * SSL Mode to connect to Informix. Use 'disable' for no SSL, 'require' for encrypted SSL
     * without certificate verification, or 'verify-ca' to validate the server certificate
     * against the provided CA certificate.
     */
    sslMode?:                       SSLMode;
    supportsViewLineageExtraction?: boolean;
    /**
     * Authentication options to pass to Hive connector. These options are based on SQLAlchemy.
     *
     * Authentication options to pass to Impala connector. These options are based on SQLAlchemy.
     */
    authOptions?: string;
    /**
     * If authenticating with Kerberos specify the Kerberos service name
     */
    kerberosServiceName?: string;
    /**
     * Hive Metastore Connection Details
     */
    metastoreConnection?: HiveMetastoreConnectionDetails;
    /**
     * Enable SSL connection to Hive server. When enabled, SSL transport will be used for secure
     * communication.
     *
     * Establish secure connection with Impala
     */
    useSSL?: boolean;
    /**
     * Authentication mode to connect to Impala.
     */
    authMechanism?: AuthMechanismEnum;
    /**
     * Request SSL/TLS encryption for the MSSQL connection. Honoured directly by mssql+pyodbc.
     * mssql+pytds encrypts only when a CA certificate is supplied in SSL Configuration, and
     * logs a warning otherwise. mssql+pymssql takes no TLS settings at all - encryption is
     * decided by FreeTDS configuration.
     */
    encrypt?: boolean;
    /**
     * Discover SQL Server synonyms and record them as alternate names (aliases) on the table
     * they resolve to. Also enables alias resolution when building lineage.
     */
    includeSynonyms?: boolean;
    /**
     * Trust the server certificate without validation. Set to false in production to validate
     * server certificates against the certificate authority. On mssql+pytds the certificate
     * chain is always validated against the supplied CA certificate and only the host name
     * check is dropped.
     */
    trustServerCertificate?: boolean;
    /**
     * Use slow logs to extract lineage.
     */
    useSlowLogs?: boolean;
    /**
     * How to run the SQLite database. :memory: by default.
     */
    databaseMode?: string;
    /**
     * Ingest Oracle Global Temporary Tables (GTTs). GTTs have permanent definitions in the data
     * dictionary (DURATION is SYS$SESSION or SYS$TRANSACTION) but their data is session-scoped.
     * When enabled, GTTs are ingested with TableType=Local so they can be distinguished from
     * regular tables.
     */
    includeTemporaryTables?: boolean;
    /**
     * This directory will be used to set the LD_LIBRARY_PATH env variable. It is required if
     * you need to enable thick connection mode. By default, we bring instant client 19 and
     * point to /instantclient.
     */
    instantClientDirectory?: string;
    /**
     * Connect with oracle by either passing service name or database schema name.
     */
    oracleConnectionType?: OracleConnectionType;
    /**
     * Controls how Oracle identifier names (tables, columns, schemas) are stored in
     * OpenMetadata. When disabled (default), Oracle's UPPERCASE unquoted identifiers (e.g.
     * EMPLOYEES) are not guaranteed to be stored as-is — identifiers with the same letters but
     * different case (e.g. unquoted EMPLOYEES and quoted 'employees') will collide into the
     * same name. When enabled, names are stored exactly as Oracle persists them, which solves
     * same-name collisions between quoted and unquoted identifiers. WARNING: enabling this
     * after data has already been ingested with the default setting will change the stored
     * names of all existing tables, columns, schemas, and constraints — breaking attached tags,
     * descriptions, lineage, data quality tests, and any other metadata associated with those
     * entities. If you must switch, soft-delete all previously ingested entities before
     * re-ingesting.
     */
    preserveIdentifierCase?: boolean;
    /**
     * Use Oracle DBA_* tables instead of ALL_* tables for metadata ingestion. Requires DBA
     * privileges.
     */
    useDBATable?: boolean;
    /**
     * Custom OpenMetadata Classification name for Postgres policy tags.
     *
     * Custom OpenMetadata Classification name for TimescaleDB policy tags.
     */
    classificationName?: string;
    /**
     * Fully qualified name of the view or table to use for query logs. If not provided,
     * defaults to pg_stat_statements. Use this to configure a custom view (e.g.,
     * my_schema.custom_pg_stat_statements) when direct access to pg_stat_statements is
     * restricted.
     */
    queryStatementSource?: string;
    /**
     * Verify ( Connection Argument for SSL ) to connect to Presto.
     *
     * Verify ( Connection Argument for SSL ) to connect to Trino.
     */
    verify?: string;
    /**
     * Redshift cluster identifier. Leave empty for standard Redshift hostnames
     * (*.redshift.amazonaws.com) - it is derived automatically. Set this ONLY when using IAM
     * authentication through a PrivateLink/VPC endpoint (vpce-...) or a custom DNS name. Find
     * it in AWS Console -> Amazon Redshift -> Clusters ('Cluster identifier' column).
     */
    clusterIdentifier?: string;
    /**
     * Redshift Serverless workgroup name. Leave empty for standard Redshift Serverless
     * hostnames (*.redshift-serverless.amazonaws.com) - it is derived automatically. Set this
     * ONLY when using IAM authentication through a PrivateLink/VPC endpoint (vpce-...) or a
     * custom DNS name. Find it in AWS Console -> Amazon Redshift -> Redshift Serverless ->
     * Workgroups.
     */
    workgroupName?: string;
    /**
     * Salesforce Security Token for username/password authentication.
     */
    securityToken?: string;
    /**
     * List of Salesforce Object Names to ingest. If specified, only these objects will be
     * fetched. Leave empty to fetch all objects (subject to tableFilterPattern).
     */
    sobjectNames?: string[];
    /**
     * SAP SuccessFactors OData API base URL. For example: https://api4.successfactors.com
     */
    baseUrl?: string;
    /**
     * SAP SuccessFactors Company ID (tenant identifier). Required for all API calls.
     */
    companyId?: string;
    /**
     * PEM-encoded RSA private key used to sign SAML assertions for OAuth2 SAML Bearer flow.
     * Required when authType is OAuth2Credentials.
     *
     * Connection to Snowflake instance via Private Key
     */
    privateKey?: string;
    /**
     * OAuth2 Token endpoint URL. Required when authType is OAuth2Credentials. For example:
     * https://api4.successfactors.com/oauth/token
     */
    tokenUrl?: string;
    /**
     * Number of days of ACCESS_HISTORY scanned per query when 'Use Access History for Lineage'
     * is enabled. The lineage time window is split into chunks of this many days to keep each
     * Snowflake query bounded and avoid client/server timeouts over long windows. Lower this
     * value if queries still time out on very busy accounts.
     */
    accessHistoryChunkSize?: number;
    /**
     * If the Snowflake URL is https://xyz1234.us-east-1.gcp.snowflakecomputing.com, then the
     * account is xyz1234.us-east-1.gcp
     *
     * Specifies an account string to override the default account string defined for the
     * database user. Accounts are used by the database for workload management and resource
     * usage monitoring.
     */
    account?: string;
    /**
     * Full name of the schema where the account usage data is stored.
     */
    accountUsageSchema?: string;
    /**
     * Keep the session alive for long-running scans.
     */
    clientSessionKeepAlive?: boolean;
    /**
     * Cost of credit for the Snowflake account.
     */
    creditCost?: number;
    /**
     * Ingest Snowflake semantic views as data assets.
     */
    includeSemanticViews?: boolean;
    /**
     * Ingest external and internal stages.
     */
    includeStages?: boolean;
    /**
     * Ingest Snowflake streams as data assets.
     */
    includeStreams?: boolean;
    /**
     * Ingest transient tables alongside permanent ones.
     */
    includeTransientTables?: boolean;
    /**
     * Session query tag used to monitor usage on snowflake. To use a query tag snowflake user
     * should have enough privileges to alter the session.
     */
    queryTag?: string;
    /**
     * Snowflake Role.
     */
    role?: string;
    /**
     * Snowflake Passphrase Key used with Private Key
     */
    snowflakePrivatekeyPassphrase?: string;
    /**
     * Snowflake source host for the Snowflake account.
     */
    snowflakeSourceHost?: string;
    /**
     * Number of tables whose DML history is read from QUERY_HISTORY with a single query when
     * the profiler computes system metrics. Higher values issue fewer scans but hold more
     * history in memory at once.
     */
    systemMetricsBatchSize?: number;
    /**
     * Use Snowflake's ACCOUNT_USAGE.ACCESS_HISTORY view as the source of query lineage.
     * ACCESS_HISTORY provides Snowflake-computed table- and column-level lineage, including for
     * queries OpenMetadata cannot parse. Enabled by default; if the configured role cannot read
     * ACCESS_HISTORY, ingestion automatically falls back to the legacy query-log parser.
     */
    useAccessHistory?: boolean;
    /**
     * Snowflake warehouse.
     */
    warehouse?: string;
    /**
     * Proxies for the connection to Trino data source
     */
    proxies?: { [key: string]: string };
    /**
     * Pinot Controller Host and Port of the data source.
     */
    pinotControllerHost?: string;
    /**
     * Bucket Name of the data source.
     */
    bucketName?: string;
    /**
     * Escape character for CSV and TSV files. Defaults to backslash. Set to an empty string for
     * files that use doubled quotes and literal backslashes.
     */
    csvEscapeChar?: string;
    /**
     * Prefix of the data source.
     */
    prefix?: string;
    /**
     * Skip files in cold storage tiers (e.g., S3 Glacier, Azure Archive/Cool/Cold, GCS
     * Coldline/Archive). When enabled, only files in hot/standard storage tiers will be
     * processed.
     */
    skipColdStorage?: boolean;
    /**
     * Couchbase connection Bucket options.
     */
    bucket?: string;
    /**
     * Hostname of the Couchbase service.
     */
    hostport?: string;
    /**
     * Ingest the measures of a Unity Catalog metric view as Metric entities, and the lineage
     * from the relations it reads.
     */
    includeMetricViews?: boolean;
    /**
     * Enable dataflow for ingestion
     */
    dataflows?: boolean;
    /**
     * Custom filter for dataflows
     */
    dataflowsCustomFilter?: { [key: string]: any } | string;
    /**
     * Enable datatables for ingestion
     */
    datatables?: boolean;
    /**
     * Custom filter for datatables
     */
    dataTablesCustomFilter?: { [key: string]: any } | string;
    /**
     * Enable report for ingestion
     */
    reports?: boolean;
    /**
     * Custom filter for reports
     */
    reportsCustomFilter?: { [key: string]: any } | string;
    /**
     * Hostname of SAS Viya deployment.
     */
    serverHost?: string;
    /**
     * Specifies additional data needed by a logon mechanism, such as a secure token,
     * Distinguished Name, or a domain/realm name. LOGDATA values are specific to each logon
     * mechanism. The entire value is protected as a secret, including non-secret names. Secret
     * references must resolve to the entire LOGDATA value.
     */
    logdata?: string;
    /**
     * Specifies the logon authentication method. Possible values are TD2 (the default), JWT,
     * LDAP, KRB5 for Kerberos, or TDNEGO
     */
    logmech?: Logmech;
    /**
     * Specifies the transaction mode for the connection
     */
    tmode?: TransactionMode;
    /**
     * Client SSL/TLS settings.
     */
    tls?: SSLTLSSettings;
    /**
     * HTTP Link for SSAS ACCESS
     */
    httpConnection?: string;
    /**
     * Base URL of the Epic FHIR server
     */
    fhirServerUrl?: string;
    /**
     * FHIR specification version (R4, STU3, DSTU2)
     */
    fhirVersion?: FHIRVersion;
    /**
     * If true, ServiceNow application scopes will be imported as database schemas. Otherwise, a
     * single default schema will be used.
     */
    includeScopes?: boolean;
    /**
     * If true, both admin and system tables (sys_* tables) will be fetched. If false, only
     * admin tables will be fetched.
     */
    includeSystemTables?: boolean;
    /**
     * BurstIQ customer name for API requests.
     */
    biqCustomerName?: string;
    /**
     * BurstIQ Secure Data Zone (SDZ) name for API requests.
     */
    biqSdzName?: string;
    /**
     * BurstIQ system wallet ID sent as the biq_system_wallet_id header. Required for profiler
     * data access.
     */
    biqSystemWalletId?: string;
    /**
     * BurstIQ Keycloak realm name (e.g., 'ems' from https://auth.burstiq.com/realms/ems).
     */
    realmName?: string;
    /**
     * Informix server name as defined in the sqlhosts file or INFORMIXSERVER environment
     * variable.
     */
    serverName?: string;
    /**
     * IOMETE lakehouse cluster name to connect to.
     */
    cluster?: string;
    /**
     * IOMETE data plane name.
     */
    dataPlane?: string;
    /**
     * Also ingest relationship types as tables in the `relationships` schema, with their
     * properties as columns.
     */
    includeRelationships?: boolean;
    /**
     * Regex to only include/exclude node and relationship properties (columns) that match the
     * pattern, e.g. properties written back by graph algorithms.
     */
    propertyFilterPattern?: FilterPattern;
    /**
     * hbase.rootdir, e.g. /apps/hbase/data. Empty: discovered from Ambari (hbase-site).
     */
    hbaseRootDir?: string;
    /**
     * Also catalog the `hbase` system namespace (meta, namespace tables).
     */
    includeSystemNamespace?: boolean;
    /**
     * Enable encryption for the Amundsen Neo4j Connection.
     */
    encrypted?: boolean;
    /**
     * Maximum connection lifetime for the Amundsen Neo4j Connection.
     */
    maxConnectionLifeTime?: number;
    /**
     * Enable SSL validation for the Amundsen Neo4j Connection.
     */
    validateSSL?: boolean;
    /**
     * Maximum number of events sent in a batch (Default 100).
     */
    batchSize?: number;
    /**
     * List of entities that you need to reindex
     */
    entities?:      string[];
    recreateIndex?: boolean;
    runMode?:       RunMode;
    /**
     * Recreate Indexes with updated Language
     */
    searchIndexMappingLanguage?: SearchIndexMappingLanguage;
    /**
     * OpenMetadata Server Authentication Provider.
     */
    authProvider?: AuthProvider;
    /**
     * Cluster name to differentiate OpenMetadata Server instance
     */
    clusterName?: string;
    /**
     * Configuration for Sink Component in the OpenMetadata Ingestion Framework.
     */
    elasticsSearch?: ElasticsSearch;
    /**
     * Validate Openmetadata Server & Client Version.
     */
    enableVersionValidation?: boolean;
    extraHeaders?:            { [key: string]: string };
    /**
     * Force the overwriting of any entity during the ingestion.
     */
    forceEntityOverwriting?: boolean;
    /**
     * Include Dashboards for Indexing
     */
    includeDashboards?: boolean;
    /**
     * Include Database Services for Indexing
     */
    includeDatabaseServices?: boolean;
    /**
     * Include Glossary Terms for Indexing
     */
    includeGlossaryTerms?: boolean;
    /**
     * Include Messaging Services for Indexing
     */
    includeMessagingServices?: boolean;
    /**
     * Include MlModels for Indexing
     */
    includeMlModels?: boolean;
    /**
     * Include Pipelines for Indexing
     */
    includePipelines?: boolean;
    /**
     * Include Pipeline Services for Indexing
     */
    includePipelineServices?: boolean;
    /**
     * Include Tags for Policy
     */
    includePolicy?: boolean;
    /**
     * Include Tables for Indexing
     */
    includeTables?: boolean;
    /**
     * Include Tags for Indexing
     *
     * Migrate Purview classifications and labels as tags under the classification set in
     * classificationName.
     */
    includeTags?: boolean;
    /**
     * Include Teams for Indexing
     */
    includeTeams?: boolean;
    /**
     * Include Topics for Indexing
     */
    includeTopics?: boolean;
    /**
     * Include Users for Indexing
     */
    includeUsers?: boolean;
    /**
     * Limit the number of records for Indexing.
     */
    limitRecords?: number;
    /**
     * Secrets Manager Loader for the Pipeline Service Client.
     */
    secretsManagerLoader?: SecretsManagerClientLoader;
    /**
     * Secrets Manager Provider for OpenMetadata Server.
     */
    secretsManagerProvider?: SecretsManagerProvider;
    /**
     * OpenMetadata Client security configuration.
     */
    securityConfig?: OpenMetadataJWTClientConfig;
    /**
     * If set to true, when creating a service during the ingestion we will store its Service
     * Connection. Otherwise, the ingestion will create a bare service without connection
     * details.
     */
    storeServiceConnection?: boolean;
    /**
     * Flag to enable Data Insight Extraction
     */
    supportsDataInsightExtraction?: boolean;
    /**
     * Flag to enable ElasticSearch Reindexing Extraction
     */
    supportsElasticSearchReindexingExtraction?: boolean;
    /**
     * service type of the data source.
     */
    databaseServiceName?: string[];
    /**
     * Name of the Entity Type available in Atlas.
     */
    entity_type?: string;
    /**
     * Custom OpenMetadata Classification name for alation tags.
     */
    alationTagClassificationName?: string;
    /**
     * Specifies if hidden datasources should be included while ingesting.
     */
    includeHiddenDatasources?: boolean;
    /**
     * Specifies if undeployed datasources should be included while ingesting.
     */
    includeUndeployedDatasources?: boolean;
    /**
     * Specifies if Dashboards are to be ingested while running the ingestion job.
     */
    ingestDashboards?: boolean;
    /**
     * Specifies if Datasources are to be ingested while running the ingestion job.
     */
    ingestDatasources?: boolean;
    /**
     * Specifies if Domains are to be ingested while running the ingestion job.
     */
    ingestDomains?: boolean;
    /**
     * Specifies if Knowledge Articles are to be ingested while running the ingestion job.
     */
    ingestKnowledgeArticles?: boolean;
    /**
     * Specifies if Users and Groups are to be ingested while running the ingestion job.
     */
    ingestUsersAndGroups?: boolean;
    /**
     * Project name to create the refreshToken. Can be anything
     */
    projectName?:     string;
    datasourceLinks?: { [key: string]: string };
    /**
     * Regex to only include/exclude domains that match the pattern.
     */
    domainFilterPattern?: FilterPattern;
    /**
     * Enable enrichment of existing OpenMetadata assets with Collibra metadata (descriptions,
     * tags, owners). When enabled, the connector will match Collibra assets to OpenMetadata
     * entities and apply metadata without creating new assets.
     */
    enableEnrichment?: boolean;
    /**
     * Regex to only include/exclude glossaries that match the pattern.
     */
    glossaryFilterPattern?: FilterPattern;
    accountName?:           string;
    /**
     * Optional. Regular-expression rules for Purview asset types the connector does not match
     * on its own, or to override how it matches one. A rule for a Purview type replaces the
     * built-in matching for that type.
     */
    assetMappings?: AssetMapping[];
    /**
     * Optional Data Map endpoint override. Defaults to https://<accountName>.purview.azure.com.
     */
    dataMapEndpoint?: string;
    /**
     * Inventory and validate mappings without writing to OpenMetadata.
     */
    dryRun?:               boolean;
    enableClassicCatalog?: boolean;
    enableUnifiedCatalog?: boolean;
    /**
     * Maximum existing users plus teams indexed for deterministic SCIM identity resolution.
     */
    identityLimit?: number;
    /**
     * Migrate Purview custom attributes as custom properties on assets, glossaries, glossary
     * terms, domains and data products.
     */
    includeCustomProperties?: boolean;
    /**
     * Migrate Purview descriptions onto existing assets and their columns. Glossary terms,
     * domains and data products always keep their description, which OpenMetadata requires.
     */
    includeDescriptions?: boolean;
    /**
     * Migrate Purview glossaries and terms. When disabled, term assignments on assets are
     * skipped as well.
     */
    includeGlossaries?: boolean;
    /**
     * Use classic description when userDescription is absent. Disabled by default because scans
     * can populate description.
     */
    includeLegacyDescriptions?: boolean;
    /**
     * Migrate lineage curated in Purview, including column lineage, between existing assets.
     */
    includeLineage?: boolean;
    /**
     * Migrate Purview owner and expert contacts, matched to existing OpenMetadata users and
     * teams.
     */
    includeOwners?: boolean;
    maxRetries?:    number;
    /**
     * Replace existing curated descriptions when true. Existing owners and labels are retained
     * and merged.
     */
    overwriteMetadata?:     boolean;
    pageSize?:              number;
    requestTimeoutSeconds?: number;
    /**
     * Optional. The OpenMetadata services holding the assets Purview describes, for example the
     * Azure SQL and Snowflake services. Each Purview asset is matched to the listed service its
     * source belongs to, read from the service's connection (host, account or workspace). Leave
     * empty to consider every service; assets whose source fits none, or several, are reported
     * and skipped.
     */
    targetServices?:         TargetService[];
    unifiedCatalogEndpoint?: string;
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
     * Regex to include or exclude Ranger services (repositories) by name.
     */
    rangerServiceFilterPattern?: FilterPattern;
    [property: string]: any;
}

/**
 * We support username/password or No Authentication
 *
 * username/password auth
 */
export interface UsernamePasswordAuthentication {
    /**
     * KafkaConnect password to authenticate to the API.
     */
    password?: string;
    /**
     * KafkaConnect user to authenticate to the API.
     */
    username?: string;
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
 * Maps a Purview qualified name to an existing OpenMetadata asset. Captures from
 * qualifiedNamePattern and the service name are available to targetFqnTemplate.
 */
export interface AssetMapping {
    /**
     * Optional named regex group containing an existing column name. When set, only curated
     * column descriptions and labels are patched.
     */
    columnNameGroup?: string;
    /**
     * Purview Data Map entityType or Unified Catalog source.assetType.
     */
    purviewType: string;
    /**
     * Python regular expression matched against the complete Purview qualifiedName. Use Python
     * named groups such as (?P<database>...) for targetFqnTemplate values; the source validates
     * the pattern.
     */
    qualifiedNamePattern: string;
    /**
     * Existing OpenMetadata service name used by the target asset.
     */
    serviceName:  string;
    targetEntity: TargetEntity;
    /**
     * Existing asset FQN template, for example {service}.{database}.{schema}.{table}. Only used
     * for lookup, never for asset creation.
     */
    targetFqnTemplate: string;
}

export enum TargetEntity {
    APIEndpoint = "APIEndpoint",
    Chart = "Chart",
    Container = "Container",
    Dashboard = "Dashboard",
    DashboardDataModel = "DashboardDataModel",
    Database = "Database",
    DatabaseSchema = "DatabaseSchema",
    MlModel = "MlModel",
    Pipeline = "Pipeline",
    SearchIndex = "SearchIndex",
    StoredProcedure = "StoredProcedure",
    Table = "Table",
    Topic = "Topic",
}

/**
 * Choose between Basic authentication (for self-hosted) or OAuth 2.0 client credentials
 * (for Airbyte Cloud)
 *
 * Username and password authentication
 *
 * OAuth 2.0 client credentials authentication for Airbyte Cloud
 */
export interface AuthAuthentication {
    /**
     * Password to connect to Airbyte.
     */
    password?: string;
    /**
     * Username to connect to Airbyte.
     */
    username?: string;
    /**
     * Client ID for the application registered in Airbyte.
     */
    clientId?: string;
    /**
     * Client Secret for the application registered in Airbyte.
     */
    clientSecret?: string;
}

/**
 * Authentication mode to connect to hive.
 */
export enum AuthEnum {
    Basic = "BASIC",
    Custom = "CUSTOM",
    Gssapi = "GSSAPI",
    Jwt = "JWT",
    Kerberos = "KERBEROS",
    LDAP = "LDAP",
    None = "NONE",
    Nosasl = "NOSASL",
    Plain = "PLAIN",
}

/**
 * Authentication mode to connect to Impala.
 */
export enum AuthMechanismEnum {
    Gssapi = "GSSAPI",
    Jwt = "JWT",
    LDAP = "LDAP",
    Nosasl = "NOSASL",
    Plain = "PLAIN",
}

/**
 * OpenMetadata Server Authentication Provider.
 *
 * OpenMetadata Server Authentication Provider. Make sure configure same auth providers as
 * the one configured on OpenMetadata server.
 */
export enum AuthProvider {
    Auth0 = "auth0",
    AwsCognito = "aws-cognito",
    Azure = "azure",
    Basic = "basic",
    CustomOidc = "custom-oidc",
    Google = "google",
    LDAP = "ldap",
    Okta = "okta",
    Openmetadata = "openmetadata",
    Saml = "saml",
}

/**
 * Choose between different authentication types for Databricks.
 *
 * Personal Access Token authentication for Databricks.
 *
 * OAuth2 Machine-to-Machine authentication using Service Principal credentials for
 * Databricks.
 *
 * Azure Active Directory authentication for Azure Databricks workspaces using Service
 * Principal.
 *
 * Choose between Prefect Cloud or a self-hosted Prefect Server.
 *
 * Authentication configuration for Prefect Cloud.
 *
 * Authentication configuration for a self-hosted Prefect Server. Leave Basic Auth String
 * empty if the server has no auth enabled.
 *
 * Types of methods used to authenticate to the tableau instance
 *
 * Basic Auth Credentials
 *
 * Access Token Auth Credentials
 *
 * Tableau connected app (direct trust) credentials. OpenMetadata signs a short-lived JWT
 * with the secret and signs in as the given Tableau user.
 *
 * Common Database Connection Config
 *
 * Choose the ClickZetta authentication configuration.
 *
 * Choose Auth Config Type.
 *
 * IAM Auth Database Connection Config
 *
 * Azure Database Connection Config
 *
 * GCP CloudSQL Database Connection Config. Uses the Google Cloud SQL Python Connector.
 *
 * Choose Auth Configuration Type.
 *
 * Configuration for connecting to DataStax Astra DB in the cloud.
 *
 * Choose between Dremio Cloud (SaaS) or Dremio Software (self-hosted) authentication.
 *
 * Authentication configuration for Dremio Cloud using Personal Access Token (PAT). Dremio
 * Cloud is a fully managed SaaS platform.
 *
 * Authentication configuration for self-hosted Dremio Software using username and password.
 * Dremio Software is deployed on-premises or in your own cloud infrastructure.
 *
 * Credential the service principal uses to obtain Microsoft Entra ID access tokens for the
 * Fabric SQL endpoint.
 *
 * Authenticate the service principal with a client secret of its Microsoft Entra ID
 * application.
 *
 * Authenticate the service principal with an X.509 certificate registered on its Microsoft
 * Entra ID application.
 *
 * Types of methods used to authenticate to the alation instance
 *
 * API Access Token Auth Credentials
 */
export interface AuthenticationType {
    /**
     * Generated Personal Access Token for Databricks workspace authentication. This token is
     * created from User Settings -> Developer -> Access Tokens in your Databricks workspace.
     */
    token?: string;
    /**
     * Service Principal Application ID created in your Databricks Account Console for OAuth
     * Machine-to-Machine authentication.
     *
     * Client ID of the Tableau connected app.
     */
    clientId?: string;
    /**
     * OAuth Secret generated for the Service Principal in Databricks Account Console. Used for
     * secure OAuth2 authentication.
     *
     * Client secret value (not the secret ID) from the application's Certificates & secrets
     * page in Microsoft Entra ID.
     */
    clientSecret?: string;
    /**
     * Azure Service Principal Application (client) ID registered in your Azure Active Directory.
     */
    azureClientId?: string;
    /**
     * Azure Service Principal client secret created in Azure AD for authentication.
     */
    azureClientSecret?: string;
    /**
     * Azure Active Directory Tenant ID where your Service Principal is registered.
     */
    azureTenantId?: string;
    /**
     * Prefect Cloud Account ID. Found in the URL: app.prefect.cloud/account/{accountId}.
     */
    accountId?: string;
    /**
     * Prefect Cloud API key for authentication.
     */
    apiKey?: string;
    /**
     * Prefect Cloud Workspace ID. Found in the URL after /workspaces/{workspaceId}.
     */
    workspaceId?: string;
    /**
     * Self-hosted Prefect Server Basic Auth credential (PREFECT_SERVER_API_AUTH_STRING), format
     * 'user:password'. Leave empty if the server has no auth enabled.
     */
    authString?: string;
    /**
     * Password to access the service.
     *
     * Password to connect to source.
     *
     * Database user password. Leave empty if using IAM database authentication.
     *
     * Password for the Dremio Software user account.
     */
    password?: string;
    /**
     * Username to access the service.
     *
     * Tableau user to sign in as; ingestion runs with this user's permissions. On Tableau Cloud
     * this is the user's email address.
     *
     * Username for authenticating with Dremio Software. This user should have appropriate
     * permissions to access metadata.
     */
    username?: string;
    /**
     * Personal Access Token Name.
     */
    personalAccessTokenName?: string;
    /**
     * Personal Access Token Secret.
     */
    personalAccessTokenSecret?: string;
    /**
     * ID of the connected app secret.
     */
    secretId?: string;
    /**
     * Value of the connected app secret.
     */
    secretValue?: string;
    awsConfig?:   AWSCredentials;
    azureConfig?: AzureCredentials;
    /**
     * Use GCP IAM for database authentication instead of a password.
     */
    enableIamAuth?: boolean;
    /**
     * GCP credentials to use. If not provided, Application Default Credentials will be used.
     */
    gcpConfig?: GcpConfigClass;
    /**
     * JWT to connect to source.
     */
    jwt?: string;
    /**
     * Configuration for connecting to DataStax Astra DB in the cloud.
     */
    cloudConfig?: DataStaxAstraDBConfiguration;
    /**
     * Personal Access Token for authenticating with Dremio Cloud. Generate this token from your
     * Dremio Cloud account settings under Settings -> Personal Access Tokens.
     */
    personalAccessToken?: string;
    /**
     * Dremio Cloud Project ID (required). This unique identifier can be found in your Dremio
     * Cloud project URL or project settings.
     */
    projectId?: string;
    /**
     * Dremio Cloud region where your organization is hosted. Choose 'US' for United States
     * region or 'EU' for European region.
     */
    region?: CloudRegion;
    /**
     * URL to your self-hosted Dremio Software instance, including protocol and port (e.g.,
     * http://localhost:9047 or https://dremio.example.com:9047).
     */
    hostPort?: string;
    /**
     * PEM-encoded X.509 certificate uploaded to the application's Certificates & secrets page
     * in Microsoft Entra ID. It may be followed by its issuing certificate chain.
     */
    certificate?: string;
    /**
     * PEM-encoded private key of the certificate, as PKCS#8 (`BEGIN PRIVATE KEY` or `BEGIN
     * ENCRYPTED PRIVATE KEY`) or PKCS#1 (`BEGIN RSA PRIVATE KEY`). A single PEM file holding
     * both the key and the certificate can be supplied in both fields.
     */
    privateKey?: string;
    /**
     * Passphrase of an encrypted private key. Leave empty when the private key is not encrypted.
     */
    privateKeyPassphrase?: string;
    /**
     * Access Token for the API
     */
    accessToken?: string;
}

/**
 * AWS credentials for generating MWAA CLI token.
 *
 * AWS credentials configs.
 *
 * AWS credentials configuration.
 */
export interface AWSCredentials {
    /**
     * The Amazon Resource Name (ARN) of the role to assume. Required Field in case of Assume
     * Role
     */
    assumeRoleArn?: string;
    /**
     * An identifier for the assumed role session. Use the role session name to uniquely
     * identify a session when the same role is assumed by different principals or for different
     * reasons. Required Field in case of Assume Role
     */
    assumeRoleSessionName?: string;
    /**
     * The Amazon Resource Name (ARN) of the role to assume. Optional Field in case of Assume
     * Role
     */
    assumeRoleSourceIdentity?: string;
    /**
     * AWS Access key ID.
     */
    awsAccessKeyId?: string;
    /**
     * AWS Region
     */
    awsRegion: string;
    /**
     * AWS Secret Access Key.
     */
    awsSecretAccessKey?: string;
    /**
     * AWS Session Token.
     */
    awsSessionToken?: string;
    /**
     * Enable AWS IAM authentication. When enabled, uses the default credential provider chain
     * (environment variables, instance profile, etc.). Defaults to false for backward
     * compatibility.
     */
    enabled?: boolean;
    /**
     * EndPoint URL for the AWS
     */
    endPointURL?: string;
    /**
     * The name of a profile to use with the boto session.
     */
    profileName?: string;
}

/**
 * Azure Cloud Credentials
 *
 * Azure Credentials
 *
 * Available sources to fetch metadata.
 */
export interface AzureCredentials {
    /**
     * Account Name of your storage account
     */
    accountName?: string;
    /**
     * Your Service Principal App ID (Client ID)
     */
    clientId?: string;
    /**
     * Your Service Principal Password (Client Secret)
     */
    clientSecret?: string;
    /**
     * Scopes to get access token, for e.g. api://6dfX33ab-XXXX-49df-XXXX-3459eX817d3e/.default
     */
    scopes?: string;
    /**
     * Tenant ID of your Azure Subscription
     */
    tenantId?: string;
    /**
     * Key Vault Name
     */
    vaultName?: string;
}

/**
 * Configuration for connecting to DataStax Astra DB in the cloud.
 */
export interface DataStaxAstraDBConfiguration {
    /**
     * Timeout in seconds for establishing new connections to Cassandra.
     */
    connectTimeout?: number;
    /**
     * Timeout in seconds for individual Cassandra requests.
     */
    requestTimeout?: number;
    /**
     * File path to the Secure Connect Bundle (.zip) used for a secure connection to DataStax
     * Astra DB.
     */
    secureConnectBundle?: string;
    /**
     * The Astra DB application token used for authentication.
     */
    token?: string;
    [property: string]: any;
}

/**
 * GCP credentials configuration.
 *
 * GCP credentials configs.
 *
 * GCP credentials to use. If not provided, Application Default Credentials will be used.
 *
 * GCP Credentials
 */
export interface GcpConfigClass {
    /**
     * We support two ways of authenticating to GCP i.e via GCP Credentials Values or GCP
     * Credentials Path
     */
    gcpConfig: GCPCredentialsConfiguration;
    /**
     * we enable the authenticated service account to impersonate another service account
     */
    gcpImpersonateServiceAccount?: GCPImpersonateServiceAccountValues;
}

/**
 * We support two ways of authenticating to GCP i.e via GCP Credentials Values or GCP
 * Credentials Path
 *
 * Pass the raw credential values provided by GCP
 *
 * Pass the path of file containing the GCP credentials info
 *
 * Use the application default credentials
 */
export interface GCPCredentialsConfiguration {
    /**
     * Google Cloud auth provider certificate.
     */
    authProviderX509CertUrl?: string;
    /**
     * Google Cloud auth uri.
     */
    authUri?: string;
    /**
     * Google Cloud email.
     */
    clientEmail?: string;
    /**
     * Google Cloud Client ID.
     */
    clientId?: string;
    /**
     * Google Cloud client certificate uri.
     */
    clientX509CertUrl?: string;
    /**
     * Google Cloud private key.
     */
    privateKey?: string;
    /**
     * Google Cloud private key id.
     */
    privateKeyId?: string;
    /**
     * Project ID
     *
     * GCP Project ID to parse metadata from
     */
    projectId?: string[] | string;
    /**
     * Google Cloud token uri.
     */
    tokenUri?: string;
    /**
     * Google Cloud Platform account type.
     *
     * Google Cloud Platform ADC ( Application Default Credentials )
     */
    type?: string;
    /**
     * Google Cloud service domain, used to override the default `googleapis.com` domain for
     * sovereign or partner clouds (e.g. Trusted Partner Cloud service accounts).
     */
    universeDomain?: string;
    /**
     * Path of the file containing the GCP credentials info
     */
    path?: string;
    /**
     * Google Security Token Service audience which contains the resource name for the workload
     * identity pool and the provider identifier in that pool.
     */
    audience?: string;
    /**
     * This object defines the mechanism used to retrieve the external credential from the local
     * environment so that it can be exchanged for a GCP access token via the STS endpoint
     */
    credentialSource?: { [key: string]: string };
    /**
     * Google Cloud Platform account type.
     */
    externalType?: string;
    /**
     * Google Security Token Service subject token type based on the OAuth 2.0 token exchange
     * spec.
     */
    subjectTokenType?: string;
    /**
     * Google Security Token Service token exchange endpoint.
     */
    tokenURL?: string;
    [property: string]: any;
}

/**
 * we enable the authenticated service account to impersonate another service account
 *
 * Pass the values to impersonate a service account of Google Cloud
 */
export interface GCPImpersonateServiceAccountValues {
    /**
     * The impersonated service account email
     */
    impersonateServiceAccount?: string;
    /**
     * Number of seconds the delegated credential should be valid
     */
    lifetime?: number;
    [property: string]: any;
}

/**
 * Dremio Cloud region where your organization is hosted. Choose 'US' for United States
 * region or 'EU' for European region.
 */
export enum CloudRegion {
    Eu = "EU",
    Us = "US",
}

/**
 * Choose how to authenticate with SAP SuccessFactors OData API.
 *
 * Authentication type to connect to SAP SuccessFactors.
 *
 * Database Authentication types not requiring config.
 */
export enum NoConfigAuthenticationTypes {
    BasicAuth = "BasicAuth",
    OAuth2 = "OAuth2",
    OAuth2Credentials = "OAuth2Credentials",
}

/**
 * Choose between Connected App (OAuth 2.0) or Basic Authentication.
 *
 * Basic Auth Credentials
 *
 * OAuth 2.0 client credentials authentication for Airbyte Cloud
 */
export interface AirflowConnectionAuthentication {
    /**
     * Password to access the service.
     */
    password?: string;
    /**
     * Username to access the service.
     */
    username?: string;
    /**
     * Client ID for the application registered in Airbyte.
     */
    clientId?: string;
    /**
     * Client Secret for the application registered in Airbyte.
     */
    clientSecret?: string;
}

export interface AuthenticationModeObject {
    /**
     * Authentication from Connection String for AzureSQL.
     *
     * Authentication from Connection String for Azure Synapse.
     */
    authentication?: Authentication;
    /**
     * Connection Timeout from Connection String for AzureSQL.
     *
     * Connection Timeout from Connection String for Azure Synapse.
     */
    connectionTimeout?: number;
    /**
     * Encrypt from Connection String for AzureSQL.
     *
     * Encrypt from Connection String for Azure Synapse.
     */
    encrypt?: boolean;
    /**
     * Trust Server Certificate from Connection String for AzureSQL.
     *
     * Trust Server Certificate from Connection String for Azure Synapse.
     */
    trustServerCertificate?: boolean;
    [property: string]: any;
}

/**
 * Authentication from Connection String for AzureSQL.
 *
 * Authentication from Connection String for Azure Synapse.
 */
export enum Authentication {
    ActiveDirectoryIntegrated = "ActiveDirectoryIntegrated",
    ActiveDirectoryPassword = "ActiveDirectoryPassword",
    ActiveDirectoryServicePrincipal = "ActiveDirectoryServicePrincipal",
}

/**
 * Event broker configuration. Choose between Kafka and Kinesis.
 *
 * Kafka broker configuration for OpenLineage events.
 *
 * AWS Kinesis Data Streams configuration for OpenLineage events.
 */
export interface BrokerConfiguration {
    /**
     * Kafka bootstrap servers URL.
     */
    brokersUrl?: string;
    /**
     * Kafka consumer group name.
     */
    consumerGroupName?: string;
    /**
     * Initial Kafka consumer offset.
     *
     * Initial Kinesis shard iterator type.
     */
    consumerOffsets?: InitialConsumerOffsets;
    /**
     * Max allowed wait time.
     *
     * Poll interval in seconds.
     */
    poolTimeout?: number;
    /**
     * SASL Configuration details.
     */
    saslConfig?: SASLClientConfig;
    /**
     * Kafka security protocol config.
     */
    securityProtocol?: KafkaSecurityProtocol;
    /**
     * Max allowed inactivity time.
     *
     * Max inactivity timeout in seconds.
     */
    sessionTimeout?: number;
    /**
     * SSL Configuration details.
     */
    sslConfig?: Config;
    /**
     * Topic from where OpenLineage events will be pulled.
     */
    topicName?: string;
    /**
     * AWS credentials configuration.
     */
    awsConfig?: AWSCredentials;
    /**
     * Kinesis Data Stream name.
     */
    streamName?: string;
}

/**
 * Initial Kafka consumer offset.
 *
 * Initial Kinesis shard iterator type.
 */
export enum InitialConsumerOffsets {
    Earliest = "earliest",
    InitialConsumerOffsetsLATEST = "LATEST",
    Latest = "latest",
    TrimHorizon = "TRIM_HORIZON",
}

/**
 * SASL Configuration details.
 *
 * SASL client configuration.
 */
export interface SASLClientConfig {
    /**
     * SASL security mechanism
     */
    saslMechanism?: SaslMechanismType;
    /**
     * The SASL authentication password.
     */
    saslPassword?: string;
    /**
     * The SASL authentication username.
     */
    saslUsername?: string;
}

/**
 * SASL security mechanism
 *
 * SASL Mechanism consumer config property
 */
export enum SaslMechanismType {
    Gssapi = "GSSAPI",
    Oauthbearer = "OAUTHBEARER",
    Plain = "PLAIN",
    ScramSHA256 = "SCRAM-SHA-256",
    ScramSHA512 = "SCRAM-SHA-512",
}

/**
 * Kafka security protocol config.
 */
export enum KafkaSecurityProtocol {
    Plaintext = "PLAINTEXT",
    SSL = "SSL",
    SaslPlaintext = "SASL_PLAINTEXT",
    SaslSSL = "SASL_SSL",
}

/**
 * SSL Configuration details.
 *
 * Client SSL configuration
 *
 * SSL/TLS certificate configuration for client authentication. Provide CA certificate,
 * client certificate, and private key for mutual TLS authentication.
 *
 * SSL Configuration for Prefect API connection.
 *
 * SSL Configuration details for DB2 connection. Provide CA certificate for server
 * validation, and optionally client certificate and key for mutual TLS authentication.
 *
 * SSL Configuration details. Provide the CA certificate to validate the Informix server
 * certificate. Paste the PEM content directly or upload the certificate file.
 *
 * SSL Configuration for OpenMetadata Server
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
 * Cloud provider where Snowplow is deployed
 */
export enum CloudProvider {
    Aws = "AWS",
    Azure = "Azure",
    Gcp = "GCP",
}

/**
 * Azure Cloud Credentials
 *
 * Azure Credentials
 *
 * Available sources to fetch metadata.
 *
 * Available sources to fetch files.
 *
 * Local config source where no extra information needs to be sent.
 *
 * Azure Datalake Storage will ingest files in container
 *
 * DataLake GCS storage will ingest metadata of files
 *
 * DataLake S3 bucket will ingest metadata of files in bucket
 */
export interface DataLakeConfigurationSource {
    /**
     * Account Name of your storage account
     */
    accountName?: string;
    /**
     * Your Service Principal App ID (Client ID)
     */
    clientId?: string;
    /**
     * Your Service Principal Password (Client Secret)
     */
    clientSecret?: string;
    /**
     * Scopes to get access token, for e.g. api://6dfX33ab-XXXX-49df-XXXX-3459eX817d3e/.default
     */
    scopes?: string;
    /**
     * Tenant ID of your Azure Subscription
     */
    tenantId?: string;
    /**
     * Key Vault Name
     */
    vaultName?:      string;
    securityConfig?: Credentials;
}

/**
 * Azure Cloud Credentials
 *
 * Azure Credentials
 *
 * Available sources to fetch metadata.
 *
 * GCP credentials configuration.
 *
 * GCP credentials configs.
 *
 * GCP credentials to use. If not provided, Application Default Credentials will be used.
 *
 * GCP Credentials
 *
 * AWS credentials for generating MWAA CLI token.
 *
 * AWS credentials configs.
 *
 * AWS credentials configuration.
 */
export interface Credentials {
    /**
     * Account Name of your storage account
     */
    accountName?: string;
    /**
     * Your Service Principal App ID (Client ID)
     */
    clientId?: string;
    /**
     * Your Service Principal Password (Client Secret)
     */
    clientSecret?: string;
    /**
     * Scopes to get access token, for e.g. api://6dfX33ab-XXXX-49df-XXXX-3459eX817d3e/.default
     */
    scopes?: string;
    /**
     * Tenant ID of your Azure Subscription
     */
    tenantId?: string;
    /**
     * Key Vault Name
     */
    vaultName?: string;
    /**
     * We support two ways of authenticating to GCP i.e via GCP Credentials Values or GCP
     * Credentials Path
     */
    gcpConfig?: GCPCredentialsConfiguration;
    /**
     * we enable the authenticated service account to impersonate another service account
     */
    gcpImpersonateServiceAccount?: GCPImpersonateServiceAccountValues;
    /**
     * The Amazon Resource Name (ARN) of the role to assume. Required Field in case of Assume
     * Role
     */
    assumeRoleArn?: string;
    /**
     * An identifier for the assumed role session. Use the role session name to uniquely
     * identify a session when the same role is assumed by different principals or for different
     * reasons. Required Field in case of Assume Role
     */
    assumeRoleSessionName?: string;
    /**
     * The Amazon Resource Name (ARN) of the role to assume. Optional Field in case of Assume
     * Role
     */
    assumeRoleSourceIdentity?: string;
    /**
     * AWS Access key ID.
     */
    awsAccessKeyId?: string;
    /**
     * AWS Region
     */
    awsRegion?: string;
    /**
     * AWS Secret Access Key.
     */
    awsSecretAccessKey?: string;
    /**
     * AWS Session Token.
     */
    awsSessionToken?: string;
    /**
     * Enable AWS IAM authentication. When enabled, uses the default credential provider chain
     * (environment variables, instance profile, etc.). Defaults to false for backward
     * compatibility.
     */
    enabled?: boolean;
    /**
     * EndPoint URL for the AWS
     */
    endPointURL?: string;
    /**
     * The name of a profile to use with the boto session.
     */
    profileName?: string;
}

/**
 * Choose between database connection or REST API connection to fetch metadata from
 * Airflow.
 *
 * Airflow REST API Connection Config for connecting via REST API.
 *
 * Lineage Backend Connection Config
 *
 * Mysql Database Connection Config
 *
 * Postgres Database Connection Config
 *
 * SQLite Database Connection Config
 *
 * Matillion Auth Configuration
 *
 * Matillion ETL Auth Config.
 *
 * Matillion Data Productivity Cloud Auth Config.
 *
 * Choose between local file system path (object) or S3 bucket location (object) for Access
 * database files.
 *
 * Local filesystem path to a single Access database file or a directory containing Access
 * files.
 *
 * S3 Connection.
 *
 * Choose between Database connection or HDB User Store connection.
 *
 * Sap Hana Database SQL Connection Config
 *
 * Sap Hana Database HDB User Store Connection Config
 *
 * Choose between mysql and postgres connection for alation database
 */
export interface AlationDatabaseConnection {
    /**
     * Airflow REST API version.
     */
    apiVersion?: APIVersion;
    /**
     * Choose an authentication method: Basic Auth (username/password), Access Token, GCP
     * Service Account (for Cloud Composer), or AWS Credentials (for MWAA).
     */
    authConfig?: AuthenticationConfiguration;
    /**
     * Service Type
     */
    type?: S3Type;
    /**
     * Whether to verify SSL certificates when connecting to the Airflow API.
     */
    verifySSL?: boolean;
    /**
     * Regex exclude pipelines.
     */
    pipelineFilterPattern?: FilterPattern;
    /**
     * Choose Auth Config Type.
     */
    authType?:            AuthTypeClass;
    connectionArguments?: { [key: string]: any };
    connectionOptions?:   { [key: string]: string };
    /**
     * Regex to only include/exclude databases that matches the pattern.
     */
    databaseFilterPattern?: FilterPattern;
    /**
     * Optional name to give to the database in OpenMetadata. If left blank, we will use default
     * as the database name.
     */
    databaseName?: string;
    /**
     * Database Schema of the data source. This is optional parameter, if you would like to
     * restrict the metadata reading to a single schema. When left blank, OpenMetadata Ingestion
     * attempts to scan all the schemas.
     *
     * Database Schema of the data source. This is an optional parameter, if you would like to
     * restrict the metadata reading to a single schema. When left blank, OpenMetadata Ingestion
     * attempts to scan all the schemas.
     */
    databaseSchema?: string;
    /**
     * Host and port of the MySQL service. For GCP CloudSQL, use the instance connection name in
     * the format 'project_id:region:instance_name'.
     *
     * Host and port of the source service.
     *
     * Host and port of the SQLite service. Blank for in-memory database.
     *
     * Matillion Host
     *
     * Host and port of the Hana service.
     */
    hostPort?: string;
    /**
     * Table name to fetch the query history. When set, this overrides the default
     * 'mysql.general_log' (or 'mysql.slow_log' when 'useSlowLogs' is enabled). The custom table
     * must expose columns compatible with the selected log path.
     */
    queryHistoryTable?: string;
    /**
     * Regex to only include/exclude schemas that matches the pattern.
     */
    schemaFilterPattern?: FilterPattern;
    /**
     * SQLAlchemy driver scheme options.
     */
    scheme?: ConnectionScheme;
    /**
     * SSL Configuration details.
     */
    sslConfig?: Config;
    /**
     * Regex to only include/exclude stored procedures that matches the pattern.
     */
    storedProcedureFilterPattern?: FilterPattern;
    supportsDataDiff?:             boolean;
    supportsDBTExtraction?:        boolean;
    supportsLineageExtraction?:    boolean;
    supportsMetadataExtraction?:   boolean;
    supportsProfiler?:             boolean;
    supportsQueryComment?:         boolean;
    supportsUsageExtraction?:      boolean;
    /**
     * Regex to only include/exclude tables that matches the pattern.
     */
    tableFilterPattern?: FilterPattern;
    /**
     * Username to connect to MySQL. This user should have privileges to read all the metadata
     * in Mysql.
     *
     * Username to connect to Postgres. This user should have privileges to read all the
     * metadata in Postgres.
     *
     * Username to connect to SQLite. Blank for in-memory database.
     *
     * Username to connect to the Matillion. This user should have privileges to read all the
     * metadata in Matillion.
     *
     * Username to connect to Hana. This user should have privileges to read all the metadata.
     */
    username?: string;
    /**
     * Use slow logs to extract lineage.
     */
    useSlowLogs?: boolean;
    /**
     * Custom OpenMetadata Classification name for Postgres policy tags.
     */
    classificationName?: string;
    /**
     * Initial database to connect to. Metadata reading is restricted to this database unless
     * Ingest All Databases is enabled, in which case this database is used as the entry point
     * to discover and scan all databases.
     *
     * Database of the data source. This is optional parameter, if you would like to restrict
     * the metadata reading to a single database. When left blank, OpenMetadata Ingestion
     * attempts to scan all the databases.
     *
     * Database of the data source.
     */
    database?: string;
    /**
     * Ingest data from all databases in Postgres. You can use databaseFilterPattern on top of
     * this.
     */
    ingestAllDatabases?: boolean;
    /**
     * Fully qualified name of the view or table to use for query logs. If not provided,
     * defaults to pg_stat_statements. Use this to configure a custom view (e.g.,
     * my_schema.custom_pg_stat_statements) when direct access to pg_stat_statements is
     * restricted.
     */
    queryStatementSource?:           string;
    sslMode?:                        SSLMode;
    supportsAutoPartitionDetection?: boolean;
    supportsDatabase?:               boolean;
    /**
     * How to run the SQLite database. :memory: by default.
     */
    databaseMode?: string;
    /**
     * Password to connect to SQLite. Blank for in-memory database.
     *
     * Password to connect to the Matillion.
     *
     * Password to connect to Hana.
     */
    password?:                      string;
    supportsViewLineageExtraction?: boolean;
    /**
     * OAuth2 Client ID for Matillion DPC authentication.
     */
    clientId?: string;
    /**
     * OAuth2 Client Secret for Matillion DPC authentication.
     */
    clientSecret?: string;
    /**
     * Personal Access Token for Matillion DPC. Alternative to OAuth2 Client Credentials.
     */
    personalAccessToken?: string;
    /**
     * Matillion DPC region. Determines the API base URL.
     */
    region?: Region;
    /**
     * Absolute path to the .accdb or .mdb file, or a directory. Supports ~ expansion (e.g.
     * ~/data/sales.accdb). All .accdb and .mdb files found recursively in a directory will be
     * ingested.
     */
    localFilePath?: string;
    awsConfig?:     AWSCredentials;
    /**
     * Bucket Names of the data source.
     */
    bucketNames?: string[];
    /**
     * Console EndPoint URL for S3-compatible services
     */
    consoleEndpointURL?: string;
    /**
     * Regex to only fetch containers that matches the pattern.
     */
    containerFilterPattern?: FilterPattern;
    /**
     * HDB Store User Key generated from the command `hdbuserstore SET <KEY> <host:port>
     * <USERNAME> <PASSWORD>`
     */
    userKey?: string;
}

/**
 * Airflow REST API version.
 *
 * Airflow REST API version. Use v1 for Airflow 2.x and v2 for Airflow 3.x. Auto will detect
 * the version automatically.
 */
export enum APIVersion {
    Auto = "auto",
    V1 = "v1",
    V2 = "v2",
}

/**
 * Choose an authentication method: Basic Auth (username/password), Access Token, GCP
 * Service Account (for Cloud Composer), or AWS Credentials (for MWAA).
 *
 * Username and password for Airflow API authentication.
 *
 * Static access token for Airflow API authentication.
 *
 * GCP credentials for Google Cloud Composer. Supports service account values, credentials
 * path, workload identity (external account), and ADC. Tokens are auto-refreshed at
 * runtime.
 *
 * AWS MWAA (Managed Workflows for Apache Airflow) authentication configuration.
 */
export interface AuthenticationConfiguration {
    /**
     * Password for basic authentication to the Airflow API.
     */
    password?: string;
    /**
     * Username for basic authentication to the Airflow API.
     */
    username?: string;
    /**
     * Static access token for Airflow API authentication.
     */
    token?: string;
    /**
     * GCP credentials configuration.
     */
    credentials?: GcpConfigClass;
    /**
     * MWAA credentials and environment configuration.
     */
    mwaaConfig?: MWAAConfiguration;
}

/**
 * MWAA credentials and environment configuration.
 */
export interface MWAAConfiguration {
    /**
     * AWS credentials for generating MWAA CLI token.
     */
    awsConfig: AWSCredentials;
    /**
     * The name of your MWAA environment.
     */
    mwaaEnvironmentName: string;
}

/**
 * Choose Auth Config Type.
 *
 * Common Database Connection Config
 *
 * IAM Auth Database Connection Config
 *
 * Azure Database Connection Config
 *
 * GCP CloudSQL Database Connection Config. Uses the Google Cloud SQL Python Connector.
 */
export interface AuthTypeClass {
    /**
     * Password to connect to source.
     *
     * Database user password. Leave empty if using IAM database authentication.
     */
    password?:    string;
    awsConfig?:   AWSCredentials;
    azureConfig?: AzureCredentials;
    /**
     * Use GCP IAM for database authentication instead of a password.
     */
    enableIamAuth?: boolean;
    /**
     * GCP credentials to use. If not provided, Application Default Credentials will be used.
     */
    gcpConfig?: GcpConfigClass;
}

/**
 * Regex exclude pipelines.
 *
 * Regex to only fetch entities that matches the pattern.
 *
 * Regex to only include/exclude databases that matches the pattern.
 *
 * Regex to only include/exclude schemas that matches the pattern.
 *
 * Regex to only include/exclude stored procedures that matches the pattern.
 *
 * Regex to only include/exclude tables that matches the pattern.
 *
 * Regex to only fetch containers that matches the pattern.
 *
 * Regex to filter MuleSoft applications by name.
 *
 * Regex to only include/exclude pipelines that matches the pattern.
 *
 * Regex to only include/exclude Process Chains that match the pattern.
 *
 * Regex exclude or include pipelines that match the pattern.
 *
 * Regex to only include/exclude modules that matches the pattern.
 *
 * Regex to only include or exclude environments by name.
 *
 * Regex to include or exclude datasets by HDFS path.
 *
 * Regex to only include or exclude matching databases.
 *
 * Regex to only include or exclude matching schemas.
 *
 * Regex to only include or exclude matching tables.
 *
 * Regex to include or exclude Databend catalogs. Only the `default` catalog is currently
 * ingested.
 *
 * Regex to include or exclude Databend databases.
 *
 * Regex to include or exclude tables and views.
 *
 * Regex to only include/exclude schemas that matches the pattern. System schemas
 * (information_schema, _statistics_, sys) are excluded by default.
 *
 * Regex to include/exclude FHIR resource categories
 *
 * Regex to include/exclude FHIR resource types
 *
 * Regex to only include/exclude namespaces (sources/spaces) that match the pattern. In
 * Dremio Cloud, namespaces are mapped as databases.
 *
 * Regex to only include/exclude folders that match the pattern. In Dremio Cloud, folders
 * are mapped as schemas.
 *
 * Regex to only include/exclude tables that match the pattern.
 *
 * Regex to only include/exclude dictionaries (tables) that matches the pattern.
 *
 * Regex to only include/exclude IOMETE databases (e.g. 'default', 'finance_db') that match
 * the pattern. In IOMETE, a database corresponds to an OpenMetadata schema.
 *
 * Regex to only include/exclude InfoAreas that match the pattern.
 *
 * Regex to only include/exclude InfoProviders (ADSOs, CompositeProviders) that match the
 * pattern.
 *
 * Regex to only include/exclude node and relationship properties (columns) that match the
 * pattern, e.g. properties written back by graph algorithms.
 *
 * Regex to include or exclude namespaces.
 *
 * Regex to include or exclude tables.
 *
 * Regex to only include/exclude domains that match the pattern.
 *
 * Regex to only include/exclude glossaries that match the pattern.
 *
 * Regex to include or exclude Ranger services (repositories) by name.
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
 * Matillion DPC region. Determines the API base URL.
 */
export enum Region {
    Eu1 = "eu1",
    Us1 = "us1",
}

/**
 * SQLAlchemy driver scheme options.
 */
export enum ConnectionScheme {
    MysqlPymysql = "mysql+pymysql",
    PgspiderPsycopg2 = "pgspider+psycopg2",
    PostgresqlPsycopg2 = "postgresql+psycopg2",
    SqlitePysqlite = "sqlite+pysqlite",
}

/**
 * SSL Mode to connect to database.
 *
 * SSL Mode to connect to Informix. Use 'disable' for no SSL, 'require' for encrypted SSL
 * without certificate verification, or 'verify-ca' to validate the server certificate
 * against the provided CA certificate.
 */
export enum SSLMode {
    Allow = "allow",
    Disable = "disable",
    Prefer = "prefer",
    Require = "require",
    VerifyCA = "verify-ca",
    VerifyFull = "verify-full",
}

/**
 * Service Type
 *
 * Service type.
 *
 * S3 service type
 */
export enum S3Type {
    Backend = "Backend",
    MatillionDPC = "MatillionDPC",
    MatillionETL = "MatillionETL",
    Mysql = "Mysql",
    Postgres = "Postgres",
    RESTAPI = "RestAPI",
    S3 = "S3",
    SQLite = "SQLite",
}

/**
 * Azure Cloud Credentials
 *
 * Azure Credentials
 *
 * Available sources to fetch metadata.
 *
 * GCP credentials configuration.
 *
 * GCP credentials configs.
 *
 * GCP credentials to use. If not provided, Application Default Credentials will be used.
 *
 * GCP Credentials
 */
export interface AirflowConnectionCredentials {
    /**
     * Account Name of your storage account
     */
    accountName?: string;
    /**
     * Your Service Principal App ID (Client ID)
     */
    clientId?: string;
    /**
     * Your Service Principal Password (Client Secret)
     */
    clientSecret?: string;
    /**
     * Scopes to get access token, for e.g. api://6dfX33ab-XXXX-49df-XXXX-3459eX817d3e/.default
     */
    scopes?: string;
    /**
     * Tenant ID of your Azure Subscription
     */
    tenantId?: string;
    /**
     * Key Vault Name
     */
    vaultName?: string;
    /**
     * We support two ways of authenticating to GCP i.e via GCP Credentials Values or GCP
     * Credentials Path
     */
    gcpConfig?: GCPCredentialsConfiguration;
    /**
     * we enable the authenticated service account to impersonate another service account
     */
    gcpImpersonateServiceAccount?: GCPImpersonateServiceAccountValues;
}

/**
 * Underlying database connection
 *
 * Mssql Database Connection Config
 *
 * Optional. Underlying SSISDB connection. When omitted, the connector runs in file-only
 * mode and run history is not extracted.
 */
export interface DatabaseConnectionClass {
    connectionArguments?: { [key: string]: any };
    connectionOptions?:   { [key: string]: string };
    /**
     * Initial database to connect to. Metadata reading is restricted to this database unless
     * Ingest All Databases is enabled, in which case this database is used as the entry point
     * to discover and scan all databases.
     */
    database: string;
    /**
     * Regex to only include/exclude databases that matches the pattern.
     */
    databaseFilterPattern?: FilterPattern;
    /**
     * ODBC driver version in case of pyodbc connection.
     */
    driver?: string;
    /**
     * Request SSL/TLS encryption for the MSSQL connection. Honoured directly by mssql+pyodbc.
     * mssql+pytds encrypts only when a CA certificate is supplied in SSL Configuration, and
     * logs a warning otherwise. mssql+pymssql takes no TLS settings at all - encryption is
     * decided by FreeTDS configuration.
     */
    encrypt?: boolean;
    /**
     * Host and port of the MSSQL service.
     */
    hostPort?: string;
    /**
     * Discover SQL Server synonyms and record them as alternate names (aliases) on the table
     * they resolve to. Also enables alias resolution when building lineage.
     */
    includeSynonyms?: boolean;
    /**
     * Ingest data from all databases in Mssql. You can use databaseFilterPattern on top of this.
     */
    ingestAllDatabases?: boolean;
    /**
     * Password to connect to MSSQL.
     */
    password?: string;
    /**
     * Table or view to read lineage and usage query history from, instead of Query Store or the
     * plan-cache DMVs. It must expose the columns database_name, query_text, start_time,
     * end_time, duration, schema_name, query_type, user_name and aborted.
     */
    queryHistoryTable?: string;
    /**
     * Regex to only include/exclude schemas that matches the pattern.
     */
    schemaFilterPattern?: FilterPattern;
    /**
     * SQLAlchemy driver scheme options.
     */
    scheme?: MssqlScheme;
    /**
     * SSL/TLS certificate configuration for client authentication. Provide CA certificate,
     * client certificate, and private key for mutual TLS authentication.
     */
    sslConfig?: Config;
    /**
     * Regex to only include/exclude stored procedures that matches the pattern.
     */
    storedProcedureFilterPattern?: FilterPattern;
    supportsDatabase?:             boolean;
    supportsDataDiff?:             boolean;
    supportsDBTExtraction?:        boolean;
    supportsLineageExtraction?:    boolean;
    supportsMetadataExtraction?:   boolean;
    supportsProfiler?:             boolean;
    supportsQueryComment?:         boolean;
    supportsUsageExtraction?:      boolean;
    /**
     * Regex to only include/exclude tables that matches the pattern.
     */
    tableFilterPattern?: FilterPattern;
    /**
     * Trust the server certificate without validation. Set to false in production to validate
     * server certificates against the certificate authority. On mssql+pytds the certificate
     * chain is always validated against the supplied CA certificate and only the host name
     * check is dropped.
     */
    trustServerCertificate?: boolean;
    /**
     * Service Type
     */
    type?: MssqlType;
    /**
     * Username to connect to MSSQL. This user should have privileges to read all the metadata
     * in MsSQL.
     */
    username?: string;
}

/**
 * SQLAlchemy driver scheme options.
 */
export enum MssqlScheme {
    MssqlPymssql = "mssql+pymssql",
    MssqlPyodbc = "mssql+pyodbc",
    MssqlPytds = "mssql+pytds",
}

/**
 * Service Type
 *
 * Service type.
 */
export enum MssqlType {
    Mssql = "Mssql",
}

/**
 * Snowplow deployment type (BDP for managed or Community for self-hosted)
 *
 * Snowplow deployment type
 */
export enum SnowplowDeployment {
    Bdp = "BDP",
    Community = "Community",
}

/**
 * Where the DI DSL is read from: the Flare 4 API (default) or a mounted volume.
 *
 * Read the deployed DI DSL pipelines of one Flare 4 environment through the Flare portal
 * and DIEnvService APIs.
 *
 * Read DSL files from a volume mounted at the same path on every ingestion runner.
 *
 * Where the BSL is read from: a mounted volume (default) or the BSL API once it is
 * available.
 *
 * Read BSLs from the BSL Designer online. Each selected top-level BSL, with its sub-BSLs,
 * is one module; its latest version is read on every run.
 */
export interface SlSource {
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
    environment?: string;
    /**
     * Name of the selected Flare environment.
     */
    environmentName?: string;
    /**
     * Flare portal password.
     *
     * BSL Designer password.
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
    portalUrl?: string;
    sourceType: SourceType;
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
     *
     * BSL Designer user (email).
     */
    username?: string;
    /**
     * Verify the TLS certificates of the Flare endpoints.
     */
    verifySSL?: boolean | VerifySSL;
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
    rootPath?: string;
    /**
     * Paths relative to Root Path. Liga-DI: DSL files or folders; Liga-BSL: module subfolders.
     * Empty selects everything under Root Path.
     */
    selections?: string[];
    /**
     * Names of the top-level BSLs to ingest, as picked from the list. Empty ingests every
     * top-level BSL.
     */
    bsls?: string[];
    /**
     * Base URL of the BSL Designer, e.g. https://host:3955. Its API is served under /api.
     */
    hostPort?:  string;
    sslConfig?: Config;
}

/**
 * Flare 4 API source type.
 *
 * Mounted volume source type.
 *
 * BSL Designer source type.
 */
export enum SourceType {
    BslAPI = "BslApi",
    Flare = "Flare",
    Volume = "Volume",
}

/**
 * Client SSL verification. Make sure to configure the SSLConfig if enabled.
 *
 * Client SSL verification.
 *
 * Flag to verify SSL Certificate for OpenMetadata Server.
 */
export enum VerifySSL {
    Ignore = "ignore",
    NoSSL = "no-ssl",
    Validate = "validate",
}

/**
 * Configuration for Sink Component in the OpenMetadata Ingestion Framework.
 */
export interface ElasticsSearch {
    config?: { [key: string]: any };
    /**
     * Type of sink component ex: metadata
     */
    type: string;
}

/**
 * FHIR specification version (R4, STU3, DSTU2)
 */
export enum FHIRVersion {
    Dstu2 = "DSTU2",
    R4 = "R4",
    Stu3 = "STU3",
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
 * Specifies the logon authentication method. Possible values are TD2 (the default), JWT,
 * LDAP, KRB5 for Kerberos, or TDNEGO
 */
export enum Logmech {
    Custom = "CUSTOM",
    Jwt = "JWT",
    Krb5 = "KRB5",
    LDAP = "LDAP",
    Td2 = "TD2",
    Tdnego = "TDNEGO",
}

/**
 * Hive Metastore Connection Details
 *
 * Postgres Database Connection Config
 *
 * Mysql Database Connection Config
 */
export interface HiveMetastoreConnectionDetails {
    /**
     * Choose Auth Config Type.
     */
    authType?: AuthTypeClass;
    /**
     * Custom OpenMetadata Classification name for Postgres policy tags.
     */
    classificationName?:  string;
    connectionArguments?: { [key: string]: any };
    connectionOptions?:   { [key: string]: string };
    /**
     * Initial database to connect to. Metadata reading is restricted to this database unless
     * Ingest All Databases is enabled, in which case this database is used as the entry point
     * to discover and scan all databases.
     */
    database?: string;
    /**
     * Regex to only include/exclude databases that matches the pattern.
     */
    databaseFilterPattern?: FilterPattern;
    /**
     * Host and port of the source service.
     *
     * Host and port of the MySQL service. For GCP CloudSQL, use the instance connection name in
     * the format 'project_id:region:instance_name'.
     */
    hostPort?: string;
    /**
     * Ingest data from all databases in Postgres. You can use databaseFilterPattern on top of
     * this.
     */
    ingestAllDatabases?: boolean;
    /**
     * Fully qualified name of the view or table to use for query logs. If not provided,
     * defaults to pg_stat_statements. Use this to configure a custom view (e.g.,
     * my_schema.custom_pg_stat_statements) when direct access to pg_stat_statements is
     * restricted.
     */
    queryStatementSource?: string;
    /**
     * Regex to only include/exclude schemas that matches the pattern.
     */
    schemaFilterPattern?: FilterPattern;
    /**
     * SQLAlchemy driver scheme options.
     */
    scheme?: HiveMetastoreConnectionDetailsScheme;
    /**
     * SSL Configuration details.
     */
    sslConfig?: Config;
    sslMode?:   SSLMode;
    /**
     * Regex to only include/exclude stored procedures that matches the pattern.
     */
    storedProcedureFilterPattern?:   FilterPattern;
    supportsAutoPartitionDetection?: boolean;
    supportsDatabase?:               boolean;
    supportsDataDiff?:               boolean;
    supportsDBTExtraction?:          boolean;
    supportsLineageExtraction?:      boolean;
    supportsMetadataExtraction?:     boolean;
    supportsProfiler?:               boolean;
    supportsQueryComment?:           boolean;
    supportsUsageExtraction?:        boolean;
    /**
     * Regex to only include/exclude tables that matches the pattern.
     */
    tableFilterPattern?: FilterPattern;
    /**
     * Service Type
     */
    type?: HiveMetastoreConnectionDetailsType;
    /**
     * Username to connect to Postgres. This user should have privileges to read all the
     * metadata in Postgres.
     *
     * Username to connect to MySQL. This user should have privileges to read all the metadata
     * in Mysql.
     */
    username?: string;
    /**
     * Optional name to give to the database in OpenMetadata. If left blank, we will use default
     * as the database name.
     */
    databaseName?: string;
    /**
     * Database Schema of the data source. This is optional parameter, if you would like to
     * restrict the metadata reading to a single schema. When left blank, OpenMetadata Ingestion
     * attempts to scan all the schemas.
     */
    databaseSchema?: string;
    /**
     * Table name to fetch the query history. When set, this overrides the default
     * 'mysql.general_log' (or 'mysql.slow_log' when 'useSlowLogs' is enabled). The custom table
     * must expose columns compatible with the selected log path.
     */
    queryHistoryTable?: string;
    /**
     * Use slow logs to extract lineage.
     */
    useSlowLogs?: boolean;
}

/**
 * SQLAlchemy driver scheme options.
 */
export enum HiveMetastoreConnectionDetailsScheme {
    MysqlPymysql = "mysql+pymysql",
    PgspiderPsycopg2 = "pgspider+psycopg2",
    PostgresqlPsycopg2 = "postgresql+psycopg2",
}

/**
 * Service Type
 *
 * Service type.
 */
export enum HiveMetastoreConnectionDetailsType {
    Mysql = "Mysql",
    Postgres = "Postgres",
}

/**
 * perModule analyses every folder that holds DSL files on its own; singleUnit analyses all
 * selected files together.
 *
 * How the selected BSL folders are analysed.
 */
export enum ModuleMode {
    PerModule = "perModule",
    SingleUnit = "singleUnit",
}

/**
 * We support username/password or client certificate authentication
 *
 * Configuration for connecting to Nifi Basic Auth.
 *
 * Configuration for connecting to Nifi Client Certificate Auth.
 */
export interface NifiCredentialsConfiguration {
    /**
     * Nifi password to authenticate to the API.
     */
    password?: string;
    /**
     * Nifi user to authenticate to the API.
     */
    username?: string;
    /**
     * Boolean marking if we need to verify the SSL certs for Nifi. False by default.
     */
    verifySSL?: boolean;
    /**
     * Path to the root CA certificate
     */
    certificateAuthorityPath?: string;
    /**
     * Path to the client certificate
     */
    clientCertificatePath?: string;
    /**
     * Path to the client key
     */
    clientkeyPath?: string;
}

/**
 * Connect with oracle by either passing service name or database schema name.
 */
export interface OracleConnectionType {
    /**
     * databaseSchema of the data source. This is optional parameter, if you would like to
     * restrict the metadata reading to a single databaseSchema. When left blank, OpenMetadata
     * Ingestion attempts to scan all the databaseSchema.
     */
    databaseSchema?: string;
    /**
     * The Oracle Service name is the TNS alias that you give when you remotely connect to your
     * database.
     */
    oracleServiceName?: string;
    /**
     * Pass the full constructed TNS string, e.g.,
     * (DESCRIPTION=(ADDRESS_LIST=(ADDRESS=(PROTOCOL=TCP)(HOST=myhost)(PORT=1530)))(CONNECT_DATA=(SID=MYSERVICENAME))).
     */
    oracleTNSConnection?: string;
    [property: string]: any;
}

/**
 * S3 Connection.
 *
 * ADLS Connection.
 */
export interface S3ConnectionClass {
    awsConfig?: AWSCredentials;
    /**
     * Bucket Names of the data source.
     */
    bucketNames?:         string[];
    connectionArguments?: { [key: string]: any };
    connectionOptions?:   { [key: string]: string };
    /**
     * Console EndPoint URL for S3-compatible services
     */
    consoleEndpointURL?: string;
    /**
     * Regex to only fetch containers that matches the pattern.
     */
    containerFilterPattern?:     FilterPattern;
    supportsMetadataExtraction?: boolean;
    supportsProfiler?:           boolean;
    /**
     * Service Type
     */
    type?: S3ConnectionType;
    /**
     * Container Name of the data source.
     */
    containerName?: string;
    /**
     * Azure Credentials
     */
    credentials?: AzureCredentials;
}

/**
 * Service Type
 *
 * S3 service type
 *
 * ADLS service type
 */
export enum S3ConnectionType {
    Adls = "ADLS",
    S3 = "S3",
}

/**
 * Policy agent configuration for access control extraction.
 */
export interface PolicyAgentConfig {
    /**
     * Enable policy agent extraction.
     */
    enabled?: boolean;
    /**
     * Supports column-level access policy extraction.
     */
    supportsColumnAccess?: boolean;
    /**
     * Supports full access policy extraction.
     */
    supportsFullAccess?: boolean;
    /**
     * Supports masked access policy extraction.
     */
    supportsMaskedAccess?: boolean;
}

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

/**
 * This schema publisher run modes.
 */
export enum RunMode {
    Batch = "batch",
    Stream = "stream",
}

/**
 * SQLAlchemy driver scheme options.
 *
 * Mongo connection scheme options.
 *
 * Couchbase driver scheme options.
 *
 * Neo4j driver URI scheme. Use `neo4j+s` for Neo4j Aura.
 *
 * Neo4j driver URI scheme. `+s` encrypts with full certificate validation; `+ssc` encrypts
 * and accepts self-signed certificates.
 */
export enum AirflowConnectionScheme {
    AwsathenaREST = "awsathena+rest",
    Bigquery = "bigquery",
    Bolt = "bolt",
    BoltS = "bolt+s",
    BoltSsc = "bolt+ssc",
    ClickhouseHTTP = "clickhouse+http",
    ClickhouseNative = "clickhouse+native",
    Clickzetta = "clickzetta",
    CockroachdbPsycopg2 = "cockroachdb+psycopg2",
    Couchbase = "couchbase",
    Databend = "databend",
    Databricks = "databricks",
    Db2IBMDB = "db2+ibm_db",
    Doris = "doris",
    Druid = "druid",
    DruidHTTP = "druid+http",
    DruidHTTPS = "druid+https",
    ExaWebsocket = "exa+websocket",
    Hana = "hana",
    Hive = "hive",
    HiveHTTP = "hive+http",
    HiveHTTPS = "hive+https",
    Ibmi = "ibmi",
    Impala = "impala",
    Impala4 = "impala4",
    Informix = "informix",
    Mongodb = "mongodb",
    MongodbSrv = "mongodb+srv",
    MssqlPymssql = "mssql+pymssql",
    MssqlPyodbc = "mssql+pyodbc",
    MssqlPytds = "mssql+pytds",
    MysqlPymysql = "mysql+pymysql",
    Neo4J = "neo4j",
    Neo4JS = "neo4j+s",
    Neo4JSsc = "neo4j+ssc",
    OracleCxOracle = "oracle+cx_oracle",
    OracleOracledb = "oracle+oracledb",
    PgspiderPsycopg2 = "pgspider+psycopg2",
    Pinot = "pinot",
    PinotHTTP = "pinot+http",
    PinotHTTPS = "pinot+https",
    PostgresqlPsycopg2 = "postgresql+psycopg2",
    Presto = "presto",
    RedshiftPsycopg2 = "redshift+psycopg2",
    Snowflake = "snowflake",
    SqlitePysqlite = "sqlite+pysqlite",
    Teradatasql = "teradatasql",
    Trino = "trino",
    VerticaVerticaPython = "vertica+vertica_python",
}

/**
 * Recreate Indexes with updated Language
 *
 * This schema defines the language options available for search index mappings.
 */
export enum SearchIndexMappingLanguage {
    En = "EN",
    Jp = "JP",
    Ko = "KO",
    Ru = "RU",
    Zh = "ZH",
}

/**
 * Secrets Manager Loader for the Pipeline Service Client.
 *
 * OpenMetadata Secrets Manager Client Loader. Lets the client know how the Secrets Manager
 * Credentials should be loaded from the environment.
 */
export enum SecretsManagerClientLoader {
    Airflow = "airflow",
    Env = "env",
    Noop = "noop",
}

/**
 * Secrets Manager Provider for OpenMetadata Server.
 *
 * OpenMetadata Secrets Manager Provider. Make sure to configure the same secrets manager
 * providers as the ones configured on the OpenMetadata server.
 *
 * Secrets Manager Provider to use for fetching secrets.
 */
export enum SecretsManagerProvider {
    Aws = "aws",
    AwsSsm = "aws-ssm",
    AzureKv = "azure-kv",
    DB = "db",
    Gcp = "gcp",
    InMemory = "in-memory",
    Kubernetes = "kubernetes",
    ManagedAws = "managed-aws",
    ManagedAwsSsm = "managed-aws-ssm",
    ManagedAzureKv = "managed-azure-kv",
}

/**
 * OpenMetadata Client security configuration.
 *
 * openMetadataJWTClientConfig security configs.
 */
export interface OpenMetadataJWTClientConfig {
    /**
     * OpenMetadata generated JWT token.
     */
    jwtToken: string;
}

/**
 * An OpenMetadata service whose assets Purview describes.
 */
export interface TargetService {
    /**
     * Only when Purview names this source differently from the service's connection, for
     * example through a private endpoint or an alias. Copy it from the start of one of its
     * assets' fully qualified names in Purview, for example myserver.database.windows.net.
     */
    purviewServer?: string;
    /**
     * Name of the OpenMetadata service.
     */
    service: string;
}

/**
 * Client SSL/TLS settings.
 */
export enum SSLTLSSettings {
    DisableTLS = "disable-tls",
    IgnoreCertificate = "ignore-certificate",
    ValidateCertificate = "validate-certificate",
}

/**
 * Specifies the transaction mode for the connection
 */
export enum TransactionMode {
    ANSI = "ANSI",
    Default = "DEFAULT",
    Tera = "TERA",
}

/**
 * Service Type
 *
 * Service type.
 *
 * Custom pipeline service type
 *
 * SAP BW/4HANA pipeline service type.
 *
 * S3 service type
 *
 * ADLS service type
 *
 * Gcs service type
 *
 * Custom storage service type
 *
 * service type
 *
 * Custom database service type
 *
 * Amundsen service type
 *
 * Metadata to Elastic Search type
 *
 * OpenMetadata service type
 *
 * Collibra service type
 */
export enum AirflowConnectionType {
    Adls = "ADLS",
    Airbyte = "Airbyte",
    Airflow = "Airflow",
    Alation = "Alation",
    AlationSink = "AlationSink",
    Amundsen = "Amundsen",
    Athena = "Athena",
    Atlas = "Atlas",
    AzureSQL = "AzureSQL",
    BigQuery = "BigQuery",
    BigTable = "BigTable",
    BurstIQ = "BurstIQ",
    Cassandra = "Cassandra",
    Clickhouse = "Clickhouse",
    Clickzetta = "Clickzetta",
    Cockroach = "Cockroach",
    Collibra = "Collibra",
    Couchbase = "Couchbase",
    CustomDatabase = "CustomDatabase",
    CustomPipeline = "CustomPipeline",
    CustomStorage = "CustomStorage",
    DBTCloud = "DBTCloud",
    Dagster = "Dagster",
    Data360 = "Data360",
    Data360Pipeline = "Data360Pipeline",
    DataFactory = "DataFactory",
    Databend = "Databend",
    Databricks = "Databricks",
    DatabricksPipeline = "DatabricksPipeline",
    Datalake = "Datalake",
    Db2 = "Db2",
    DomoDatabase = "DomoDatabase",
    DomoPipeline = "DomoPipeline",
    Doris = "Doris",
    Dremio = "Dremio",
    Druid = "Druid",
    DynamoDB = "DynamoDB",
    Epic = "Epic",
    Exasol = "Exasol",
    Fivetran = "Fivetran",
    Flink = "Flink",
    Gcs = "GCS",
    Glue = "Glue",
    GluePipeline = "GluePipeline",
    Greenplum = "Greenplum",
    Hive = "Hive",
    Impala = "Impala",
    Informix = "Informix",
    Iomete = "Iomete",
    KafkaConnect = "KafkaConnect",
    KinesisFirehose = "KinesisFirehose",
    LigaBSL = "LigaBSL",
    LigaDI = "LigaDI",
    LigaHBase = "LigaHBase",
    LigaHDFS = "LigaHDFS",
    LigaJupyterHub = "LigaJupyterHub",
    LigaRanger = "LigaRanger",
    MariaDB = "MariaDB",
    Matillion = "Matillion",
    MetadataES = "MetadataES",
    MicrosoftAccess = "MicrosoftAccess",
    MicrosoftFabric = "MicrosoftFabric",
    MicrosoftFabricPipeline = "MicrosoftFabricPipeline",
    MongoDB = "MongoDB",
    Mssql = "Mssql",
    Mulesoft = "Mulesoft",
    Mysql = "Mysql",
    Neo4J = "Neo4j",
    Nifi = "Nifi",
    OpenLineage = "OpenLineage",
    OpenMetadata = "OpenMetadata",
    Oracle = "Oracle",
    PinotDB = "PinotDB",
    Postgres = "Postgres",
    Prefect = "Prefect",
    Presto = "Presto",
    Purview = "Purview",
    QuestDB = "QuestDB",
    Redshift = "Redshift",
    S3 = "S3",
    SAS = "SAS",
    SQLite = "SQLite",
    Salesforce = "Salesforce",
    SapBw4Hana = "SapBw4Hana",
    SapBw4HanaPipeline = "SapBw4HanaPipeline",
    SapERP = "SapErp",
    SapHana = "SapHana",
    SapSuccessFactors = "SapSuccessFactors",
    ServiceNow = "ServiceNow",
    SingleStore = "SingleStore",
    Snowflake = "Snowflake",
    Snowplow = "Snowplow",
    Spark = "Spark",
    Spline = "Spline",
    Ssas = "SSAS",
    Ssis = "SSIS",
    StarRocks = "StarRocks",
    Stitch = "Stitch",
    Synapse = "Synapse",
    TableauPipeline = "TableauPipeline",
    Teradata = "Teradata",
    Timescale = "Timescale",
    Trino = "Trino",
    UnityCatalog = "UnityCatalog",
    Vertica = "Vertica",
    Wherescape = "Wherescape",
}

/**
 * Service category of the connection: Pipeline, Storage, Database or Metadata.
 *
 * This schema defines the service types entities which requires a connection.
 */
export enum ServiceType {
    API = "Api",
    Dashboard = "Dashboard",
    Database = "Database",
    Drive = "Drive",
    Llm = "LLM",
    MCP = "Mcp",
    Messaging = "Messaging",
    Metadata = "Metadata",
    MlModel = "MlModel",
    Pipeline = "Pipeline",
    Search = "Search",
    Security = "Security",
    Storage = "Storage",
}
