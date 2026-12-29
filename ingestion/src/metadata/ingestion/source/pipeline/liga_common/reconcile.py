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
Exists -> update, else create, for the tables and containers a Liga service publishes.

An entity Liga-DI or Liga-BSL created (extension.ligaSource `Liga-DI:` / `Liga-BSL:`) is
fully updated. An entity another connector owns (a Hive table, an S3 container, a Liga-HDFS
container) only gets its locationId, locationPath and the locationId line of its description,
unless the service opts in to updating its columns. Every change is a JSON patch, so OpenMetadata versions it
and an unchanged entity produces an empty patch and no new version.
"""

from __future__ import annotations

import html
import re
from dataclasses import dataclass
from typing import Any

from metadata.generated.schema.entity.data.container import Container
from metadata.generated.schema.entity.data.table import Table
from metadata.generated.schema.type.basic import EntityExtension, Markdown
from metadata.ingestion.models.patch_request import PatchRequest
from metadata.ingestion.source.pipeline.liga_common.om_mapper import (
    CONTAINER,
    LIGA_SOURCE,
    LOCATION_ID,
    LOCATION_PATH,
    LigaAsset,
)
from metadata.utils.logger import ingestion_logger

logger = ingestion_logger()

LOCATION_LINE = re.compile(r"^- locationId: .*$", re.MULTILINE)
# Liga connectors whose DSL entities Liga-DI / Liga-BSL fully update; Liga-HDFS / Liga-HBase entities are foreign.
DSL_SOURCES = ("Liga-DI:", "Liga-BSL:")
MANAGED_TABLE_FIELDS = ("displayName", "description", "sourceUrl", "tableType", "columns", "tableConstraints")
MANAGED_CONTAINER_FIELDS = ("displayName", "description", "sourceUrl", "prefix", "dataModel")


@dataclass(frozen=True)
class ReconcileOptions:
    update_foreign_columns: bool = False
    location_overwrite: bool = False


def entity_class(asset: LigaAsset) -> type[Table] | type[Container]:
    return Container if asset.kind == CONTAINER else Table


def extension_of(entity: Any) -> dict:
    extension = getattr(entity, "extension", None)
    value = getattr(extension, "root", extension)
    return dict(value) if isinstance(value, dict) else {}


def is_liga_managed(entity: Any) -> bool:
    return str(extension_of(entity).get(LIGA_SOURCE) or "").startswith(DSL_SOURCES)


def merge_location_description(text: str | None, line: str) -> str:
    """Replace the `- locationId:` line, or append it (omclient.merge_location_ops)."""
    current = html.unescape(text or "")
    if LOCATION_LINE.search(current):
        return LOCATION_LINE.sub(lambda _m: line, current, count=1)
    return f"{current.rstrip()}\n{line}" if current.strip() else line


def merged_extension(entity: Any, asset: LigaAsset, options: ReconcileOptions, managed: bool) -> dict:
    """The entity's extension with this asset's locationId (and ligaSource when managed).

    A different locationId already on the entity is kept unless overwrite is on.
    """
    extension = extension_of(entity)
    wanted = extension_of(asset.request)
    current = extension.get(LOCATION_ID)
    # The same folder found by path: its own locationId (e.g. Liga-HDFS's) stays without a conflict.
    same_path = asset.location_path is not None and extension.get(LOCATION_PATH) == asset.location_path
    if asset.location_path is not None and extension.get(LOCATION_PATH) is None:
        extension[LOCATION_PATH] = asset.location_path
    if asset.location_id is not None:
        if current is None or options.location_overwrite:
            extension[LOCATION_ID] = asset.location_id
        elif int(current) != int(asset.location_id) and not same_path:
            logger.warning(
                f"{asset.fqn} keeps locationId {current}; the DSL computes {asset.location_id}"
                " (enable Overwrite locationId to replace it)"
            )
    if managed:
        extension[LIGA_SOURCE] = wanted[LIGA_SOURCE]
    return extension


def _managed_update(entity: Any, asset: LigaAsset) -> dict:
    fields = MANAGED_CONTAINER_FIELDS if asset.kind == CONTAINER else MANAGED_TABLE_FIELDS
    return {f: getattr(asset.request, f) for f in fields if getattr(asset.request, f, None) is not None}


def _foreign_update(entity: Any, asset: LigaAsset, options: ReconcileOptions) -> dict:
    update: dict = {}
    if asset.location_line:
        update["description"] = Markdown(merge_location_description(_markdown(entity.description), asset.location_line))
    if options.update_foreign_columns:
        column_field = "dataModel" if asset.kind == CONTAINER else "columns"
        if getattr(asset.request, column_field, None) is not None:
            update[column_field] = getattr(asset.request, column_field)
    return update


def _markdown(value: Any) -> str | None:
    return getattr(value, "root", value)


def reconcile(existing: Any | None, asset: LigaAsset, options: ReconcileOptions) -> Any:
    """The record to sink for an asset: its create request, or a patch of the existing entity."""
    if existing is None:
        return asset.request
    managed = is_liga_managed(existing)
    update = _managed_update(existing, asset) if managed else _foreign_update(existing, asset, options)
    update["extension"] = EntityExtension(merged_extension(existing, asset, options, managed))
    return PatchRequest(
        original_entity=existing,
        new_entity=existing.model_copy(update=update),
        override_metadata=True,
    )


def follow_up_patch(created: Any | None, asset: LigaAsset, options: ReconcileOptions) -> PatchRequest | None:
    """After a create, make sure locationId and the description landed.

    The POC found OpenMetadata 2.0.1 dropping `extension` from create PUTs and keeping an
    older description; a patch of whatever is missing is empty when the create kept both.
    """
    if created is None:
        return None
    update = {
        "description": asset.request.description,
        "extension": EntityExtension(merged_extension(created, asset, options, managed=True)),
    }
    candidate = created.model_copy(update=update)
    changed = extension_of(candidate) != extension_of(created) or _markdown(candidate.description) != _markdown(
        created.description
    )
    return PatchRequest(original_entity=created, new_entity=candidate, override_metadata=True) if changed else None
