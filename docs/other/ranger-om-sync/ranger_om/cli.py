import argparse
import json
import os
import sys
from datetime import datetime, timezone
from .config import load
from .http import Ranger, OM
from .mapping import summarize, audit_asset
from .audit import Solr, iso, window
from . import storage

def main():
    p = argparse.ArgumentParser()
    p.add_argument("task", choices=["policy", "audit", "check"])
    p.add_argument("--config", default=os.getenv("SYNC_CONFIG", "config/example.json"))
    p.add_argument("--apply", action="store_true", help="enable OM PATCH (default read-only OM)")
    p.add_argument("--reconcile", action="store_true", help="mark missing policies inactive after verified complete inventory")
    args = p.parse_args()
    cfg, assets = load(args.config)
    cluster = cfg["cluster"]
    if args.task == "check":
        print(json.dumps({"cluster":cluster,"assets":len(assets),"valid":True}))
        return
    if args.task == "policy" and args.apply and not args.reconcile:
        p.error("policy --apply requires --reconcile after visibility checks")
    om = OM()
    if args.task == "policy":
        ranger = Ranger()
        with storage.connect() as conn:
            storage.lock(conn,cluster,"policy")
            for service in sorted({a.service for a in assets}):
                policies = ranger.policies(service, cfg.get("policy_page_size",100))
                if args.reconcile and not policies and not cfg.get("allow_empty_policy_reconcile", False):
                    raise RuntimeError("empty policy inventory: reconciliation refused")
                storage.policy_snapshot(conn,cluster,service,policies,args.reconcile)
                for asset in [a for a in assets if a.service == service]:
                    values = summarize(policies,asset)
                    if args.reconcile:
                        values["rangerPolicyAsOf"] = iso(datetime.now(timezone.utc))
                    changed = om.publish(asset,values,args.apply)
                    print(json.dumps({"task":"policy","changed":changed,"applied":args.apply}))
    else:
        solr = Solr()
        secret = os.environ["AUDIT_USER_HMAC_KEY"]
        if len(secret) < 32:
            raise ValueError("audit HMAC key must contain at least 32 characters")
        with storage.connect() as conn:
            storage.lock(conn,cluster,"audit")
            previous = storage.checkpoint(conn,cluster)
            start,end = window(previous,datetime.now(timezone.utc), **cfg.get("audit_window",{}))
            if previous and end <= previous:
                print("no new audit window")
                return
            n = unmapped = 0
            for event in solr.events(start,end,cfg.get("solr_fields")):
                if event.service not in {a.service for a in assets}:
                    continue
                asset = audit_asset(event,assets)
                storage.store_event(conn,cluster,event,asset,secret)
                n += 1
                unmapped += asset is None
            storage.save_checkpoint(conn,cluster,end)
            # Commit data and checkpoint together BEFORE publishing. If OM
            # fails, next run recomputes from durable events.
            conn.commit()
            print(json.dumps({"task":"audit","records":n,"unmapped":unmapped,"watermark":iso(end)}))
        with storage.connect() as conn:
            storage.lock(conn,cluster,"audit")
            cutoff = storage.checkpoint(conn,cluster)
            for asset in assets:
                values = storage.audit_summary(conn,cluster,asset,cutoff)
                values["rangerAuditAsOf"] = iso(cutoff)
                # These counts are observed coverage, not guaranteed full window.
                values["rangerAuditCoverageNote"] = "Observed collected events; verify history, mapping and source coverage."
                om.publish(asset,values,args.apply)

if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print("Synchronization failed: " + type(exc).__name__, file=sys.stderr)
        raise SystemExit(1) from None
