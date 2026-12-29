# Liga-Ranger
In this section, we provide guides and references to use the Liga-Ranger connector.

Liga-Ranger reads the Apache Ranger policies of an Ambari-managed Hadoop cluster (LDP / ODP) - read-only, nothing in Ranger is changed - and attaches them to the entities they cover in OpenMetadata:

| Ranger service | Matched to |
|---|---|
| `hive` (database / table / column) | tables of the **Hive Services** |
| `hdfs` (paths, recursive or not) | containers of the **HDFS Services** (Liga-HDFS) |
| `hbase` (table / column family) | tables of the **HBase Services** (Liga-HBase) |

On each entity it writes the custom properties `rangerPolicies` (the policies, their items and masks / row filters) and `rangerFindings` (sensitive `PII` columns without a masking policy, or no policy at all), and the tags `Ranger.Masked` (masked columns) and `Ranger.RowFiltered` (tables with a row filter). Descriptions, owners and other tags are never changed. OpenMetadata's own Policies and Roles control access to OpenMetadata, not to Hadoop, so nothing is translated into them.

Liga-Ranger is a metadata service, like Atlas: it enriches entities other services own. Run it after the Hive, Liga-HDFS and Liga-HBase agents.

## Requirements

- **Kerberos** (always on), see `docs/liga-ldp-kerberos.md`. The principal (or the Ranger user) needs the **Auditor** role in Ranger.
- The ingestion runner reaches Ranger Admin.

## Connection Details

$$section
### Ambari $(id="ambari")
Optional: Ambari of the cluster, only to fill the Ranger Admin URL. Fill the URL (and user), then click **Discover from Ambari**.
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
### Ranger Admin URL $(id="hostPort")
Ranger Admin, e.g. `http://ranger-host:6080` (Ambari: Ranger > Configs > `policymgr_external_url`).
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
### Username $(id="username")
Ranger user with the Auditor role, for a Ranger Admin without Kerberos (SPNEGO) login. Empty: log in with the Kerberos ticket.
$$

$$section
### Password $(id="password")
Password of the Ranger user. Stored encrypted.
$$

$$section
### Hive Services $(id="hiveServiceNames")
OpenMetadata database services holding the Hive tables that Ranger `hive` policies are matched to.
$$

$$section
### HDFS Services $(id="hdfsServiceNames")
OpenMetadata Liga-HDFS storage services whose containers Ranger `hdfs` path policies are matched to.
$$

$$section
### HBase Services $(id="hbaseServiceNames")
OpenMetadata Liga-HBase database services whose tables Ranger `hbase` policies are matched to.
$$

$$section
### Ranger Service Filter Pattern $(id="rangerServiceFilterPattern")
Regex to include or exclude Ranger services (repositories) by name.
$$

$$section
### Governance Checks $(id="governanceChecks")
Report sensitive columns (`PII.Sensitive`, `PersonalData.*` tags) without a masking policy, and entities no policy covers, in `rangerFindings` and the agent's warnings.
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
