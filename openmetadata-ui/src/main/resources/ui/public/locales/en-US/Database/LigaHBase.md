# Liga-HBase
In this section, we provide guides and references to use the Liga-HBase connector.

Liga-HBase catalogs the HBase namespaces and tables of an Ambari-managed Hadoop cluster (LDP / ODP) from HBase's storage layout on HDFS, so no HBase REST or Thrift server is needed. Each namespace becomes a schema, each table a table with the row key and one column per column family, its region count and size in the description, and a `locationId` custom property. Column qualifiers are not stored in the layout and are not guessed.

## Requirements

- **Kerberos** (always on): a principal with a keytab mounted on the ingestion runner, or the runner's Kerberos ticket. See `docs/liga-ldp-kerberos.md`.
- Read access for the principal on the HBase root directory on HDFS (Ranger HDFS policy on `hbase.rootdir`). Nothing is written.
- The ingestion runner reaches Ambari and the NameNodes (WebHDFS).

## Connection Details

$$section
### Ambari $(id="ambari")
Ambari of the cluster, read-only. Fill the URL (and user), then click **Discover from Ambari** to fill the cluster name and NameNode URLs and the HBase root from it. At run time, the NameNodes and the HBase root directory are taken from it.
$$

$$section
### Ambari URL $(id="ambariUrl")
Ambari server, e.g. `https://ambari-host:8443`.
$$

$$section
### Cluster Name $(id="clusterName")
Ambari cluster name. Empty: the only cluster Ambari manages.
$$

$$section
### Username $(id="username")
Ambari user with read access (Cluster User role). Empty: log in to Ambari with the Kerberos ticket.
$$

$$section
### Password $(id="password")
Password of the Ambari user. Stored encrypted.
$$

$$section
### NameNode URLs $(id="namenodeUrls")
WebHDFS endpoints, e.g. `http://nn1:50070`. Empty: discovered from Ambari.
$$

$$section
### Kerberos $(id="kerberos")
The Kerberos login of the ingestion runner (always on).
$$

$$section
### Principal $(id="principal")
Kerberos principal of the ingestion account, e.g. `om_ingest@LDP.REALM`.
$$

$$section
### Keytab Path $(id="keytabPath")
Path of the principal's keytab on the ingestion runner (a mounted secret). Empty: use the runner's Kerberos ticket.
$$

$$section
### krb5.conf Path $(id="krb5ConfPath")
Path of `krb5.conf` on the ingestion runner. Defaults to `/etc/krb5.conf`.
$$

$$section
### HBase Root Directory $(id="hbaseRootDir")
`hbase.rootdir`, e.g. `/apps/hbase/data` (a full `hdfs://` URI works too). Empty: discovered from Ambari.
$$

$$section
### Database Name $(id="databaseName")
Name of the database the HBase namespaces are cataloged under. Defaults to `hbase`.
$$

$$section
### Include System Namespace $(id="includeSystemNamespace")
Also catalog the `hbase` system namespace (meta and namespace tables).
$$

$$section
### Timeout $(id="timeout")
HTTP timeout in seconds.
$$

$$section
### Verify SSL $(id="verifySSL")
`validate` checks the certificate against the CA certificate below, `ignore` skips the check (for a self-signed certificate), `no-ssl` uses the default certificate store.
$$

$$section
### SSL Config $(id="sslConfig")
CA certificate used when Verify SSL is `validate`.
$$

$$section
### Default Schema Filter Pattern $(id="schemaFilterPattern")
Regex to include or exclude namespaces.
$$

$$section
### Default Table Filter Pattern $(id="tableFilterPattern")
Regex to include or exclude tables.
$$
