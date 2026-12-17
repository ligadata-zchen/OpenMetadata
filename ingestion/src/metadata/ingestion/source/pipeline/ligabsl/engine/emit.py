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
#  Copied from ligameta-poc/bsllineage/bsllineage/emit.py by scripts/liga/sync_from_poc.py; edit the POC and re-sync.
"""Serialisation of a Catalog.

`to_json_dict` is the native shape (everything we know).
`to_openmetadata` reshapes it for OpenMetadata, routing each DSL object to the
service it belongs in: a landing-zone origin is a file location and becomes a
Container in the storage service, a Hive destination becomes a Table in the
database service, and pipelines go to the pipeline service.  It deliberately
stops at "payload" - omclient.py turns it into API calls.
"""
from __future__ import annotations

import os
import re
from dataclasses import dataclass
from typing import Dict, List, Optional

from .location_identity import compute_location
from .model import (KIND_DESTINATION, KIND_ENTITY, KIND_ENTITY_TABLE, KIND_ORIGIN,
                    KIND_PIPELINE, KIND_SEGMENT, KIND_STAGE, KIND_SYSTEM, Catalog,
                    Table)

# DSL type -> OpenMetadata column dataType.
_TYPE_MAP = {
    "string": "STRING", "int": "INT", "integer": "INT", "long": "BIGINT",
    "float": "FLOAT", "double": "DOUBLE", "boolean": "BOOLEAN", "bool": "BOOLEAN",
    "char": "CHAR", "byte": "BYTEINT", "date": "DATE", "localdate": "DATE",
    "time": "TIME", "localtime": "TIME", "timestamp": "TIMESTAMP",
    "localdatetime": "DATETIME", "zoneddatetime": "TIMESTAMPZ",
    "decimal": "DECIMAL", "bigdecimal": "DECIMAL",
}


def to_json_dict(catalog: Catalog) -> dict:
    return catalog.as_dict()


def om_data_type(dsl_type: Optional[str]) -> str:
    if not dsl_type:
        return "UNKNOWN"
    base = dsl_type.strip()
    if base.endswith("[]") or base.lower().startswith("array"):
        return "ARRAY"
    mapped = _TYPE_MAP.get(base.lower())
    if mapped:
        return mapped
    if "." in base or base[:1].isupper():
        return "STRUCT"
    return "UNKNOWN"


def om_name(part: str) -> str:
    """An OpenMetadata-safe entity name.

    OpenMetadata FQNs are dot separated, so a dot inside a name has to be either
    quoted or removed.  DSL package names (`com.ligadata.diexecsvc.pipelines`),
    stage names (`Pipeline.stage`) and entity sub-tables (`Product.byCity`) all
    contain dots, so they are mapped to underscores and the original is kept as
    the entity's displayName.
    """
    safe = re.sub(r"[^A-Za-z0-9_\- ]", "_", part)
    return safe.strip() or "unnamed"


@dataclass
class ServiceConfig:
    """Which OpenMetadata services the DSL objects are published into.

    An origin that reads a landing zone (`lzFolders`, or `dataFolders` as BSL
    spells it) is a file location, so it becomes a Container in the storage
    service.  A
    destination that writes a Hive table (`hiveConnectionName` / `tableName`)
    becomes a Table in the database service.  Other destinations write files, so
    they are containers too; other origins (jdbc, kafka) are tables.
    """
    database_service: str = "diservice"
    storage_service: str = "diservice_lz"
    pipeline_service: str = "diservice_pipelines"
    database: str = "dsl"
    #: schema used when a destination does not name a `<schema>.<table>`
    default_schema: str = "dsl"
    include_stages: bool = False
    #: schemas, caches, entities and segments are DSL bookkeeping rather than
    #: real data assets - off by default so a live catalog stays clean
    include_dsl_objects: bool = False
    #: column level mapping is only meaningful between two tables
    column_lineage: bool = True


def target_of(table: Table, config: Optional[ServiceConfig] = None) -> str:
    """Where a DSL object belongs: `container` (storage) or `table` (database)."""
    if table.kind == KIND_ORIGIN:
        # lzFolders (DI DSL) and dataFolders (BSL) both mean "reads a folder"
        if table.properties.get("lzFolders") or table.properties.get("dataFolders"):
            return "container"
        return "table"
    if table.kind == KIND_DESTINATION:
        if table.properties.get("hiveConnectionName") or table.properties.get("tableName"):
            return "table"
        return "container" if table.properties.get("saveDataFolder") else "table"
    return "table"


