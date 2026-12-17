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
#  Copied from ligameta-poc/dsllineage/dsllineage/build.py by scripts/liga/sync_from_poc.py; edit the POC and re-sync.
"""Top level: DSL files in, Catalog (packages/tables/columns/lineage) out."""
from __future__ import annotations

from typing import Iterable, List

from .definitions import DefinitionExtractor
from .model import KIND_CACHE, KIND_SCHEMA, Catalog, Column
from .parse import parse_file, parse_text


def build_catalog(paths: Iterable[str], strict: bool = False) -> Catalog:
    """Parse and analyse a set of DSL files as one unit.

    Definitions may reference each other across files (pipelines routinely live
    in a different file from their origins), so every file is parsed before any
    pipeline body is analysed.
    """
    catalog = Catalog()
    extractor = DefinitionExtractor(catalog)
    for path in paths:
        extractor.add(parse_file(path))
    _finish(catalog, extractor, strict)
    return catalog


def build_catalog_from_text(sources: Iterable[tuple], strict: bool = False) -> Catalog:
    """Same as build_catalog but for (filename, text) pairs - used by the tests."""
    catalog = Catalog()
    extractor = DefinitionExtractor(catalog)
    for name, text in sources:
        extractor.add(parse_text(text, name))
    _finish(catalog, extractor, strict)
    return catalog


def _finish(catalog: Catalog, extractor: DefinitionExtractor, strict: bool) -> None:
    from .entities import resolve_entity_lineage
    from .lineage import analyse_pipelines

    _link_schema_refs(catalog, extractor)
    resolve_entity_lineage(catalog)
    analyse_pipelines(catalog, extractor.result)
    if strict and catalog.errors:
        raise ValueError("; ".join(d.message for d in catalog.errors[:5]))


def _link_schema_refs(catalog: Catalog, extractor: DefinitionExtractor) -> None:
    """Copy columns from a schema (or cache) into the origin/dest/cache using it."""
    for table, schema_name, location in extractor.result.schema_refs:
        source = (catalog.find_table(schema_name, KIND_SCHEMA, table.package)
                  or catalog.find_table(schema_name, KIND_CACHE, table.package))
        if source is None:
            catalog.add_diagnostic(
                "warning",
                f"{table.kind} '{table.fqn}' references unknown schema '{schema_name}'",
                location)
            continue
        table.properties["schema"] = source.fqn
        for col in source.columns.values():
            table.add_column(Column(
                name=col.name, data_type=col.data_type, ordinal=col.ordinal,
                primary_key=col.primary_key, location=col.location,
                description=col.description))
