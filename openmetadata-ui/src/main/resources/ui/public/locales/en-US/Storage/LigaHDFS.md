# Liga-HDFS
In this section, we provide guides and references to use the Liga-HDFS connector.

Liga-HDFS catalogs the datasets in HDFS folders of an Ambari-managed Hadoop cluster (LDP / ODP). Each selected folder becomes a container; under it, every dataset found - a folder with data files, or a partitioned folder (`key=value` sub-folders) - becomes a container with its format, size, file count, partition keys and, for Parquet / ORC, its columns read from one file's footer. The folders on the way to a dataset are containers too. Each container gets the `locationId` and `locationPath` custom properties; Liga-DI / Liga-BSL services whose storage service is this one reuse the containers by `locationPath` instead of creating their own.

The format is detected from the data, not the file name (Parquet stored as `.dat` is recognised).

## Requirements

- **Kerberos** (always on): a principal with a keytab mounted on the ingestion runner, or the runner's Kerberos ticket (Airflow Kerberos sidecar). See `docs/liga-ldp-kerberos.md`.
- Read access for the principal on the selected folders (Ranger HDFS policy or POSIX ACLs). Nothing is written to HDFS.
- The ingestion runner reaches Ambari and the NameNodes (WebHDFS).

## Connection Details

$$section
### Ambari $(id="ambari")
Ambari of the cluster, read-only. Fill the URL (and user), then click **Discover from Ambari** to fill the cluster name and NameNode URLs from it. At run time, the NameNodes (with HA), nameservice and WebHDFS authentication are taken from it.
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
WebHDFS endpoints, e.g. `http://nn1:50070`, or a Knox / HttpFS URL ending in `/webhdfs/v1`. Empty: discovered from Ambari.
$$

$$section
### Kerberos $(id="kerberos")
The Kerberos login of the ingestion runner.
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
### HDFS Folders $(id="hdfsRoots")
Folders to catalog, default `/user/ldprod/`. Click **Browse** to list a folder on the cluster, **Open** a sub-folder, **Preview** a dataset (format, columns and the first rows; nothing is stored) and **Select** the folders. Datasets are marked as such in the list.
$$

$$section
### Max Depth $(id="maxDepth")
How many folder levels under each HDFS folder are searched for datasets.
$$

$$section
### Read Schema $(id="readSchema")
Read the columns of Parquet / ORC datasets from one file's footer.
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
### Default Storage Container Filter Pattern $(id="containerFilterPattern")
Regex to include or exclude datasets by HDFS path, matched from the start of the path (e.g. `.*/tmp/.*`).
$$
