#  Copyright 2026 Collate
#  Licensed under the Collate Community License, Version 1.0 (the "License");
#  you may not use this file except in compliance with the License.
#  You may obtain a copy of the License at
#  https://github.com/open-metadata/OpenMetadata/blob/main/ingestion/LICENSE
#  Unless required by applicable law or agreed to in writing, software
#  distributed under the License is distributed on an "AS IS" BASIS,
#  WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
#  See the License for the specific language governing permissions and
#  limitations under the License.
"""
Which cataloged entities a Ranger policy covers. Pure functions.

  hive   database / table / column globs  -> Hive tables (schema = Hive database), matched columns
  hbase  table (`ns:table`, bare = `default`) / column-family globs -> Liga-HBase tables, matched families
  hdfs   path globs, recursive or not -> Liga-HDFS containers by their HDFS path

Globs are Ranger's (`*`, `?`), case-insensitive; an `excludes` resource inverts the match. Other
resources (Hive url / udf, HDFS without path, tag services) match nothing.
"""

from __future__ import annotations

import fnmatch
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any
from urllib.parse import urlsplit

from metadata.ingestion.ometa.utils import model_str

if TYPE_CHECKING:
    from metadata.ingestion.source.metadata.ligaranger.client import RangerPolicy, Resource

HIVE, HDFS, HBASE = "hive", "hdfs", "hbase"
SUPPORTED_SERVICE_TYPES = (HIVE, HDFS, HBASE)
DEFAULT_HBASE_NAMESPACE = "default"
SENSITIVE_TAGS = ("PII.Sensitive",)
SENSITIVE_CLASSIFICATIONS = ("PersonalData.",)


@dataclass
class CatalogEntity:
    kind: str  # table | container
    service_type: str  # the Ranger service type that governs it
    fqn: str
    entity: Any
    names: tuple[str, ...]  # hive / hbase: (schema, table); hdfs: (path,)
    columns: list[str] = field(default_factory=list)
    sensitive_columns: list[str] = field(default_factory=list)


@dataclass
class Match:
    entity: CatalogEntity
    columns: list[str] | None  # None: the whole entity


def _is_sensitive(tag_fqn: str) -> bool:
    return tag_fqn in SENSITIVE_TAGS or tag_fqn.startswith(SENSITIVE_CLASSIFICATIONS)


def table_entity(table: Any, service_type: str) -> CatalogEntity:
    """A Hive or HBase table: FQN `service.database.schema.table`."""
    parts = model_str(table.fullyQualifiedName).split(".")
    columns = table.columns or []
    return CatalogEntity(
        kind="table",
        service_type=service_type,
        fqn=model_str(table.fullyQualifiedName),
        entity=table,
        names=(model_str(table.databaseSchema.name) if table.databaseSchema else parts[-2], model_str(table.name)),
        columns=[model_str(c.name) for c in columns],
        sensitive_columns=[
            model_str(c.name) for c in columns if any(_is_sensitive(model_str(t.tagFQN)) for t in c.tags or [])
        ],
    )


def container_entity(container: Any) -> CatalogEntity | None:
    """A Liga-HDFS container, by its HDFS path (`prefix`, else the path of `fullPath`)."""
    path = container.prefix or (urlsplit(container.fullPath).path if container.fullPath else None)
    if not path:
        return None
    return CatalogEntity(
        kind="container",
        service_type=HDFS,
        fqn=model_str(container.fullyQualifiedName),
        entity=container,
        names=(path.rstrip("/") or "/",),
    )


def _hit(name: str, resource: Resource | None) -> bool:
    globs = [v.lower() for v in (resource.values if resource and resource.values else ("*",))]
    found = any(fnmatch.fnmatchcase(name.lower(), g) for g in globs)
    return not found if resource and resource.excludes else found


def _columns(names: list[str], resource: Resource | None) -> list[str] | None:
    whole = resource is None or (not resource.excludes and "*" in resource.values)
    return None if whole else [n for n in names if _hit(n, resource)]


def _hive(policy: RangerPolicy, entity: CatalogEntity) -> Match | None:
    resources = policy.resources
    if "database" not in resources or "table" not in resources:
        return None
    database, table = entity.names
    if not (_hit(database, resources["database"]) and _hit(table, resources["table"])):
        return None
    return Match(entity, _columns(entity.columns, resources.get("column")))


def _hbase(policy: RangerPolicy, entity: CatalogEntity) -> Match | None:
    resources = policy.resources
    if "table" not in resources:
        return None
    namespace, table = entity.names
    candidates = [f"{namespace}:{table}"] + ([table] if namespace == DEFAULT_HBASE_NAMESPACE else [])
    if not any(_hit(c, resources["table"]) for c in candidates):
        return None
    return Match(entity, _columns(entity.columns, resources.get("column-family")))


def _path_hit(path: str, resource: Resource) -> bool:
    found = False
    for value in resource.values:
        pattern = value.rstrip("/") or "/"
        base = pattern.rstrip("*").rstrip("/")
        under = resource.recursive and (pattern == "/" or path.startswith(f"{base}/"))
        found = found or path == pattern or fnmatch.fnmatchcase(path, pattern) or under
    return not found if resource.excludes else found


def _hdfs(policy: RangerPolicy, entity: CatalogEntity) -> Match | None:
    resource = policy.resources.get("path")
    return Match(entity, None) if resource and _path_hit(entity.names[0], resource) else None


MATCHERS = {HIVE: _hive, HBASE: _hbase, HDFS: _hdfs}


def matches(policy: RangerPolicy, service_type: str, entities: list[CatalogEntity]) -> list[Match]:
    """Every entity the policy covers: a `*` policy legitimately covers the whole catalog, so nothing is capped."""
    matcher = MATCHERS.get(service_type)
    return [m for e in entities if matcher and e.service_type == service_type and (m := matcher(policy, e))]
