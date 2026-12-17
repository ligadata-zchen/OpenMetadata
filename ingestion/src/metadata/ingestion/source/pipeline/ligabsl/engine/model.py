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
#  Copied from ligameta-poc/bsllineage/bsllineage/model.py by scripts/liga/sync_from_poc.py; edit the POC and re-sync.
"""Package / table / column catalog and lineage edges extracted from DI DSL.

The shape mirrors what an OpenMetadata ingestion needs: a container (package),
table-like entities with ordered columns, and lineage edges at both column and
table level.  Nothing here knows about OpenMetadata APIs - emit.py maps this
model onto whatever payload the target needs.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, Iterable, List, Optional, Set, Tuple

# Table kinds.  Values are stable strings used in the emitted JSON.
KIND_SCHEMA = "schema"
KIND_ORIGIN = "origin"
KIND_DESTINATION = "destination"
KIND_CACHE = "cache"
KIND_ENTITY = "entity"
KIND_ENTITY_TABLE = "entityTable"   # `table attribute` nested inside an entity
KIND_STAGE = "stage"
KIND_SEGMENT = "segment"
KIND_PIPELINE = "pipeline"
KIND_TYPE = "type"
KIND_SYSTEM = "system"              # pipeline-provided `_sys_*` attributes


def _jsonable(value) -> bool:
    """Properties may hold parse-tree nodes for later passes; keep those out of JSON."""
    if value is None or isinstance(value, (str, int, float, bool)):
        return True
    if isinstance(value, (list, tuple)):
        return all(_jsonable(v) for v in value)
    if isinstance(value, dict):
        return all(isinstance(k, str) and _jsonable(v) for k, v in value.items())
    return False


@dataclass(frozen=True)
class Location:
    file: str
    line: int

    def as_dict(self) -> dict:
        return {"file": self.file, "line": self.line}


@dataclass
class Column:
    name: str
    data_type: Optional[str] = None
    ordinal: Optional[int] = None
    primary_key: bool = False
    location: Optional[Location] = None
    description: Optional[str] = None
    # set for stage columns declared `local`/`temp`: they do not flow downstream
    local: bool = False
    position: int = 0                  # order of definition, used when no ordinal

    def as_dict(self) -> dict:
        d = {"name": self.name, "dataType": self.data_type}
        if self.ordinal is not None:
            d["ordinalPosition"] = self.ordinal
        if self.primary_key:
            d["primaryKey"] = True
        if self.local:
            d["local"] = True
        if self.description:
            d["description"] = self.description
        if self.location:
            d["location"] = self.location.as_dict()
        return d


@dataclass
class Table:
    """Any DSL object that owns named columns."""
    name: str
    kind: str
    package: str                       # package fqn, "" for top-level defs
    subtype: Optional[str] = None      # fs/hdfs/kafka/jdbc... for origins & dests
    location: Optional[Location] = None
    pipeline: Optional[str] = None     # set for stage tables
    parent: Optional[str] = None       # owning table fqn for entityTable
    columns: Dict[str, Column] = field(default_factory=dict)
    properties: Dict[str, object] = field(default_factory=dict)

    @property
    def fqn(self) -> str:
        parts = [p for p in (self.package, self.pipeline, self.name) if p]
        return ".".join(parts)

    @property
    def key(self) -> str:
        """Unique id.  A schema and a cache may share a name (see the
        ProductMaster pair in lineage.simple.01.dsl), so identity is kind+fqn -
        the same way the compiler prefixes its lineage classes with csh:/org:/
        dst:/stg:."""
        return f"{self.kind}:{self.fqn}"

    def column(self, name: str) -> Optional[Column]:
        return self.columns.get(name.lower())

    def add_column(self, col: Column) -> Column:
        """Add or merge a column; later definitions win for type/ordinal."""
        existing = self.columns.get(col.name.lower())
        if existing is None:
            col.position = len(self.columns) + 1
            self.columns[col.name.lower()] = col
            return col
        if col.data_type and not existing.data_type:
            existing.data_type = col.data_type
        if col.ordinal is not None:
            existing.ordinal = col.ordinal
        if col.primary_key:
            existing.primary_key = True
        if col.location and not existing.location:
            existing.location = col.location
        return existing

    def ordered_columns(self) -> List[Column]:
        """Sparse schemas order by `@n`; everything else keeps definition order."""
        cols = list(self.columns.values())
        if any(c.ordinal is not None for c in cols):
            cols.sort(key=lambda c: (c.ordinal if c.ordinal is not None else 1 << 30,
                                     c.position))
        return cols

    def as_dict(self) -> dict:
        cols = self.ordered_columns()
        d = {
            "id": self.key,
            "fqn": self.fqn,
            "name": self.name,
            "kind": self.kind,
            "package": self.package,
            "columns": [c.as_dict() for c in cols],
        }
        if self.subtype:
            d["subtype"] = self.subtype
        if self.pipeline:
            d["pipeline"] = self.pipeline
        if self.parent:
            d["parent"] = self.parent
        if self.location:
            d["location"] = self.location.as_dict()
        props = {k: v for k, v in self.properties.items()
                 if not k.startswith("_") and _jsonable(v)}
        if props:
            d["properties"] = props
        return d


@dataclass(frozen=True)
class ColumnRef:
    table: str      # Table.key ("kind:fqn"), not the bare fqn
    column: str

    def __str__(self) -> str:
        return f"{self.table}.{self.column}"


@dataclass
class ColumnEdge:
    """`source` column contributes to `target` column."""
    source: ColumnRef
    target: ColumnRef
    pipeline: Optional[str] = None
    stage: Optional[str] = None
    op: Optional[str] = None            # assign/rename/split/json/select/send/...
    location: Optional[Location] = None
    #: the DSL text that derives the target from the source, when there is one -
    #: published as the `function` of an OpenMetadata column mapping
    expr: Optional[str] = None

    def key(self) -> Tuple:
        return (str(self.source), str(self.target), self.pipeline, self.stage, self.op)

    def as_dict(self, fqn=None) -> dict:
        """`fqn` maps a Table.key to its display fqn (Catalog passes one in)."""
        name = fqn or (lambda k: k)
        d = {
            "from": f"{name(self.source.table)}.{self.source.column}",
            "to": f"{name(self.target.table)}.{self.target.column}",
            "fromTable": name(self.source.table),
            "fromTableId": self.source.table,
            "fromColumn": self.source.column,
            "toTable": name(self.target.table),
            "toTableId": self.target.table,
            "toColumn": self.target.column,
        }
        if self.pipeline:
            d["pipeline"] = self.pipeline
        if self.stage:
            d["stage"] = self.stage
        if self.op:
            d["op"] = self.op
        if self.expr:
            d["expr"] = self.expr
        if self.location:
            d["location"] = self.location.as_dict()
        return d


@dataclass
class Package:
    name: str
    base: str = ""
    kind: str = "dataIntegration"       # dataIntegration | function | cache | entity | file
    files: List[str] = field(default_factory=list)

    @property
    def fqn(self) -> str:
        return f"{self.base}.{self.name}" if self.base else self.name

    def as_dict(self) -> dict:
        return {"fqn": self.fqn, "name": self.name, "base": self.base,
                "kind": self.kind, "files": sorted(set(self.files))}


@dataclass
class Diagnostic:
    severity: str          # error | warning
    message: str
    location: Optional[Location] = None

    def as_dict(self) -> dict:
        d = {"severity": self.severity, "message": self.message}
        if self.location:
            d["location"] = self.location.as_dict()
        return d


class Catalog:
    """Everything extracted from one or more DSL files."""

    def __init__(self) -> None:
        self.packages: Dict[str, Package] = {}
        self.tables: Dict[str, Table] = {}          # keyed by lowercase fqn
        self.edges: List[ColumnEdge] = []
        self.diagnostics: List[Diagnostic] = []
        self._edge_keys: Set[Tuple] = set()

    # -- packages -------------------------------------------------------
    def add_package(self, pkg: Package) -> Package:
        existing = self.packages.get(pkg.fqn)
        if existing:
            existing.files.extend(pkg.files)
            return existing
        self.packages[pkg.fqn] = pkg
        return pkg

    # -- tables ---------------------------------------------------------
    def add_table(self, table: Table) -> Table:
        existing = self.tables.get(table.key.lower())
        if existing is not None:
            return existing
        self.tables[table.key.lower()] = table
        return table

    def table(self, key: str) -> Optional[Table]:
        """Look up by Table.key; a bare fqn works when only one kind uses it."""
        hit = self.tables.get(key.lower())
        if hit is not None:
            return hit
        matches = [t for t in self.tables.values() if t.fqn.lower() == key.lower()]
        return matches[0] if len(matches) == 1 else None

    def find_table(self, name: str, kind: Optional[str] = None,
                   package: Optional[str] = None) -> Optional[Table]:
        """Resolve a (possibly unqualified, possibly scoped) DSL name to a table."""
        name_l = name.lower()
        if package and kind:
            hit = self.tables.get(f"{kind}:{package}.{name}".lower())
            if hit is not None:
                return hit
        if kind:
            hit = self.tables.get(f"{kind}:{name}".lower())
            if hit is not None:
                return hit
        cands = [t for t in self.tables.values()
                 if t.name.lower() == name_l and (kind is None or t.kind == kind)]
        if len(cands) > 1 and package:
            in_pkg = [t for t in cands if t.package.lower() == package.lower()]
            if in_pkg:
                cands = in_pkg
        if len(cands) == 1:
            return cands[0]
        # `a.b.C` - match on trailing component within the requested kind
        tail = name_l.rsplit(".", 1)[-1]
        cands = [t for t in self.tables.values()
                 if t.name.lower() == tail and (kind is None or t.kind == kind)
                 and t.fqn.lower().endswith(name_l)]
        return cands[0] if len(cands) == 1 else None

    def tables_of(self, kind: str) -> List[Table]:
        return [t for t in self.tables.values() if t.kind == kind]

    # -- lineage --------------------------------------------------------
    def add_edge(self, edge: ColumnEdge) -> None:
        if edge.source == edge.target:
            return
        k = edge.key()
        if k in self._edge_keys:
            return
        self._edge_keys.add(k)
        self.edges.append(edge)

    def fqn_of(self, key: str) -> str:
        table = self.table(key)
        return table.fqn if table is not None else key

    def table_lineage(self) -> List[dict]:
        """Column edges rolled up to table level, with the column mapping kept."""
        rolled: Dict[Tuple[str, str], Dict[str, object]] = {}
        for e in self.edges:
            if e.source.table == e.target.table:
                continue
            key = (e.source.table, e.target.table)
            entry = rolled.setdefault(key, {
                "from": self.fqn_of(e.source.table), "to": self.fqn_of(e.target.table),
                "fromId": e.source.table, "toId": e.target.table,
                "pipelines": set(), "columns": []})
            if e.pipeline:
                entry["pipelines"].add(e.pipeline)
            entry["columns"].append({"from": e.source.column, "to": e.target.column,
                                     "expr": e.expr, "op": e.op})
        out = []
        for (src, tgt), entry in sorted(rolled.items()):
            out.append({
                "from": entry["from"], "to": entry["to"],
                "fromId": src, "toId": tgt,
                "pipelines": sorted(entry["pipelines"]),
                "columns": entry["columns"],
            })
        return out

    def upstream(self, ref: ColumnRef, kinds: Optional[Iterable[str]] = None,
                 _seen: Optional[Set[str]] = None) -> List[ColumnRef]:
        """Transitive sources of a column, optionally filtered to table kinds."""
        kinds = set(kinds) if kinds else None
        seen = _seen if _seen is not None else set()
        key = str(ref)
        if key in seen:
            return []
        seen.add(key)
        parents = [e.source for e in self.edges if e.target == ref]
        out: List[ColumnRef] = []
        for p in parents:
            tbl = self.table(p.table)
            if kinds is None or (tbl is not None and tbl.kind in kinds):
                out.append(p)
            if kinds is not None:
                out.extend(self.upstream(p, kinds, seen))
        if kinds is None:
            return out
        # de-dup, keep order
        uniq, seen_out = [], set()
        for r in out:
            if str(r) not in seen_out:
                seen_out.add(str(r))
                uniq.append(r)
        return uniq

    def add_diagnostic(self, severity: str, message: str,
                       location: Optional[Location] = None) -> None:
        self.diagnostics.append(Diagnostic(severity, message, location))

    @property
    def errors(self) -> List[Diagnostic]:
        return [d for d in self.diagnostics if d.severity == "error"]

    def as_dict(self) -> dict:
        tables = sorted(self.tables.values(), key=lambda t: (t.kind, t.fqn.lower()))
        edges = sorted(self.edges, key=lambda e: (str(e.target).lower(), str(e.source).lower()))
        return {
            "packages": [p.as_dict() for p in sorted(self.packages.values(), key=lambda p: p.fqn)],
            "tables": [t.as_dict() for t in tables],
            "columnLineage": [e.as_dict(self.fqn_of) for e in edges],
            "tableLineage": self.table_lineage(),
            "diagnostics": [d.as_dict() for d in self.diagnostics],
        }
