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
pipelines of one, the folders and DSL files of the mounted volume, or the top-level
BSLs of the BSL Designer; and the text of
one DSL to preview. Runs on the ingestion runner, which is the only place that reaches
Flare and the volume. Never returns credentials or environment variable values: a
preview is the DSL as stored, with its ${VAR} placeholders unresolved.
"""

from __future__ import annotations

from fnmatch import fnmatch
from typing import TYPE_CHECKING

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
    BslDesigner,
)
from metadata.generated.schema.entity.services.connections.pipeline.liga.flareSource import (
    Flare4Api,
)
from metadata.generated.schema.entity.services.connections.pipeline.liga.volumeSource import (
    MountedVolume,
)
from metadata.ingestion.source.pipeline.liga_common.bsl_client import BslDesignerClient, BslDesignerError
from metadata.ingestion.source.pipeline.liga_common.flare_client import FlareClient, FlareError
from metadata.ingestion.source.pipeline.liga_common.volume import (
    DEFAULT_LIST_LIMIT,
    VolumePathError,
    list_folder,
    resolve_under,
    volume_root,
)

if TYPE_CHECKING:
    import requests

# characters; the UI's text previewer (MAX_PREVIEW_TEXT_CHARS) shows at most this many
PREVIEW_LIMIT = 100_000


class BrowseError(ValueError):
    """The request cannot be answered for this source."""


def _environments(source: Flare4Api, session: requests.Session | None) -> list[BrowseItem]:
    return [
        BrowseItem(
            id=env.id, name=env.name, kind=Kind.environment, status=env.status, description=env.description or None
        )
        for env in FlareClient(source, session).environments()
    ]


def _pipelines(source: Flare4Api, session: requests.Session | None) -> list[BrowseItem]:
    if not source.environment:
        raise BrowseError("Pick an environment first")
    client = FlareClient(source, session)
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


def _bsls(source: BslDesigner, session: requests.Session | None) -> list[BrowseItem]:
    return [
        BrowseItem(id=b.id, name=b.name, kind=Kind.bsl, version=str(b.version), description=b.description)
        for b in BslDesignerClient(source, session).bsls()
    ]


def _listing(request: LigaSourceBrowseRequest, session: requests.Session | None) -> tuple[list[BrowseItem], bool]:
    source = request.connection.config.dslSource
    action = request.action
    if action == BrowseAction.LIST_BSLS and isinstance(source, BslDesigner):
        return _bsls(source, session), False
    if action == BrowseAction.LIST_FOLDER and isinstance(source, MountedVolume):
        return _folder(source, request.path or "")
    if action == BrowseAction.LIST_ENVIRONMENTS and isinstance(source, Flare4Api):
        return _environments(source, session), False
    if action == BrowseAction.LIST_PIPELINES and isinstance(source, Flare4Api):
        return _pipelines(source, session), False
    raise BrowseError(f"{action.value} is not available for a {type(source).__name__} source")


def _clipped(text: str) -> tuple[str, bool]:
    return text[:PREVIEW_LIMIT], len(text) > PREVIEW_LIMIT


def _preview_file(source: MountedVolume, path: str) -> tuple[str, bool]:
    pattern = source.filePattern or "*.dsl"
    target = resolve_under(volume_root(source.rootPath), path)
    # Only DSL files: the root also holds envVars.json, whose values must not reach the browser.
    if not target.is_file() or not fnmatch(target.name, pattern):
        raise BrowseError(f"[{path}] is not a DSL file ({pattern})")
    with target.open(encoding="utf-8", errors="replace") as dsl:
        return _clipped(dsl.read(PREVIEW_LIMIT + 1))


def _preview_pipeline(source: Flare4Api, name: str, session: requests.Session | None) -> tuple[str, bool]:
    if not source.environment:
        raise BrowseError("Pick an environment first")
    client = FlareClient(source, session)
    env = client.environment(source.environment)
    pipeline = next((p for p in client.pipelines(env) if p.name == name), None)
    if pipeline is None:
        raise BrowseError(f"Pipeline [{name}] is not deployed in {env.name}")
    return _clipped(client.dsl(pipeline, env))


def _preview_bsl(source: BslDesigner, name: str, session: requests.Session | None) -> tuple[str, bool]:
    client = BslDesignerClient(source, session)
    bsl = next((b for b in client.bsls() if b.name == name), None)
    if bsl is None:
        raise BrowseError(f"BSL [{name}] is not in the BSL Designer")
    return _clipped("\n".join(f"// {f.name}\n{f.text.rstrip()}\n" for f in client.files(bsl)))


def _preview(request: LigaSourceBrowseRequest, session: requests.Session | None) -> tuple[str, bool]:
    source = request.connection.config.dslSource
    if not request.path:
        raise BrowseError("Pick a DSL to preview")
    if isinstance(source, MountedVolume):
        return _preview_file(source, request.path)
    if isinstance(source, Flare4Api):
        return _preview_pipeline(source, request.path, session)
    return _preview_bsl(source, request.path, session)


def browse(request: LigaSourceBrowseRequest, session: requests.Session | None = None) -> LigaSourceBrowseResponse:
    """`session` is the HTTP session Flare / BSL Designer calls go through (tests pass a fake one)."""
    try:
        if request.action == BrowseAction.PREVIEW:
            content, truncated = _preview(request, session)
            return LigaSourceBrowseResponse(items=[], content=content, truncated=truncated)
        items, truncated = _listing(request, session)
        return LigaSourceBrowseResponse(items=items[:DEFAULT_LIST_LIMIT], truncated=truncated)
    except (BrowseError, BslDesignerError, FlareError, VolumePathError) as exc:
        return LigaSourceBrowseResponse(items=[], error=str(exc))