def to_openmetadata(catalog: Catalog, service: Optional[str] = None,
                    database: Optional[str] = None,
                    include_stages: bool = False,
                    pipeline_service: Optional[str] = None,
                    storage_service: Optional[str] = None,
                    config: Optional[ServiceConfig] = None) -> dict:
    """Entities + lineage ready to be created in OpenMetadata."""
    if config is None:
        config = ServiceConfig(include_dsl_objects=True)
        if service:
            config.database_service = service
            config.storage_service = f"{service}_lz"
            config.pipeline_service = service
        if storage_service:
            config.storage_service = storage_service
        if pipeline_service:
            config.pipeline_service = pipeline_service
        if database:
            config.database = database
        config.include_stages = include_stages
    return _Emitter(catalog, config).run()


class _Emitter:
    def __init__(self, catalog: Catalog, config: ServiceConfig):
        self.catalog = catalog
        self.cfg = config
        self.schemas: Dict[str, dict] = {}
        self.tables: List[dict] = []
        self.containers: List[dict] = []
        self.pipelines: List[dict] = []
        self.refs: Dict[str, tuple] = {}      # catalog table key -> (fqn, om type)

    def run(self) -> dict:
        exported = self._exported()
        counts: Dict[tuple, int] = {}
        for table in exported:
            if table.kind == KIND_PIPELINE:
                continue
            counts[(table.package, table.fqn.lower())] = counts.get(
                (table.package, table.fqn.lower()), 0) + 1

        for table in exported:
            if table.kind == KIND_PIPELINE:
                self._pipeline(table)
            elif target_of(table, self.cfg) == "container":
                self._container(table, counts)
            else:
                self._table(table, counts)

        return {
            "services": {
                "database": self.cfg.database_service,
                "storage": self.cfg.storage_service,
                "pipeline": self.cfg.pipeline_service,
            },
            "service": self.cfg.database_service,
            "storageService": self.cfg.storage_service,
            "pipelineService": self.cfg.pipeline_service,
            "database": {
                "name": self.cfg.database,
                "fullyQualifiedName": f"{self.cfg.database_service}.{self.cfg.database}",
                "service": self.cfg.database_service,
            },
            "databaseSchemas": [self.schemas[k] for k in sorted(self.schemas)],
            "tables": self.tables,
            "containers": self.containers,
            "pipelines": self.pipelines,
            "lineage": self._lineage(),
        }

    # -- selection ------------------------------------------------------
    def _exported(self) -> List[Table]:
        keep = []
        for table in sorted(self.catalog.tables.values(),
                            key=lambda t: (t.kind, t.fqn.lower())):
            if table.kind == KIND_SYSTEM:
                continue
            if table.kind == KIND_STAGE and not self.cfg.include_stages:
                continue
            if (table.kind not in (KIND_ORIGIN, KIND_DESTINATION, KIND_PIPELINE)
                    and not self.cfg.include_dsl_objects):
                continue
            keep.append(table)
        return keep

    # -- entities -------------------------------------------------------
    def _unique_name(self, table: Table, counts) -> tuple:
        display = table.name if not table.pipeline else f"{table.pipeline}.{table.name}"
        name = om_name(display)
        if counts.get((table.package, table.fqn.lower()), 0) > 1:
            name = f"{name}_{table.kind}"
        return name, display

    def _ensure_schema(self, name: str, display: Optional[str] = None) -> str:
        fqn = f"{self.cfg.database_service}.{self.cfg.database}.{name}"
        self.schemas.setdefault(name, {
            "name": name,
            "displayName": display or name,
            "fullyQualifiedName": fqn,
            "database": f"{self.cfg.database_service}.{self.cfg.database}",
            "service": self.cfg.database_service,
        })
        return fqn

    def _table(self, table: Table, counts) -> None:
        name, display = self._unique_name(table, counts)
        schema_name = om_name(self.cfg.default_schema)
        schema_display = None
        # a Hive destination names its own `<schema>.<table>`
        table_name = table.properties.get("tableName")
        if isinstance(table_name, str) and table_name:
            parts = [p for p in table_name.split(".") if p]
            name = om_name(parts[-1])
            display = table_name
            if len(parts) > 1:
                # DSLs spell the same hive schema both ways ("flare4_k8" and
                # "Flare4_k8"); hive does not care, but two OpenMetadata schemas
                # would be created, so fold to lower case
                schema_name = om_name(parts[-2]).lower()
                schema_display = parts[-2]
        elif table.kind not in (KIND_ORIGIN, KIND_DESTINATION):
            schema_name = om_name(table.package or self.cfg.default_schema)
            schema_display = table.package or None

        schema_fqn = self._ensure_schema(schema_name, schema_display)
        fqn = f"{schema_fqn}.{name}"
        self.refs[table.key] = (fqn, "table")
        cols = _ordered_columns(table)
        keys = [c for c in cols if c.primary_key]
        composite = len(keys) > 1
        payload = {
            "name": name,
            "displayName": display,
            "fullyQualifiedName": fqn,
            "databaseSchema": schema_fqn,
            "dslFqn": table.fqn,
            "tableType": _table_type(table),
            "dslKind": table.kind,
            "dslSubtype": table.subtype,
            "dslConfig": _promoted_config(table),
            "sourceUrl": _source_url(table),
            "columns": [_column(col, idx, mark_primary_key=not composite)
                        for idx, col in enumerate(cols)],
        }
        payload.update(_location_fields(table))
        if composite:
            # a DSL entity/cache key is routinely several attributes
            payload["tableConstraints"] = [{
                "constraintType": "PRIMARY_KEY",
                "columns": [om_name(c.name) for c in keys],
            }]
        self.tables.append(payload)

    def _container(self, table: Table, counts) -> None:
        name, display = self._unique_name(table, counts)
        fqn = f"{self.cfg.storage_service}.{name}"
        self.refs[table.key] = (fqn, "container")
        folders = (table.properties.get("lzFolders")
                   or table.properties.get("dataFolders")
                   or table.properties.get("saveDataFolder") or [])
        if isinstance(folders, str):
            folders = [folders]
        container_payload = {
            "name": name,
            "displayName": display,
            "fullyQualifiedName": fqn,
            "service": self.cfg.storage_service,
            "prefix": folders[0] if folders else None,
            "paths": list(folders),
            "dslFqn": table.fqn,
            "dslKind": table.kind,
            "dslSubtype": table.subtype,
            "dslConfig": _promoted_config(table),
            "sourceUrl": _source_url(table),
            "columns": [_column(col, idx)
                        for idx, col in enumerate(_ordered_columns(table))],
        }
        container_payload.update(_location_fields(table))
        self.containers.append(container_payload)

    def _pipeline(self, table: Table) -> None:
        name = om_name(table.name)
        fqn = f"{self.cfg.pipeline_service}.{name}"
        self.refs[table.key] = (fqn, "pipeline")
        self.pipelines.append({
            "name": name,
            "displayName": table.name,
            "fullyQualifiedName": fqn,
            "service": self.cfg.pipeline_service,
            "sourceUrl": _source_url(table),
            "tasks": [{"name": om_name(s), "displayName": s}
                      for s in table.properties.get("stages", [])],
            "dslKind": table.subtype,
            "dslFqn": table.fqn,
        })

    # -- lineage --------------------------------------------------------
    def _lineage(self) -> List[dict]:
        out = []
        for entry in self.catalog.table_lineage():
            source = self.refs.get(entry["fromId"])
            target = self.refs.get(entry["toId"])
            if not source or not target:
                continue
            from_fqn, from_type = source
            to_fqn, to_type = target
            if from_fqn == to_fqn:
                continue
            edge = {
                "fromEntity": from_fqn, "fromType": from_type,
                "toEntity": to_fqn, "toType": to_type,
                "pipelines": entry["pipelines"],
                "columnsLineage": [],
            }
            # Column level detail is published for every edge, including the
            # storage -> database hop: a Container carries a dataModel with
            # columns, so both endpoints can be addressed per column.
            if self.cfg.column_lineage:
                by_target: Dict[str, List[str]] = {}
                funcs: Dict[str, set] = {}
                for pair in entry["columns"]:
                    by_target.setdefault(pair["to"], []).append(pair["from"])
                    if pair.get("expr"):
                        funcs.setdefault(pair["to"], set()).add(pair["expr"])
                mappings = []
                for tgt, srcs in sorted(by_target.items()):
                    mapping = {
                        "fromColumns": [f"{from_fqn}.{om_name(c)}"
                                        for c in sorted(set(srcs))],
                        "toColumn": f"{to_fqn}.{om_name(tgt)}",
                    }
                    # how the target is derived, for the UI's column popover
                    exprs = sorted(funcs.get(tgt, ()))
                    if len(exprs) == 1:
                        mapping["function"] = exprs[0]
                    elif exprs:
                        mapping["function"] = " | ".join(exprs)
                    mappings.append(mapping)
                edge["columnsLineage"] = mappings
            out.append(edge)
        return out


