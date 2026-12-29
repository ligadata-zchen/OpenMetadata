-- Read-only operational queries.
SELECT cluster,collector,watermark,now()-watermark AS lag FROM ranger_sync.checkpoint;
SELECT cluster,service,count(*) FILTER(WHERE active) AS active_policy_records
FROM ranger_sync.policy_snapshot GROUP BY cluster,service;
SELECT cluster,service,count(*) AS stored_documents,
 count(*) FILTER(WHERE om_fqn IS NULL) AS unmapped_documents
FROM ranger_sync.audit_event GROUP BY cluster,service;
SELECT * FROM ranger_sync.audit_daily ORDER BY day DESC LIMIT 100;
