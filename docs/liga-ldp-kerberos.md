# Liga Hadoop connectors — Kerberos on the ingestion runner

The Liga Hadoop connectors (Liga-HDFS, Liga-HBase, Liga-Ranger, Ambari discovery) always log in
with Kerberos. A connection names a **principal**; the ticket comes from one of two places:

| Keytab Path in the connection | Ticket |
|---|---|
| set, e.g. `/opt/liga/kerberos/ldp.keytab` | The connector runs `kinit -kt` into a private ticket cache and renews it every 8 h |
| empty | The runner's ticket cache (`KRB5CCNAME`), kept fresh by the Airflow Kerberos sidecar / init container |

HTTP calls (WebHDFS, Ranger, Ambari) use SPNEGO with that ticket. The keytab is a file on the
runner, mounted from a secret: it is never stored in OpenMetadata, an image or this repository.

Design: [Hadoop integration plan](plans/2026-12-29-liga-hadoop-integration-design.md) §5.1.
Code: `ingestion/src/metadata/ingestion/source/liga_hadoop/`.

## 1. Runner requirements

- Ingestion image built from this branch with the **`liga-hadoop`** extra (`requests-gssapi`, which
  compiles `gssapi` against `libkrb5-dev` in `ingestion/Dockerfile.ci`). The default
  `INGESTION_DEPENDENCY=all` includes it. Without it: "requests-gssapi is not installed on the
  ingestion runner".
- MIT Kerberos client (`kinit`, `klist`) — present in the ingestion image.
- `krb5.conf` for the cluster realm, and network access to the KDC (port 88) and the cluster.

## 2. Kubernetes (Airflow from `openmetadata-dependencies`)

Test Connection and Browse run in the Airflow **api-server**; agent runs in **worker pods**
(KubernetesExecutor). Both need the ticket.

The production release already carries Kerberos (see the [deployment guide](liga-pipelines-deployment.md) §1):
krb5.conf and keytab volumes plus Kerberos sidecars on the api-server, Kerberos init containers on
workers. Find what is there:

```bash
helm get values openmetadata-dependencies -n ometadata -o yaml | grep -n -i -A4 'kerberos\|keytab\|krb5'
```

**Option A — reuse the Airflow Kerberos ticket (no change to the release).** In the connection set
the principal the Airflow Kerberos sidecar logs in as, leave **Keytab Path empty**, and set
**krb5.conf Path** to where the release mounts it. The connectors read `KRB5CCNAME` from the pod.

**Option B — a dedicated read-only principal** (recommended for least privilege: read on HDFS
roots, Auditor in Ranger). Create its secret and mount it on the api-server and the workers:

```bash
kubectl -n ometadata create secret generic liga-ldp-keytab --from-file=ldp.keytab=./om_ingest.keytab
```

Append to the existing lists in `deps-current.yaml` (Helm replaces lists, it does not merge them):

```yaml
airflow:
  apiServer:
    extraVolumes:
      # ...existing entries...
      - name: liga-ldp-keytab
        secret:
          secretName: liga-ldp-keytab
          defaultMode: 0400
    extraVolumeMounts:
      # ...existing entries...
      - name: liga-ldp-keytab
        mountPath: /opt/liga/kerberos
        readOnly: true
  workers:
    extraVolumes:
      - name: liga-ldp-keytab
        secret:
          secretName: liga-ldp-keytab
          defaultMode: 0400
    extraVolumeMounts:
      - name: liga-ldp-keytab
        mountPath: /opt/liga/kerberos
        readOnly: true
```

Then **Keytab Path** = `/opt/liga/kerberos/ldp.keytab`. Grant the principal read access only:
Ranger HDFS policies on the cataloged roots (and the HBase root), Ranger Auditor role.

## 3. Local dev stack

`.env.local` already names the LDP files for the POC: `LDPCATO_KRB5_CONF`, `LDPCATO_KEYTAB`,
`LDPCATO_KEY_PRINCIPAL` (relative paths resolve against the POC repo, like the DSL folders).

```bash
LIGA_KERBEROS=1 scripts/liga/dev-stack.sh up      # adds docker-compose-liga-dev.kerberos.yml
```

The overlay mounts them read-only into the runner at `/etc/krb5.conf` and
`/opt/liga/kerberos/ldp.keytab`. In the connection: principal = `LDPCATO_KEY_PRINCIPAL`, Keytab Path
= `/opt/liga/kerberos/ldp.keytab`. The runner must resolve the KDC and cluster host names (add
`extra_hosts` if they are not in DNS).

## 4. WebHDFS on a cluster with `simple` HTTP authentication

LDP today runs Kerberos for RPC but `hadoop.http.authentication.type=simple` for the NameNode HTTP
filter (Ambari discovery reports it). The filter then never asks for SPNEGO and takes `user.name`
on trust; the connector sends the principal's short name as `user.name` and warns. The secure fix,
for the cluster admin:

> Ambari → HDFS → Configs → Advanced core-site: `hadoop.http.authentication.type=kerberos`,
> `hadoop.http.authentication.simple.anonymous.allowed=false`, then restart the services Ambari flags.

## 5. Troubleshooting

| Message | Fix |
|---|---|
| `Keytab not found on the ingestion runner` | Mount the secret on the api-server **and** the workers at the Keytab Path |
| `kinit … failed: Preauthentication failed` | Wrong keytab for the principal, or a stale kvno: export the keytab again |
| `kinit … timed out` / `Cannot contact any KDC` | KDC host / port 88 not reachable from the pod; check `krb5.conf` `[realms]` |
| `No Kerberos ticket for … on the ingestion runner` | Keytab Path empty and no runner ticket: set the Keytab Path, or check the Airflow Kerberos sidecar |
| `WebHDFS rejected the Kerberos login (SPNEGO)` | Ticket expired or principal unknown to the NameNode; `klist` in the pod |
| `The NameNode HTTP filter did not accept the login` | See §4 |
| `HDFS permission denied` | Ranger HDFS policy / POSIX ACL for the principal on that path |
| `Ambari denied access` | Ambari without SPNEGO: set the Ambari user (Cluster User role) in the connection |