def collapse_stage_lineage(catalog: Catalog) -> Catalog:
    """Rewrite lineage so stage columns disappear and sources connect directly.

    OpenMetadata wants origin -> destination edges; the per-stage detail is
    useful for debugging but noisy in a catalog.  This walks each non-stage
    target column back through the stage graph to its nearest non-stage sources.
    """
    from .model import ColumnEdge, ColumnRef

    keep_kinds = {KIND_ORIGIN, KIND_DESTINATION, KIND_ENTITY, KIND_ENTITY_TABLE,
                  "cache", "schema", KIND_SEGMENT}
    collapsed = Catalog()
    collapsed.packages = catalog.packages
    collapsed.tables = catalog.tables
    collapsed.diagnostics = catalog.diagnostics
    for edge in catalog.edges:
        target_table = catalog.table(edge.target.table)
        if target_table is None or target_table.kind not in keep_kinds:
            continue
        for src in catalog.upstream(edge.target, keep_kinds):
            if src == edge.target:
                continue
            # the direct source keeps what the DSL actually said; anything
            # further upstream is reached through other edges, so it is only
            # "derived" and no single expression describes it
            direct = src == edge.source
            collapsed.add_edge(ColumnEdge(
                src, edge.target, pipeline=edge.pipeline,
                op=edge.op if direct else "derived",
                expr=edge.expr if direct else None,
                location=edge.location))
    return collapsed


