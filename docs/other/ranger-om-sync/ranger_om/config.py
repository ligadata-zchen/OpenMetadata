"""Explicit inventory; never guess an asset's identity from an ambiguous path."""
import json
from dataclasses import dataclass
from pathlib import Path

@dataclass(frozen=True)
class Asset:
    service: str
    kind: str
    fqn: str
    resource: dict
    entity: str = "tables"

def load(path):
    cfg = json.loads(Path(path).read_text())
    assets = [Asset(**item) for item in cfg["assets"]]
    if not cfg.get("cluster") or not assets:
        raise ValueError("cluster and at least one asset are required")
    seen = set()
    targets = set()
    for asset in assets:
        key = (asset.service, asset.kind, tuple(sorted(asset.resource.items())))
        if key in seen:
            raise ValueError("duplicate resource identity")
        seen.add(key)
        target = (asset.entity, asset.fqn)
        if target in targets:
            raise ValueError("duplicate OM target would overwrite summaries")
        targets.add(target)
        required = {"hive": {"database", "table"}, "hdfs": {"path"},
                    "trino": {"catalog", "schema", "table"},
                    "hbase": {"table"}, "kafka": {"topic"}}.get(asset.kind)
        if required is None or not required <= asset.resource.keys():
            raise ValueError("unsupported or incomplete resource mapping")
        if asset.entity not in {"tables", "containers", "topics"}:
            raise ValueError("unsupported OM entity endpoint")
        if any(not isinstance(x, str) or not x for x in asset.resource.values()):
            raise ValueError("resource values must be nonempty strings")
        if any(x in v for v in asset.resource.values() for x in ("*", "?", "${")):
            raise ValueError("inventory must contain literal resources")
    for name, value in cfg.get("audit_window", {}).items():
        if name not in {"overlap_minutes", "delay_minutes", "initial_hours", "max_hours"} or type(value) is not int or value <= 0:
            raise ValueError("invalid audit window configuration")
    if type(cfg.get("policy_page_size", 100)) is not int or not 1 <= cfg.get("policy_page_size", 100) <= 1000:
        raise ValueError("invalid policy page size")
    return cfg, assets
