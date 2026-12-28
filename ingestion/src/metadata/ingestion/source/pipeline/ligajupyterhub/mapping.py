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
JupyterHub profiles and servers -> OpenMetadata requests. Pure functions over already-fetched data.

Ported from ligameta-poc ligameta/aifabric/environments.py (catalogue).
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import datetime
from typing import TYPE_CHECKING, Any

from metadata.generated.schema.api.data.createPipeline import CreatePipelineRequest
from metadata.generated.schema.entity.data.pipeline import PipelineStatus, StatusType, Task
from metadata.ingestion.source.liga_aifabric.custom_properties import LIGA_IMAGES
from metadata.ingestion.source.pipeline.liga_common.om_mapper import LIGA_SOURCE

if TYPE_CHECKING:
    from metadata.ingestion.source.pipeline.ligajupyterhub.hub_client import Profile, Server
    from metadata.ingestion.source.pipeline.ligajupyterhub.k8s_client import PullerImages, ServerPod

GPU_IMAGE = re.compile(r"gpu|cuda|nvidia", re.I)
LAST_ACTIVITY = "lastActivity"


@dataclass
class Environment:
    index: int
    slug: str
    display_name: str
    description: str = ""
    default: bool = False
    image: str | None = None
    image_choices: list[str] = field(default_factory=list)
    cpu: float | None = None
    memory: str | None = None
    gpu: int | None = None
    on_spawn_page: bool = True

    @property
    def images(self) -> list[str]:
        return list(dict.fromkeys(i for i in [self.image, *self.image_choices] if i))


def _image_choices(profile: Profile) -> list[str]:
    return [
        option["value"] for options in profile.options.values() for option in options if "/" in (option["value"] or "")
    ]


def build_environments(profiles: list[Profile], puller: PullerImages | None) -> list[Environment]:
    """Spawn profiles joined with the image puller by index; puller slots past the page become placeholders."""
    by_index = puller.by_profile if puller else {}
    environments = []
    for profile in profiles:
        image = by_index.get(profile.index)
        environments.append(
            Environment(
                index=profile.index,
                slug=profile.slug,
                display_name=profile.display_name,
                description=profile.description,
                default=profile.default,
                image=image,
                image_choices=_image_choices(profile),
                cpu=profile.cpu,
                memory=profile.memory,
                gpu=profile.gpu or (1 if image and GPU_IMAGE.search(image) else None),
            )
        )
    for index in sorted(i for i in by_index if i >= len(profiles)):
        image = by_index[index]
        environments.append(
            Environment(
                index=index,
                slug=f"profile-{index}",
                display_name=f"{image.rsplit('/', 1)[-1]} (profile {index})",
                image=image,
                gpu=1 if GPU_IMAGE.search(image) else None,
                on_spawn_page=False,
            )
        )
    return environments


def environment_of(server: Server, image: str | None, environments: list[Environment]) -> Environment | None:
    """The profile a server was started from: its profile slug, else its image."""
    by_slug = next((e for e in environments if server.profile and e.slug == server.profile), None)
    return by_slug or next((e for e in environments if image and image in e.images), None)


def environment_request(
    environment: Environment, service: str, spawn_url: str, liga_source: str
) -> CreatePipelineRequest:
    resources = ", ".join(
        part
        for part in (
            f"{environment.cpu:g} CPU" if environment.cpu else "",
            f"{environment.memory} memory" if environment.memory else "",
            f"{environment.gpu} GPU" if environment.gpu else "",
        )
        if part
    )
    description = "\n\n".join(
        part
        for part in (
            environment.description or f"JupyterHub profile `{environment.display_name}`.",
            f"**Image:** `{environment.image}`" + (" (pre-pulled)" if environment.image else "")
            if environment.image
            else "",
            ("**Image choices:** " + ", ".join(f"`{i}`" for i in environment.image_choices))
            if environment.image_choices
            else "",
            f"**Resources:** {resources}" if resources else "",
            "**Default profile** of the spawn page." if environment.default else "",
            "" if environment.on_spawn_page else "Not on the spawn page of the configured hub account.",
        )
        if part
    )
    extension: dict[str, Any] = {LIGA_SOURCE: liga_source}
    if environment.images:
        extension[LIGA_IMAGES] = ", ".join(environment.images)
    return CreatePipelineRequest(
        name=environment.slug,
        displayName=environment.display_name,
        description=description,
        service=service,
        tasks=[Task(name="notebook-server", displayName="Notebook server", taskType="jupyter")],
        sourceUrl=spawn_url,
        extension=extension,
    )


def epoch_millis(value: str | None) -> int | None:
    """JupyterHub ISO timestamps ('2026-12-28T10:00:00.123456Z') -> epoch milliseconds."""
    if not value:
        return None
    try:
        return int(datetime.fromisoformat(value.replace("Z", "+00:00")).timestamp() * 1000)
    except ValueError:
        return None


def execution_id(server: Server) -> str:
    return f"{server.user}/{server.name}/{server.started}"


def server_status(server: Server, pod: ServerPod | None, image: str | None) -> PipelineStatus | None:
    """A running (or spawning) user server as a Pending run of its environment; None without a start time."""
    started = epoch_millis(server.started)
    if started is None:
        return None
    parameters = {
        "user": server.user,
        "server": server.name,
        LAST_ACTIVITY: server.last_activity,
        "image": image,
        "spawning": server.pending,
        "node": pod.node if pod else None,
        "cpuLimit": pod.cpu_limit if pod else None,
        "memoryLimit": pod.memory_limit if pod else None,
        "gpu": pod.gpu if pod else None,
    }
    return PipelineStatus(
        timestamp=started,
        startTime=started,
        executionStatus=StatusType.Pending,
        executionId=execution_id(server),
        parameters={k: v for k, v in parameters.items() if v} or None,
    )


def stopped_status(previous: PipelineStatus) -> PipelineStatus:
    """A run recorded while its server was up, closed once the server is gone (ended at its last activity)."""
    parameters = previous.parameters or {}
    return PipelineStatus.model_validate(
        {
            **previous.model_dump(exclude_none=True),
            "executionStatus": StatusType.Successful,
            "endTime": epoch_millis(parameters.get(LAST_ACTIVITY)),
        }
    )
