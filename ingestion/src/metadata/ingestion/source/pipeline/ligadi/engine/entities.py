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
#  Copied from ligameta-poc/dsllineage/dsllineage/entities.py by scripts/liga/sync_from_poc.py; edit the POC and re-sync.
"""Column lineage inside an entity definition.

Entity attributes are aggregates over the entity's parameters, locals and other
attributes, e.g.

    Parameters are city:String, profit:Float
    Attributes are distCities as distinct city where profit > 1.0

which makes `distCities` depend on the `city` and `profit` parameters.  Those
parameters are in turn bound to pipeline attributes by `update <entity> using
parameters (city = City, ...)`, which lineage.py wires up.
"""
from __future__ import annotations

from typing import Dict, List

from .exprs import collect_refs
from .model import KIND_ENTITY, KIND_ENTITY_TABLE, Catalog, ColumnEdge, ColumnRef, Table


def resolve_entity_lineage(catalog: Catalog) -> None:
    for entity in catalog.tables_of(KIND_ENTITY):
        exprs = entity.properties.get("_attribExprs") or []
        scope = _scope_for(catalog, entity)
        for owner, col, ctx in exprs:
            target = ColumnRef(owner.key, col.name)
            for ref in collect_refs(ctx, skip_selects=False):
                source = _resolve(ref.head, owner, scope)
                if source is None or source == target:
                    continue
                catalog.add_edge(ColumnEdge(source, target, op="entityAttribute",
                                            location=ref.location or col.location))


def _scope_for(catalog: Catalog, entity: Table) -> List[Table]:
    """The entity itself plus its `table attribute` sub-tables."""
    subs = [t for t in catalog.tables_of(KIND_ENTITY_TABLE) if t.parent == entity.key]
    return [entity] + subs


def _resolve(name: str, owner: Table, scope: List[Table]):
    for table in [owner] + [t for t in scope if t is not owner]:
        col = table.column(name)
        if col is not None:
            return ColumnRef(table.key, col.name)
    return None
