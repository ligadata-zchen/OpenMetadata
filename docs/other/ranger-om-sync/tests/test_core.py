import unittest
from datetime import datetime, timezone, timedelta
from ranger_om.config import Asset, load
from ranger_om.mapping import policy_match, summarize, audit_asset
from ranger_om.audit import normalize, window, Solr
from ranger_om.http import Ranger, OM, Client

def hive(name="subscriber"):
    return Asset("odp_hive","hive","om.default.telecom."+name,
                 {"database":"telecom","table":name})

def policy(**extra):
    return {"id":105,"service":"odp_hive","policyType":0,"isEnabled":True,
            "resources":{"database":{"values":["telecom"]},"table":{"values":["sub*"]},
                         "column":{"values":["msisdn"]}}, **extra}

def doc(**extra):
    return {"id":"evt-1","evtTime":"2026-12-29T00:00:00Z","repo":"odp_hive",
            "resource":"telecom/subscriber/msisdn","reqUser":"analyst","result":1,
            "event_count":3,**extra}

class Response:
    def __init__(self,payload,status=200):
        self.payload=payload; self.status_code=status
        self.content=b"json" if payload is not None else b""
    def json(self):
        return self.payload

class Fake:
    def __init__(self,*payloads):
        self.responses=list(payloads); self.calls=[]
    def request(self,method,url,**kwargs):
        self.calls.append((method,url,kwargs))
        result=self.responses.pop(0)
        return result if isinstance(result,Response) else Response(result)

class MappingTest(unittest.TestCase):
    def test_inventory(self):
        self.assertEqual(len(load("config/example.json")[1]),3)
    def test_hive_wildcard_column_candidate(self):
        self.assertEqual(policy_match(policy(),hive()).status,"candidate")
        self.assertEqual(policy_match(policy(),hive("cdr")).status,"no")
    def test_unsupported(self):
        for p in (policy(zoneName="ZoneA"),policy(resources={"table":{"values":["sub*"],"isExcludes":True}}),
                  policy(resources={"table":{"values":["{USER}"]}}),policy(additionalResources=[{}])):
            self.assertEqual(policy_match(p,hive()).status,"unsupported")
    def test_hdfs_boundary(self):
        a=Asset("hdfs","hdfs","container",{"path":"/data/abc"},"containers")
        p=policy(service="hdfs",resources={"path":{"values":["/data/a"],"isRecursive":True}})
        self.assertEqual(policy_match(p,a).status,"no")
        p["resources"]["path"]["values"]=["/data"]
        self.assertEqual(policy_match(p,a).status,"candidate")
    def test_summary_disabled(self):
        s=summarize([policy(),policy(id=106,policyType=1),policy(id=107,isEnabled=False),
                     policy(id=108,zoneName="z")],hive())
        self.assertEqual(s["rangerPolicyIds"],"105,106")
        self.assertEqual(s["rangerMaskingCandidateCount"],1)
        self.assertEqual(s["rangerPolicyUnresolvedCount"],1)
    def test_audit_mapping(self):
        e=normalize(doc())
        self.assertEqual(audit_asset(e,[hive()]),hive())
        self.assertIsNone(audit_asset(e,[hive("cdr")]))
        self.assertIsNone(audit_asset(e,[hive(),hive()]))
    def test_longest_hdfs(self):
        a=Asset("hdfs","hdfs","root",{"path":"/data"},"containers")
        b=Asset("hdfs","hdfs","child",{"path":"/data/a"},"containers")
        e=normalize(doc(repo="hdfs",resource="/data/a/file"))
        self.assertEqual(audit_asset(e,[a,b]),b)

