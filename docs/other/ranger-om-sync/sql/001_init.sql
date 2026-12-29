BEGIN;
CREATE SCHEMA IF NOT EXISTS ranger_sync;
CREATE TABLE IF NOT EXISTS ranger_sync.policy_snapshot (
  cluster text NOT NULL, service text NOT NULL, policy_id bigint NOT NULL,
  version bigint, content_hash text NOT NULL, policy jsonb NOT NULL,
  active boolean NOT NULL DEFAULT true, observed_at timestamptz NOT NULL,
  PRIMARY KEY(cluster,service,policy_id)
);
CREATE TABLE IF NOT EXISTS ranger_sync.audit_event (
  cluster text NOT NULL, event_id text NOT NULL, event_time timestamptz NOT NULL,
  service text NOT NULL, resource text NOT NULL, user_key text NOT NULL,
  allowed boolean NOT NULL, event_count bigint NOT NULL CHECK(event_count > 0),
  om_entity text, om_fqn text,
  PRIMARY KEY(cluster,event_id)
);
CREATE INDEX IF NOT EXISTS audit_time ON ranger_sync.audit_event(cluster,event_time);
CREATE INDEX IF NOT EXISTS audit_asset_time ON ranger_sync.audit_event(cluster,om_entity,om_fqn,event_time);
CREATE TABLE IF NOT EXISTS ranger_sync.checkpoint (
  cluster text NOT NULL, collector text NOT NULL, watermark timestamptz NOT NULL,
  PRIMARY KEY(cluster,collector)
);
CREATE OR REPLACE VIEW ranger_sync.audit_daily AS
 SELECT cluster,om_entity,om_fqn,(event_time AT TIME ZONE 'UTC')::date AS day,
 sum(event_count) FILTER(WHERE allowed) AS allowed_events,
 sum(event_count) FILTER(WHERE NOT allowed) AS denied_events,
 count(DISTINCT user_key) AS unique_users
 FROM ranger_sync.audit_event WHERE om_fqn IS NOT NULL
 GROUP BY cluster,om_entity,om_fqn,(event_time AT TIME ZONE 'UTC')::date;
COMMIT;
