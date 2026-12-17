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
What the Liga service form offers to pick from: Flare environments, the deployed
pipelines of one, or the folders and DSL files of the mounted volume. Runs on the
ingestion runner, which is the only place that reaches Flare and the volume.
Never returns credentials or environment variable values.
"""

from __future__ import annotations

from metadata.generated.schema.entity.automations.ligaSourceBrowseRequest import (
    BrowseAction,
    LigaSourceBrowseRequest,
)
from metadata.generated.schema.entity.automations.response.ligaSourceBrowseResponse import (
    BrowseItem,
    Kind,
    LigaSourceBrowseResponse,
)
from metadata.generated.schema.entity.services.connections.pipeline.liga.bslApiSource import (
    BslApi,
)
from metadata.generated.schema.entity.services.connections.pipeline.liga.flareSource import (
    Flare4Api,
)
from metadata.generated.schema.entity.services.connections.pipeline.liga.volumeSource import (
    MountedVolume,
)
from metadata.ingestion.source.pipeline.liga_common.fetchers import BSL_API_UNAVAILABLE
from metadata.ingestion.source.pipeline.liga_common.flare_client import FlareClient, FlareError
from metadata.ingestion.source.pipeline.liga_common.volume import (
    DEFAULT_LIST_LIMIT,
    VolumePathError,
    list_folder,
    volume_root,
)


class BrowseError(ValueError):
    """The request cannot be answered for this source."""


def _environments(source: Flare4Api) -> list[BrowseItem]:
    return [
        BrowseItem(
            id=env.id, name=env.name, kind=Kind.environment, status=env.status, description=env.description or None
        )
        for env in FlareClient(source).environments()
    ]


def _pipelines(source: Flare4Api) -> list[BrowseItem]:
    if not source.environment:
        raise BrowseError("Pick an environment first")
    client = FlareClient(source)
    return [
        BrowseItem(
            id=p.name,
            name=p.name,
            kind=Kind.pipeline,
            version=p.version,
            status=p.status,
            description=p.description or None,
        )
        for p in client.pipelines(client.environment(source.environment))
    ]


def _folder(source: MountedVolume, path: str) -> tuple[list[BrowseItem], bool]:
    entries, truncated = list_folder(volume_root(source.rootPath), path or "", source.filePattern or "*.dsl")
    items = [
        BrowseItem(
            id=entry.path,
            name=entry.name,
            kind=Kind.folder if entry.is_dir else Kind.file,
            path=entry.path,
            dslFileCount=entry.dsl_file_count if entry.is_dir else None,
        )
        for entry in entries
    ]
    return items, truncated


def _listing(request: LigaSourceBrowseRequest) -> tuple[list[BrowseItem], bool]:
    source = request.connection.config.dslSource
    action = request.action
    if isinstance(source, BslApi):
        raise BrowseError(BSL_API_UNAVAILABLE)
    if action == BrowseAction.LIST_FOLDER and isinstance(source, MountedVolume):
        return _folder(source, request.path or "")
    if action == BrowseAction.LIST_ENVIRONMENTS and isinstance(source, Flare4Api):
        return _environments(source), False
    if action == BrowseAction.LIST_PIPELINES and isinstance(source, Flare4Api):
        return _pipelines(source), False
    raise BrowseError(f"{action.value} is not available for a {type(source).__name__} source")


def browse(request: LigaSourceBrowseRequest) -> LigaSourceBrowseResponse:
    try:
        items, truncated = _listing(request)
        return LigaSourceBrowseResponse(items=items[:DEFAULT_LIST_LIMIT], truncated=truncated)
    except (BrowseError, FlareError, VolumePathError) as exc:
        return LigaSourceBrowseResponse(items=[], error=str(exc))
