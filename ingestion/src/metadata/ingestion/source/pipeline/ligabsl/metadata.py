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
Liga-BSL source: BSL modules, one pipeline per module subfolder.
"""

from metadata.generated.schema.entity.services.connections.pipeline.ligaBSLConnection import (
    LigaBSLConnection as LigaBSLConnectionConfig,
)
from metadata.ingestion.source.pipeline.liga_common.base_source import LigaSourceBase
from metadata.ingestion.source.pipeline.ligabsl.connection import LIGA_BSL_ENGINE


class LigaBSLSource(LigaSourceBase):
    engine = LIGA_BSL_ENGINE
    connection_class = LigaBSLConnectionConfig
