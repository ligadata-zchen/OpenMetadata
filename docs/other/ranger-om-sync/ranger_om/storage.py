import hashlib
import hmac
import json
import os
from datetime import datetime, timezone

def connect():
    import psycopg
    return psycopg.connect(os.environ["SYNC_DSN"], connect_timeout=10)

def lock(conn, cluster, task):
    # transaction-scoped lock, no overlapping collectors for same cluster/task
    ok, = conn.execute("SELECT pg_try_advisory_xact_lock(hashtextextended(%s,0))",
                       (cluster + ":" + task,)).fetchone()
    if not ok:
        raise RuntimeError("another collector is active")

def policy_snapshot(conn, cluster, service, policies, reconcile=False):
    from psycopg.types.json import Jsonb
    now = datetime.now(timezone.utc)
    for p in policies:
        digest = hashlib.sha256(json.dumps(p, sort_keys=True).encode()).hexdigest()
        conn.execute("""INSERT INTO ranger_sync.policy_snapshot
          (cluster,service,policy_id,version,content_hash,policy,active,observed_at)
          VALUES (%s,%s,%s,%s,%s,%s,true,%s)
          ON CONFLICT (cluster,service,policy_id) DO UPDATE SET
          version=excluded.version,content_hash=excluded.content_hash,
          policy=excluded.policy,active=true,observed_at=excluded.observed_at""",
          (cluster,service,p["id"],p.get("version"),digest,Jsonb(p),now))
    if reconcile:
        conn.execute("""UPDATE ranger_sync.policy_snapshot SET active=false
          WHERE cluster=%s AND service=%s AND NOT(policy_id=ANY(%s::bigint[]))""",
          (cluster,service,[p["id"] for p in policies]))

def checkpoint(conn, cluster):
    row = conn.execute("SELECT watermark FROM ranger_sync.checkpoint WHERE cluster=%s AND collector='solr'",
                       (cluster,)).fetchone()
    return row[0] if row else None

def save_checkpoint(conn, cluster, end):
    conn.execute("""INSERT INTO ranger_sync.checkpoint VALUES (%s,'solr',%s)
      ON CONFLICT(cluster,collector) DO UPDATE SET watermark=excluded.watermark""",
      (cluster,end))

def store_event(conn, cluster, event, asset, secret):
    # Pseudonymous but still sensitive; do not store raw user or reqData.
    user_key = hmac.new(secret.encode(), (cluster + "\0" + event.user).encode(),
                        hashlib.sha256).hexdigest()
    conn.execute("""INSERT INTO ranger_sync.audit_event
      (cluster,event_id,event_time,service,resource,user_key,allowed,event_count,om_entity,om_fqn)
      VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
      ON CONFLICT(cluster,event_id) DO NOTHING""",
      (cluster,event.event_id,event.time,event.service,event.resource,user_key,
       event.allowed,event.count,asset.entity if asset else None,asset.fqn if asset else None))

def audit_summary(conn, cluster, asset, cutoff):
    row = conn.execute("""SELECT
      coalesce(sum(event_count) FILTER (WHERE event_time >= %s - interval '24 hours'),0),
      coalesce(sum(event_count) FILTER (WHERE NOT allowed AND event_time >= %s - interval '24 hours'),0),
      count(DISTINCT user_key)
      FROM ranger_sync.audit_event WHERE cluster=%s AND om_entity=%s AND om_fqn=%s
      AND event_time >= %s - interval '7 days' AND event_time < %s""",
      (cutoff,cutoff,cluster,asset.entity,asset.fqn,cutoff,cutoff)).fetchone()
    return dict(zip(("rangerAccessEvents24h","rangerDeniedEvents24h","rangerUniqueUsers7d"), map(int,row)))
