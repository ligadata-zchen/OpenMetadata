"""Conservative candidate matching, NOT Ranger policy evaluation."""
import re
from dataclasses import dataclass

@dataclass(frozen=True)
class Match:
    status: str  # candidate / no / unsupported

def _resource(spec, value, path=False):
    if not isinstance(spec, dict) or not isinstance(spec.get("values"), list):
        return "unsupported"
    if spec.get("isExcludes"):
        return "unsupported"
    if spec.get("isRecursive") and not path:
        return "unsupported"
    vals = spec["values"]
    if any(not isinstance(v, str) or any(c in v for c in ("{", "}", "[", "]", "\\")) for v in vals):
        return "unsupported"
    if path:
        if any(not v.startswith("/") or "*" in v or "?" in v for v in vals):
            return "unsupported"
        for v in vals:
            v = v.rstrip("/") or "/"
            if value == v or (spec.get("isRecursive") and
                              (v == "/" or value.startswith(v + "/"))):
                return "candidate"
        return "no"
    # Case-insensitive only for Hive/Trino via caller. '*' and '?' are
    # simple candidate patterns; service-specific matcher options not evaluated.
    for v in vals:
        pattern = re.escape(v).replace(r"\*", ".*").replace(r"\?", ".")
        if re.fullmatch(pattern, value):
            return "candidate"
    return "no"

def policy_match(policy, asset):
    if policy.get("service") != asset.service:
        return Match("no")
    resources = policy.get("resources") or {}
    if (not resources or policy.get("zoneName") or
        policy.get("additionalResources") or policy.get("policyType") not in (0, 1, 2)):
        return Match("unsupported")
    # Column constraints are intentionally collapsed to a table candidate,
    # not an assertion that every column is protected.
    for name, spec in resources.items():
        if name not in asset.resource:
            if name in {"column", "column-family"} and asset.kind in {"hive", "trino", "hbase"}:
                if (not isinstance(spec, dict) or spec.get("isExcludes") or
                    not isinstance(spec.get("values"), list) or
                    any(not isinstance(v, str) or any(c in v for c in "{}[]\\") for v in spec["values"])):
                    return Match("unsupported")
                continue
            return Match("unsupported")
        value = asset.resource[name]
        if asset.kind in {"hive", "trino"}:
            value = value.lower()
            if isinstance(spec, dict) and isinstance(spec.get("values"), list):
                spec = {**spec, "values": [v.lower() if isinstance(v, str) else v for v in spec["values"]]}
        outcome = _resource(spec, value, path=asset.kind == "hdfs" and name == "path")
        if outcome != "candidate":
            return Match(outcome)
    return Match("candidate")

def audit_asset(event, assets):
    """Return a unique mapped asset or None; never double count overlaps."""
    matches = []
    for a in assets:
        if a.service != event.service:
            continue
        p = event.resource
        r = a.resource
        if a.kind == "hdfs":
            base = r["path"].rstrip("/") or "/"
            matched = p == base or (p.startswith("/") and (base == "/" or p.startswith(base + "/")))
        elif a.kind == "hive":
            parts = p.split("/")
            matched = len(parts) in (2, 3) and parts[:2] == [r["database"], r["table"]]
        elif a.kind == "trino":
            parts = p.split("/")
            matched = len(parts) in (3, 4) and parts[:3] == [r["catalog"], r["schema"], r["table"]]
        elif a.kind == "hbase":
            matched = p.split("/")[0] == r["table"]
        elif a.kind == "kafka":
            matched = p == r["topic"]
        else:
            matched = False
        if matched:
            matches.append(a)
    if len(matches) > 1 and all(a.kind == "hdfs" for a in matches):
        longest = max(len(a.resource["path"].rstrip("/")) for a in matches)
        matches = [a for a in matches if len(a.resource["path"].rstrip("/")) == longest]
    return matches[0] if len(matches) == 1 else None

def summarize(policies, asset):
    matched, unsupported = [], []
    for p in policies:
        m = policy_match(p, asset).status
        if m == "candidate":
            matched.append(p)
        elif m == "unsupported":
            unsupported.append(p)
    enabled = [p for p in matched if p.get("isEnabled") is True]
    return {
        "rangerPolicyIds": ",".join(str(i) for i in sorted(p["id"] for p in enabled)),
        "rangerPolicyCount": len(enabled),
        "rangerPolicyUnresolvedCount": len(unsupported),
        "rangerMaskingCandidateCount": sum(p.get("policyType") == 1 for p in enabled),
        "rangerRowFilterCandidateCount": sum(p.get("policyType") == 2 for p in enabled),
        "rangerServiceName": asset.service,
    }
