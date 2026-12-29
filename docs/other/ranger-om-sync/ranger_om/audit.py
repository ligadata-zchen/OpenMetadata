"""Bounded overlapping windows, Solr cursorMark and immutable event IDs."""
from dataclasses import dataclass
from datetime import datetime, timezone, timedelta
import re
from .http import Client

def timestamp(value):
    d = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if d.tzinfo is None:
        raise ValueError("audit timestamps must be offset-aware")
    return d.astimezone(timezone.utc)

def iso(d):
    return d.astimezone(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")

@dataclass(frozen=True)
class AuditEvent:
    event_id: str
    time: datetime
    service: str
    resource: str
    user: str
    allowed: bool
    count: int

FIELDS = {"event_id": "id", "time": "evtTime", "service": "repo",
          "resource": "resource", "user": "reqUser", "result": "result",
          "count": "event_count"}

def normalize(doc, fields=None):
    f = {**FIELDS, **(fields or {})}
    def get(k):
        v = doc[f[k]]
        if isinstance(v, list):
            if len(v) != 1:
                raise ValueError("multi-valued audit field")
            v = v[0]
        return v
    res = str(get("result")).lower()
    if res not in {"1", "0", "allowed", "denied", "true", "false"}:
        raise ValueError("unknown audit result encoding")
    count = int(get("count")) if f["count"] in doc else 1
    if count < 1:
        raise ValueError("invalid audit event_count")
    props = [str(get(k)) for k in ("event_id", "service", "resource", "user")]
    if any(not x or x == "None" for x in props):
        raise ValueError("empty audit identity")
    return AuditEvent(props[0], timestamp(get("time")), props[1], props[2],
                      props[3], res in {"1", "allowed", "true"}, count)

def window(previous, now, overlap_minutes=10, delay_minutes=2, initial_hours=24, max_hours=1):
    end = now - timedelta(minutes=delay_minutes)
    start = (previous - timedelta(minutes=overlap_minutes) if previous
             else end - timedelta(hours=initial_hours))
    end = min(end, (previous or start) + timedelta(hours=max_hours))
    return start, end

class Solr(Client):
    def __init__(self, **kwargs):
        super().__init__("SOLR", **kwargs)

    def events(self, start, end, fields=None, rows=500, max_pages=10000):
        fields = {**FIELDS, **(fields or {})}
        if any(not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", v) for v in fields.values()):
            raise ValueError("invalid Solr field")
        cursor = "*"
        unique = fields["event_id"]
        order = fields["time"]
        for _ in range(max_pages):
            data = self.get("/select", params={
                "q": "*:*", "fq": f"{order}:[{iso(start)} TO {iso(end)}}}",
                "sort": f"{order} asc,{unique} asc",
                "fl": ",".join(fields.values()), "rows": rows,
                "cursorMark": cursor, "wt": "json",
            })
            if data.get("responseHeader", {}).get("partialResults") not in (None, False, "false"):
                raise RuntimeError("partial Solr results")
            if data.get("responseHeader", {}).get("status", 0) != 0:
                raise RuntimeError("Solr query failed")
            docs = data["response"]["docs"]
            nxt = data["nextCursorMark"]
            for doc in docs:
                event = normalize(doc, fields)
                if not start <= event.time < end:
                    raise ValueError("audit event outside requested window")
                yield event
            if nxt == cursor:
                if docs:
                    raise RuntimeError("cursor stalled with nonempty page")
                return
            cursor = nxt
        raise RuntimeError("audit paging limit exceeded")
