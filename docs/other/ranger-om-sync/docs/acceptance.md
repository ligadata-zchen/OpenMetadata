# Staging validation and production gates

## Local authoring checks
- Offline core unittest suite: policy paging, duplicate/pagination rejection,
  wildcard mapping, path boundary, unsupported policy, Solr fixed cursor,
  partial/stalled responses, event normalization, OM dry-run and narrow PATCH.
- Python compile checks (not dependency imports); JSON/XML parse and shell syntax.
- No Docker daemon, helm, psql, Airflow or Ambari runtime in authoring environment.
  No live Ranger, Solr, OM or Kerberos request made. Version compatibility is
  targeted, not certified. See test output in validation.txt.

## Required end-to-end tests (repeat two Ranger versions)
| Test | Pass criterion |
|---|---|
| TLS + KDC | dedicated principals and bot tokens, CA hostname verification, no redirects |
| Pagination | REST list count and IDs match administrator-controlled inventory spanning pages |
| Roles/visibility | dedicated account sees all approved services, no write access; partial visibility blocks approval |
| Inventory | FQNs resolve uniquely; wildcard and HDFS recursive boundary reviewed in UI |
| Deny exceptions/zones/tag policies | raw policy retained, unsupported counted; no entitlement claims |
| Policy deletion | staging delete one test policy, reconcile marks inactive, OM candidate count updates |
| Empty inventory | refuses reconciliation by default |
| OM custom fields | existing unrelated extension preserved; PATCH works for Table/Container/Topic |
| Fail OM PATCH | data remains re-collectable; rerun converges, inspect partial changes |
| Solr schema | stable unique ID, exact result encoding, timestamps, event_count |
| Audit overlap | repeated event ID yields one DB row; event_count applied once |
| Late arrival | inside overlap caught; outside overlap detected by reconciliation |
| Malformed/partial Solr response | transaction rolled back, watermark unchanged |
| Unmapped audit | preserved in restricted DB, not counted against arbitrary asset |
| Unique users | verify seven days by actual distinct key, not summed daily |
| Simultaneous collectors | PostgreSQL lock prevents concurrent operation on same task/cluster |
| Keytab and token rotation | repeat with new credentials; no secret exposure or lost audit cursor |
| Security | no Ranger mutations; OM writer limited to expected asset metadata; no excessive audit exposure |

## Optional PostgreSQL smoke
Use a disposable database and set SYNC_DSN (TLS in remote deployments).
```bash
psql "$SYNC_DSN" -f sql/001_init.sql
python -m unittest discover -s tests -p 'test_postgres.py' -v
```
Smoke uses rollback and random cluster scope. It is skipped without SYNC_DSN.
Run before enabling schedulers; test actual image, Helm rendering, Kube security,
Airflow import, Ambari integration and live connectors separately.
