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
The custom properties Liga entities carry. OpenMetadata silently drops an extension
key no property is registered for, so they are registered before anything is written.
"""

from __future__ import annotations

import traceback
from typing import TYPE_CHECKING

from metadata.generated.schema.api.data.createCustomProperty import (
    CreateCustomPropertyRequest,
)
from metadata.generated.schema.entity.data.container import Container
from metadata.generated.schema.entity.data.pipeline import Pipeline
from metadata.generated.schema.entity.data.table import Table
from metadata.generated.schema.type.basic import EntityName, Markdown
from metadata.ingestion.models.custom_properties import (
    CustomPropertyDataTypes,
    OMetaCustomProperties,
)
from metadata.ingestion.source.pipeline.liga_common.om_mapper import (
    LIGA_SOURCE,
    LIGA_VERSION,
    LOCATION_ID,
    LOCATION_PATH,
)
from metadata.utils.logger import ingestion_logger

if TYPE_CHECKING:
    from metadata.ingestion.ometa.ometa_api import OpenMetadata

logger = ingestion_logger()

LIGA_PROPERTIES = (
    (
        LOCATION_ID,
        CustomPropertyDataTypes.INTEGER,
        (Table, Container),
        "Stable id of the physical location (FNV-1a 64-bit of its location key); joins lineage across pipelines and services.",
    ),
    (
        LOCATION_PATH,
        CustomPropertyDataTypes.STRING,
        (Table, Container),
        "Folder path of the physical location (e.g. /user/ldprod/cdr, no scheme or host); "
        "a Liga-DI / Liga-BSL container is matched to the Liga-HDFS container with the same path.",
    ),
    (
        LIGA_SOURCE,
        CustomPropertyDataTypes.STRING,
        (Table, Container, Pipeline),
        "Liga service that created this entity (Liga-DI:<service> or Liga-BSL:<service>).",
    ),
    (
        LIGA_VERSION,
        CustomPropertyDataTypes.STRING,
        (Pipeline,),
        "Deployed version of the DSL pipeline in the source system.",
    ),
)


def _defined(metadata: OpenMetadata, entity_type: type) -> dict[str, str | None]:
    return {
        prop.get("name"): (prop.get("propertyType") or {}).get("name")
        for prop in metadata.get_entity_custom_properties(entity_type=entity_type) or []
    }


def ensure_liga_properties(metadata: OpenMetadata, properties=LIGA_PROPERTIES) -> list[str]:
    """Register the missing properties (Liga's by default); returns what could not be registered."""
    problems = []
    defined_by_type: dict[type, dict[str, str | None]] = {}
    for name, data_type, entity_types, description in properties:
        for entity_type in entity_types:
            try:
                defined = defined_by_type.setdefault(entity_type, _defined(metadata, entity_type))
                if name not in defined:
                    metadata.create_or_update_custom_property(
                        OMetaCustomProperties(
                            entity_type=entity_type,
                            createCustomPropertyRequest=CreateCustomPropertyRequest(
                                name=EntityName(name),
                                description=Markdown(description),
                                propertyType=metadata.get_property_type_ref(data_type),
                            ),
                        )
                    )
                elif defined[name] != data_type.value:
                    problems.append(f"{entity_type.__name__}.{name} exists as {defined[name]}, not {data_type.value}")
            except Exception as exc:
                logger.debug(traceback.format_exc())
                problems.append(f"{entity_type.__name__}.{name}: {exc}")
    return problems
