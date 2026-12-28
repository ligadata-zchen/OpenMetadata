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
Liga-JupyterHub source: one pipeline per spawn profile (a notebook environment, with its images in
`ligaImages` for Liga-MLflow's environment -> experiment lineage) and one run per user server start.

Runs are recorded Pending while the server is up; a later run closes them (Successful, ended at
the server's last activity) once the server is gone, since the hub keeps no history of stopped servers.
"""

from __future__ import annotations

import time
import traceback
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any

from metadata.generated.schema.entity.data.pipeline import Pipeline, StatusType
from metadata.generated.schema.entity.services.connections.pipeline.ligaJupyterHubConnection import (
    LigaJupyterHubConnection,
)
from metadata.generated.schema.entity.services.ingestionPipelines.status import StackTraceError
from metadata.generated.schema.metadataIngestion.workflow import Source as WorkflowSource
from metadata.ingestion.api.models import Either
from metadata.ingestion.api.steps import InvalidSourceException
from metadata.ingestion.models.pipeline_status import OMetaPipelineStatus
from metadata.ingestion.source.liga_aifabric.custom_properties import AIFABRIC_PROPERTIES
from metadata.ingestion.source.pipeline.liga_common.custom_properties import ensure_liga_properties
from metadata.ingestion.source.pipeline.ligajupyterhub.hub_client import HubError
from metadata.ingestion.source.pipeline.ligajupyterhub.k8s_client import KubernetesError
from metadata.ingestion.source.pipeline.ligajupyterhub.mapping import (
    Environment,
    build_environments,
    environment_of,
    environment_request,
    execution_id,
    server_status,
    stopped_status,
)
from metadata.ingestion.source.pipeline.pipeline_service import PipelineServiceSource
from metadata.utils import fqn
from metadata.utils.filters import filter_by_pipeline
from metadata.utils.logger import ingestion_logger

if TYPE_CHECKING:
    from collections.abc import Iterable

    from metadata.generated.schema.api.data.createPipeline import CreatePipelineRequest
    from metadata.generated.schema.api.lineage.addLineage import AddLineageRequest
    from metadata.ingestion.ometa.ometa_api import OpenMetadata
    from metadata.ingestion.source.pipeline.ligajupyterhub.connection import HubClients
    from metadata.ingestion.source.pipeline.ligajupyterhub.hub_client import Server
    from metadata.ingestion.source.pipeline.ligajupyterhub.k8s_client import ServerPod

logger = ingestion_logger()

LABEL = "Liga-JupyterHub"
OPEN_RUN_WINDOW_MS = 30 * 24 * 3600 * 1000


@dataclass
class HubData:
    """Everything read from the hub in one pass."""

    environments: list[Environment] = field(default_factory=list)
    servers: dict[str, list[tuple[Server, ServerPod | None, str | None]]] = field(default_factory=dict)  # slug ->
    unattributed: list[str] = field(default_factory=list)


class LigaJupyterHubSource(PipelineServiceSource):
    client: HubClients

    def __init__(self, config: WorkflowSource, metadata: OpenMetadata) -> None:
        super().__init__(config, metadata)
        self._data: HubData | None = None

    @classmethod
    def create(cls, config_dict: dict, metadata: OpenMetadata, pipeline_name: str | None = None):
        config: WorkflowSource = WorkflowSource.model_validate(config_dict)
        connection = config.serviceConnection.root.config  # pyright: ignore[reportOptionalMemberAccess]
        if not isinstance(connection, LigaJupyterHubConnection):
            raise InvalidSourceException(f"Expected LigaJupyterHubConnection, but got {connection}")
        return cls(config, metadata)

    @property
    def service_name(self) -> str:
        return self.config.serviceName

    @property
    def liga_source(self) -> str:
        return f"{LABEL}:{self.service_name}"

    def prepare(self) -> None:
        for problem in ensure_liga_properties(self.metadata, AIFABRIC_PROPERTIES):
            logger.warning(f"{LABEL} custom property not registered: {problem}")

    # -- reading ----------------------------------------------------------
    @property
    def data(self) -> HubData:
        if self._data is None:
            self._data = self._read()
        return self._data

    def _pods(self) -> dict[tuple[str, str], ServerPod]:
        kubernetes = self.client.kubernetes
        if kubernetes is None:
            return {}
        try:
            return {(pod.user, pod.server): pod for pod in kubernetes.server_pods()}
        except KubernetesError as exc:
            logger.warning(f"{LABEL}: no server pods: {exc}")
            return {}

    def _read(self) -> HubData:
        puller = None
        if self.client.kubernetes is not None:
            try:
                puller = self.client.kubernetes.images()
            except KubernetesError as exc:
                logger.warning(f"{LABEL}: no profile images: {exc}")
        data = HubData(environments=build_environments(self.client.hub.profiles(), puller))
        if self.service_connection.includeServers is not False:
            self._attribute_servers(data)
        logger.info(
            f"{LABEL}: {len(data.environments)} environment(s), "
            f"{sum(len(s) for s in data.servers.values())} active server(s)"
        )
        return data

    def _attribute_servers(self, data: HubData) -> None:
        try:
            servers = self.client.hub.servers()
        except HubError as exc:
            logger.warning(f"{LABEL}: user servers not recorded: {exc}")
            return
        pods = self._pods()
        for server in servers:
            pod = pods.get((server.user, "" if server.name == "(default)" else server.name))
            image = server.image or (pod.image if pod else None)
            environment = environment_of(server, image, data.environments)
            if environment is None:
                data.unattributed.append(f"{server.user}/{server.name}")
                continue
            data.servers.setdefault(environment.slug, []).append((server, pod, image))
        if data.unattributed:
            logger.info(f"{LABEL}: servers of no known profile: {', '.join(data.unattributed)}")

    # -- topology hooks ---------------------------------------------------
    def get_pipelines_list(self) -> list[Environment]:
        pattern = self.service_connection.pipelineFilterPattern
        return [e for e in self.data.environments if not filter_by_pipeline(pattern, e.slug)]

    def get_pipeline_name(self, pipeline_details: Environment) -> str:
        return pipeline_details.slug

    def yield_pipeline(self, pipeline_details: Environment) -> Iterable[Either[CreatePipelineRequest]]:
        request = environment_request(pipeline_details, self.service_name, self.client.hub.spawn_url, self.liga_source)
        yield Either(right=request)
        self.register_record(pipeline_request=request)

    def yield_pipeline_lineage_details(self, pipeline_details: Environment) -> Iterable[Either[AddLineageRequest]]:
        """Environment -> experiment lineage is drawn by Liga-MLflow, which sees the runs' images."""
        yield from ()

    def _open_runs(self, pipeline_fqn: str, active: set[str]) -> list[Any]:
        """Runs still Pending whose server is no longer up."""
        now = int(time.time() * 1000)
        try:
            recorded = self.metadata.list_pipeline_statuses(pipeline_fqn, now - OPEN_RUN_WINDOW_MS, now)
        except Exception as exc:
            logger.debug(traceback.format_exc())
            logger.warning(f"{LABEL}: runs of {pipeline_fqn} not read, open runs stay open: {exc}")
            return []
        return [s for s in recorded if s.executionStatus == StatusType.Pending and s.executionId not in active]

    def yield_pipeline_status(self, pipeline_details: Environment) -> Iterable[Either[OMetaPipelineStatus]]:
        if self.service_connection.includeServers is False:
            return
        pipeline_fqn = fqn.build(
            self.metadata, entity_type=Pipeline, service_name=self.service_name, pipeline_name=pipeline_details.slug
        )
        active = set()
        try:
            for server, pod, image in self.data.servers.get(pipeline_details.slug, []):
                status = server_status(server, pod, image)
                if status is not None:
                    active.add(execution_id(server))
                    yield Either(right=OMetaPipelineStatus(pipeline_fqn=pipeline_fqn, pipeline_status=status))
            for previous in self._open_runs(pipeline_fqn, active):
                yield Either(
                    right=OMetaPipelineStatus(pipeline_fqn=pipeline_fqn, pipeline_status=stopped_status(previous))
                )
        except Exception as exc:
            yield Either(
                left=StackTraceError(
                    name=pipeline_details.slug,
                    error=f"{LABEL}: runs of {pipeline_details.slug} not recorded: {exc}",
                    stackTrace=traceback.format_exc(),
                )
            )
