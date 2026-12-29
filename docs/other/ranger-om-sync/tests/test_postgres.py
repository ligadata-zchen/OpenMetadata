import os
import unittest
import uuid
from datetime import datetime, timezone
from ranger_om import storage
from ranger_om.audit import AuditEvent
from ranger_om.config import Asset

@unittest.skipUnless(os.environ.get("SYNC_DSN"), "requires disposable PostgreSQL with initialized schema")
class PostgresSmoke(unittest.TestCase):
    def test_idempotency_and_checkpoint(self):
        c = storage.connect()
        try:
            cluster = str(uuid.uuid4())
            now = datetime.now(timezone.utc)
            asset = Asset("r","hive","om.asset",{"database":"d","table":"t"})
            event = AuditEvent("evt",now,"r","d/t","u",True,3)
            storage.lock(c,cluster,"audit")
            storage.store_event(c,cluster,event,asset,"test-key-which-is-not-a-secret-123")
            storage.store_event(c,cluster,event,asset,"test-key-which-is-not-a-secret-123")
            self.assertEqual(c.execute("SELECT count(*) FROM ranger_sync.audit_event WHERE cluster=%s",(cluster,)).fetchone()[0],1)
            storage.save_checkpoint(c,cluster,now)
            self.assertEqual(storage.checkpoint(c,cluster),now)
            storage.policy_snapshot(c,cluster,"r",[{"id":1,"version":2,"service":"r"}])
            storage.policy_snapshot(c,cluster,"r",[],True)
            self.assertFalse(c.execute("SELECT active FROM ranger_sync.policy_snapshot WHERE cluster=%s",(cluster,)).fetchone()[0])
        finally:
            c.rollback()
            c.close()
