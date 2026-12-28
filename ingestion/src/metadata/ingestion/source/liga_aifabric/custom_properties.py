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
The custom properties AI Fabric entities carry (registered before anything is written,
since OpenMetadata silently drops an extension key no property is registered for).
"""

from __future__ import annotations

from metadata.generated.schema.entity.data.mlmodel import MlModel
from metadata.generated.schema.entity.data.pipeline import Pipeline
from metadata.ingestion.models.custom_properties import CustomPropertyDataTypes
from metadata.ingestion.source.pipeline.liga_common.om_mapper import LIGA_SOURCE

LIGA_IMAGES = "ligaImages"

AIFABRIC_PROPERTIES = (
    (
        LIGA_SOURCE,
        CustomPropertyDataTypes.STRING,
        (MlModel, Pipeline),
        "Liga service that created this entity (Liga-MLflow:<service> or Liga-JupyterHub:<service>).",
    ),
    (
        LIGA_IMAGES,
        CustomPropertyDataTypes.STRING,
        (Pipeline,),
        "Notebook image(s) of a JupyterHub environment, comma separated; matches MLflow runs to their environment.",
    ),
)
