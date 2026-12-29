# Ranger → OpenMetadata integration (0.1.0)

Reference implementation for LigaData's Ambari-managed Kerberos Hadoop, Ranger
2.4.0 or ODP Ranger 2.8.0, and OpenMetadata 2.0.1 on Kubernetes (`ometadata`).
Python 3.11+, container Python 3.12. **Staging first; not certified against either
Ranger release or OM 2.0.1.** No production deployment, repository commit, Ranger
write or OpenMetadata-to-Ranger TagSync is included.

## What runs

- `policy`: read each explicitly mapped Ranger service's policies via REST,
  preserve JSON and current version in a separate PostgreSQL registry, identify
  candidate policies and optionally patch sync-owned OM custom properties.
- `audit`: collect Solr audit documents through cursorMark, fixed time windows,
  overlap and deduplication, store pseudonymous event records and publish observed
  authorization-event aggregates. The watermark advances only with committed events.
- `check`: validate inventory offline. The collectors default to **no OM writes**
  but still store data/checkpoints in the integration database. Helm jobs are
  suspended, Airflow DAGs initially paused. No automatic infrastructure changes.

See [architecture](docs/architecture.md), [deployment and Kerberos](docs/deployment.md),
[TagSync source investigation](docs/clemlab-tagsync.md), [acceptance](docs/acceptance.md).

## Quick start (local, no deployment)

```bash
python3 -m venv .venv
. .venv/bin/activate
pip install -e .
python -m unittest discover -s tests -v
python -m ranger_om.cli check --config config/example.json
```

Unit tests require no installed external dependencies (HTTP doubles);
installation requires network access to your package mirror and GSSAPI build
prerequisites. Debian: krb5-user, libkrb5-dev, gcc, pkg-config.

1. Copy `config/example.json` to a private inventory file. Replace cluster,
   Ranger service names, OM FQNs and resource paths with verified values.
2. Create a separate PostgreSQL database and restricted login; have an
   administrator initialize it with `psql -f sql/001_init.sql`. Grant only
   schema usage and required SELECT/INSERT/UPDATE on its three tables; SELECT on
   view; no access to OM or Ranger internal DB. The schema owner should be separate.
3. Create the listed OM custom properties on each mapped entity type (Table,
   Container, Topic) before applying. Validate GET and PATCH on a disposable asset.
4. Obtain dedicated Kerberos client principals/keytabs and validate SPNEGO
   independently for Ranger Admin and Solr. Supply OM JWT bot and TLS CAs.
5. Run both collectors without write flags, compare database data and
   candidate mappings against the Ranger UI. Only enable publishing after
   acceptance, and use one scheduler (Helm or Airflow).

```bash
# The variables are examples, not real credentials.
export SYNC_CONFIG=/secure/inventory.json
export RANGER_URL=https://ranger-admin.example.com:6182
export SOLR_URL=https://solr.example.com:8983/solr/ranger_audits
export OM_URL=https://om.example.com
export RANGER_CA_FILE=/secure/odp-ca.pem
export SOLR_CA_FILE=/secure/odp-ca.pem
export OM_CA_FILE=/secure/om-ca.pem
# Inject these securely (not shell history): SYNC_DSN, OM_TOKEN,
# AUDIT_USER_HMAC_KEY (>=32 chars); separate environments and keytabs for each.
export KRB5CCNAME=FILE:/tmp/krb5cc_policy
kinit -kt /secure/policy.keytab om-ranger-policy@EXAMPLE.COM
python -m ranger_om.cli policy
kdestroy
export KRB5CCNAME=FILE:/tmp/krb5cc_audit
kinit -kt /secure/audit.keytab om-ranger-audit@EXAMPLE.COM
python -m ranger_om.cli audit
kdestroy
```

After staging validation, `policy --reconcile --apply` publishes candidate
summaries and marks absent policies inactive. **Only use reconciliation with a
complete, validated policy inventory**; empty inventories refuse reconciliation
unless explicitly permitted. This is not an authorization engine. Audit
`--apply` publishes aggregates, not query counts.

## Source tree

| Path | Contents |
|---|---|
| ranger_om/ | HTTP clients, inventory, matching, audit cursor, storage, CLI |
| config/ | Example mapping and custom property checklist |
| sql/ | Initialization, operational queries |
| helm/ | Suspended-by-default, non-root CronJobs |
| airflow/dags/ | Alternative KubernetesPodOperator DAGs |
| ambari/ | Management pack skeleton and Kerberos descriptor |
| scripts/ | Container entrypoint, Ambari discovery, TagSync inspection |
| tests/ | Offline unit tests and optional PostgreSQL smoke |
| docs/ | Design, operational runbook, source findings, acceptance |

## Known limitations

No automatic inventory discovery, effective access calculation, tag-policy
evaluation, Ranger audit REST or HDFS bulk audit reader, security-zone matching,
per-column effective permissions, or history retention automation. SQL mapping
assumes verified slash-separated resource fields. Policy snapshot retains latest
observed JSON, not full historical version history. Solr records are assumed
immutable and unique per cluster; late arrivals outside overlap require
operator-led replay, changed mappings need backfill; audit metrics are observed
counts, not guaranteed full coverage. Policy list completeness and pagination
must be verified in both distro builds. OM extension writes lack distributed
atomicity and may race other writers; assign exclusive ownership to these keys
and retry/reconcile after partial failure.

Docker, Helm, Airflow, Ambari and real REST integration were not run in the
authoring environment. This package is a starting point for an integration
branch in your own project, not a production release.