def _column(col, idx: int, mark_primary_key: bool = True) -> dict:
    """One OpenMetadata column.

    `mark_primary_key` is False for a composite key: OpenMetadata rejects a
    table with `PRIMARY_KEY` on more than one column ("Multiple columns tagged
    with primary key constraints"), so the key moves to `tableConstraints`.
    """
    return {
        "name": om_name(col.name),
        "displayName": col.name,
        "dataType": om_data_type(col.data_type),
        "dataTypeDisplay": col.data_type,
        "ordinalPosition": idx + 1,
        "description": col.description,
        "constraint": "PRIMARY_KEY" if (col.primary_key and mark_primary_key) else None,
    }


def _ordered_columns(table: Table):
    return table.ordered_columns()


def _location_fields(table: Table) -> dict:
    """locationId/locationKind/locationKey, when this object has a locatable
    physical home -- see location_identity.py. Carried as top-level payload
    keys (not folded into dslConfig) so omclient.py can put locationId into
    the entity's own `extension.locationId` custom property, a structured,
    independently re-derivable cross-stage join key, not just description text."""
    loc = compute_location(table)
    if loc is None:
        return {}
    return {"locationId": loc.id, "locationKind": loc.kind, "locationKey": loc.key}


def _promoted_config(table: Table) -> dict:
    """Where an origin reads from / where a destination writes to."""
    from .definitions import DEST_INFO_KEYS, ORIGIN_INFO_KEYS

    from .model import KIND_CACHE
    if table.kind in (KIND_ORIGIN, KIND_CACHE):
        keys = ORIGIN_INFO_KEYS
    else:
        keys = DEST_INFO_KEYS
    return {k: table.properties[k] for k in keys if k in table.properties}


def _table_type(table: Table) -> str:
    if table.kind in (KIND_ENTITY, KIND_ENTITY_TABLE):
        return "Regular"
    if table.kind == "schema":
        return "External"
    return "Regular"


def _source_url(table: Table) -> Optional[str]:
    if table.location is None:
        return None
    return f"{table.location.file.replace(os.sep, '/')}#L{table.location.line}"
