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
Liga-BSL connection: the BSL engine and the BSL source (mounted volume, BSL API later).
"""

from metadata.generated.schema.entity.services.connections.pipeline.ligaBSLConnection import (
    LigaBSLConnection as LigaBSLConnectionConfig,
)
from metadata.generated.schema.entity.services.connections.pipeline.ligaBSLConnection import ModuleMode
from metadata.ingestion.source.pipeline.liga_common.connection import LigaConnectionBase
from metadata.ingestion.source.pipeline.liga_common.engine import LigaEngine
from metadata.ingestion.source.pipeline.ligabsl.engine import build, emit, envvars

LIGA_BSL_ENGINE = LigaEngine(label="Liga-BSL", build=build, emit=emit, envvars=envvars)


class LigaBSLConnection(LigaConnectionBase):
    service_connection: LigaBSLConnectionConfig
    engine = LIGA_BSL_ENGINE

    def is_per_module(self) -> bool:
        return self.service_connection.moduleMode != ModuleMode.singleUnit
