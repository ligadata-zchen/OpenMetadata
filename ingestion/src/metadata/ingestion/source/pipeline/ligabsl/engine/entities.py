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
#  Copied from ligameta-poc/bsllineage/bsllineage/entities.py by scripts/liga/sync_from_poc.py; edit the POC and re-sync.
"""Column lineage inside an entity definition.

Entity attributes are aggregates over the entity's parameters, locals and other
attributes, e.g.

    Parameters are city:String, profit:Float
    Attributes are distCities as distinct city where profit > 1.0

which makes `distCities` depend on the `city` and `profit` parameters.  Those
parameters are in turn bound to pipeline attributes by `update <entity> using
parameters (city = City, ...)`, which lineage.py wires up.

Reference data is read through a cache object:

    Temp obj  = select cache object from <cache> where cbn == bank_cbn_tmp
    Temp code = obj.bank_code

`obj` is an attribute of the entity, so resolving `obj.bank_code` by its head
alone would stop at `obj` and the cache column would never be credited - the
dimension attributes would appear to come from nowhere.  _bind_cache_objects()
records what each such attribute is bound to so the dotted reference resolves
into the cache itself.
"""
from __future__ import annotations

from typing import Dict, List, Optional

from .exprs import collect_refs, find_selects, select_parts
from .parse import text_of
from .model import (KIND_CACHE, KIND_ENTITY, KIND_ENTITY_TABLE, KIND_SCHEMA, Catalog,
                    Column, ColumnEdge, ColumnRef, Table)


def resolve_entity_lineage(catalog: Catalog) -> None:
    for entity in catalog.tables_of(KIND_ENTITY):
        exprs = entity.properties.get("_attribExprs") or []
        scope = _scope_for(catalog, entity)
        bound = _bind_cache_objects(catalog, entity, exprs)
        _link_group_keys(catalog, entity, scope)
        for owner, col, ctx in exprs:
            target = ColumnRef(owner.key, col.name)
            expr = _expr_text(ctx)
            owner_scope = _resolution_order(entity, owner,
                                            scope + _from_tables(catalog, owner))
            for ref in collect_refs(ctx, skip_selects=False):
                source, op = None, "entityAttribute"
                if ref.tail:
                    ref_table = bound.get(ref.head.lower())
                    if ref_table is not None:
                        source = _reference_column(ref_table, ref.tail)
                        op = "cacheLookup"
                if source is None:
                    source = _resolve(ref.head, owner_scope)
                if source is None or source == target:
                    continue
                catalog.add_edge(ColumnEdge(source, target, op=op, expr=expr,
                                            location=ref.location or col.location))
            # `x = select <cols> from <cache> where ...` reads the cache directly
            for sel in find_selects(ctx):
                _select_sources(catalog, entity, sel, target, col)


def _expr_text(ctx) -> Optional[str]:
    """The defining expression, collapsed to one line for a lineage annotation."""
    raw = text_of(ctx)
    if not raw:
        return None
    flat = " ".join(raw.split())
    return flat[:497] + "..." if len(flat) > 500 else flat


def _bind_cache_objects(catalog: Catalog, entity: Table, exprs) -> Dict[str, Table]:
    """attribute name -> the reference table it holds, for `select cache object`."""
    bound: Dict[str, Table] = {}
    for _owner, col, ctx in exprs:
        for sel in find_selects(ctx):
            parts = select_parts(sel)
            if not parts.get("cache_object"):
                continue
            table = _reference_table(catalog, parts.get("source"), entity)
            if table is not None:
                bound[col.name.lower()] = table
    return bound


def _select_sources(catalog: Catalog, entity: Table, sel, target: ColumnRef,
                    col) -> None:
    """Edges for the projection form: `select a, b from <cache> where ...`."""
    parts = select_parts(sel)
    if not parts or parts.get("cache_object"):
        return
    table = _reference_table(catalog, parts.get("source"), entity, create=False)
    if table is None:
        return
    for proj in parts["projections"]:
        for ref in collect_refs(proj):
            src_col = table.column(ref.tail or ref.head)
            if src_col is None:
                continue
            source = ColumnRef(table.key, src_col.name)
            if source != target:
                catalog.add_edge(ColumnEdge(source, target, op="cacheLookup",
                                            expr=_expr_text(sel),
                                            location=ref.location or col.location))