class AuditTest(unittest.TestCase):
    def test_normalization(self):
        self.assertEqual(normalize(doc()).count,3)
        self.assertFalse(normalize(doc(result="0")).allowed)
        with self.assertRaises(ValueError): normalize(doc(result="maybe"))
        with self.assertRaises(ValueError): normalize(doc(event_count=0))
        with self.assertRaises(ValueError): normalize(doc(evtTime="2026-12-29"))
    def test_window(self):
        now=datetime(2026,12,29,12,tzinfo=timezone.utc)
        prior=now-timedelta(hours=10)
        start,end=window(prior,now,overlap_minutes=15,max_hours=2)
        self.assertEqual(start,prior-timedelta(minutes=15))
        self.assertEqual(end,prior+timedelta(hours=2))
    def test_cursor(self):
        t=datetime(2026,12,29,tzinfo=timezone.utc)
        f=Fake({"response":{"docs":[doc()]},"nextCursorMark":"next"},
               {"response":{"docs":[]},"nextCursorMark":"next"})
        rows=list(Solr(url="https://solr.example",transport=f).events(t,t+timedelta(hours=1)))
        self.assertEqual(len(rows),1)
        self.assertEqual(f.calls[1][2]["params"]["cursorMark"],"next")
        self.assertEqual(f.calls[0][2]["params"]["sort"],"evtTime asc,id asc")
    def test_partial_fails(self):
        t=datetime(2026,12,29,tzinfo=timezone.utc)
        f=Fake({"responseHeader":{"partialResults":True},"response":{"docs":[]},"nextCursorMark":"*"})
        with self.assertRaises(RuntimeError):
            list(Solr(url="https://solr.example",transport=f).events(t,t+timedelta(hours=1)))
    def test_stalled_fails(self):
        t=datetime(2026,12,29,tzinfo=timezone.utc)
        f=Fake({"response":{"docs":[doc()]},"nextCursorMark":"*"})
        with self.assertRaises(RuntimeError):
            list(Solr(url="https://solr.example",transport=f).events(t,t+timedelta(hours=1)))

class ClientTest(unittest.TestCase):
    def test_policy_paging(self):
        f=Fake([policy()],[policy(id=106)],[])
        c=Ranger(url="https://ranger.example",transport=f)
        self.assertEqual(len(c.policies("odp_hive",page_size=1)),2)
        self.assertEqual(f.calls[1][2]["params"]["startIndex"],1)
        self.assertTrue(all(c[0]=="GET" for c in f.calls))
    def test_ignored_paging_fails(self):
        f=Fake([policy()],[policy()])
        with self.assertRaises(RuntimeError):
            Ranger(url="https://ranger.example",transport=f).policies("odp_hive")
    def test_wrong_service_fails(self):
        f=Fake([policy(service="other")])
        with self.assertRaises(ValueError):
            Ranger(url="https://ranger.example",transport=f).policies("odp_hive")
    def test_http_rejected(self):
        with self.assertRaises(ValueError): Client("OM",transport=Fake(),url="http://om")
    def test_redirect_rejected(self):
        with self.assertRaises(RuntimeError):
            Client("OM",transport=Fake(Response(None,302)),url="https://om").get("/api")
    def test_om_dry_run(self):
        f=Fake({"id":"id","extension":{"other":"keep"}})
        self.assertTrue(OM(url="https://om",transport=f).publish(hive(),{"rangerPolicyCount":2}))
        self.assertEqual(len(f.calls),1)
    def test_om_patch_narrow(self):
        f=Fake({"id":"id","extension":{"other":"keep"}},None)
        OM(url="https://om",transport=f).publish(hive(),{"rangerPolicyCount":2},True)
        self.assertEqual(f.calls[-1][2]["json"],[{"op":"add","path":"/extension/rangerPolicyCount","value":2}])
    def test_om_create_extension(self):
        f=Fake({"id":"id","extension":None},None)
        OM(url="https://om",transport=f).publish(hive(),{"rangerPolicyCount":2},True)
        self.assertEqual(f.calls[-1][2]["json"],[{"op":"add","path":"/extension","value":{"rangerPolicyCount":2}}])
    def test_om_no_change(self):
        f=Fake({"id":"id","extension":{"rangerPolicyCount":2}})
        self.assertFalse(OM(url="https://om",transport=f).publish(hive(),{"rangerPolicyCount":2},True))
        self.assertEqual(len(f.calls),1)

if __name__ == "__main__":
    unittest.main()