def _reference_table(catalog: Catalog, name: Optional[str], entity: Table,
                     create: bool = True) -> Optional[Table]:
    """The cache / dimension / lookup table a name refers to.

    BSL names these fully qualified (`com.mtn.ucl.vas.Pkg.vp_mod_banks`), so try
    an exact fqn match before the usual lookup.  A reference to a cache that no
    file in this run defines is still a real table - create a stub for it rather
    than dropping the lineage, and record that it was inferred.
    """
    if not name:
        return None
    want = name.lower()
    for kind in (KIND_CACHE, KIND_ENTITY_TABLE, KIND_ENTITY, KIND_SCHEMA):
        for table in catalog.tables_of(kind):
            if table.fqn.lower() == want:
                return table
    for kind in (KIND_CACHE, KIND_ENTITY_TABLE, KIND_ENTITY, KIND_SCHEMA):
        hit = catalog.find_table(name, kind, entity.package)
        if hit is not None:
            return hit
    if not create:
        return None
    package, _, bare = name.rpartition(".")
    stub = catalog.add_table(Table(name=bare or name, kind=KIND_CACHE,
                                   package=package or entity.package,
                                   location=entity.location))
    if "inferred" not in stub.properties:
        stub.properties["inferred"] = True
        catalog.add_diagnostic(
            "warning",
            f"cache '{name}' is read by entity '{entity.fqn}' but never defined; "
            "created from its usage", entity.location)
    return stub


def _reference_column(table: Table, name: str) -> ColumnRef:
    """A column of a reference table, added when the definition omits it."""
    col = table.column(name)
    if col is None:
        col = table.add_column(Column(name=name, location=table.location,
                                      description="read by an entity lookup"))
    return ColumnRef(table.key, col.name)


def _scope_for(catalog: Catalog, entity: Table) -> List[Table]:
    """The entity itself plus its `table attribute` sub-tables."""
    subs = [t for t in catalog.tables_of(KIND_ENTITY_TABLE) if t.parent == entity.key]
    return [entity] + subs


def _from_tables(catalog: Catalog, owner: Table) -> List[Table]:
    """Tables named by BSL's `... from <table> [join <table>]` clauses.

    Those attributes read columns of another table rather than of the entity, so
    the named tables join the resolution scope for the attributes that use them.
    """
    out: List[Table] = []
    for name in owner.properties.get("_fromTables") or []:
        for kind in (KIND_ENTITY_TABLE, KIND_ENTITY, KIND_CACHE, KIND_SCHEMA):
            hit = catalog.find_table(name, kind, owner.package)
            if hit is not None:
                out.append(hit)
                break
    return out


def _resolution_order(entity: Table, owner: Table, scope: List[Table]) -> List[Table]:
    """Where to look up a name used by `owner`, most specific first.

    Inside a `table attribute` the parent entity comes first: those attributes
    aggregate the entity's rows, so `date_key = max(date_key)` means the
    entity's date_key, not the aggregate being defined.  Resolving to the
    sub-table would make it a self-reference and drop the edge entirely.
    """
    order = [entity, owner] if owner is not entity else [owner]
    return order + [t for t in scope if t not in order]


def _link_group_keys(catalog: Catalog, entity: Table, scope: List[Table]) -> None:
    """A `table attribute`'s primary key is its group-by, taken from the entity.

    Those columns are declared in `with primary key (...)` rather than by an
    expression, so nothing else would give them an upstream.
    """
    for sub_table in scope:
        if sub_table is entity:
            continue
        for col in sub_table.columns.values():
            if not col.primary_key:
                continue
            parent_col = entity.column(col.name)
            if parent_col is None:
                continue
            catalog.add_edge(ColumnEdge(
                ColumnRef(entity.key, parent_col.name),
                ColumnRef(sub_table.key, col.name),
                op="groupKey", location=col.location or sub_table.location))


def _resolve(name: str, scope: List[Table]):
    for table in scope:
        col = table.column(name)
        if col is not None:
            return ColumnRef(table.key, col.name)
    return None
