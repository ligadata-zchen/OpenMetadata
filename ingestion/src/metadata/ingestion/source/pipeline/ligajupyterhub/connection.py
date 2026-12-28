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
Liga-JupyterHub connection: the hub client (plus optional Kubernetes access) and the test-connection steps.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

from metadata.core.connections.test_connection import ErrorPack, Evidence, Matchers, check, when
from metadata.core.connections.test_connection.check import StepName
from metadata.core.connections.test_connection.checks.rest import call_endpoint, fetch_list, verify_access
from metadata.ingestion.connections.connection import BaseConnection
from metadata.ingestion.source.pipeline.ligajupyterhub.hub_client import HubError, LigaJupyterHubClient
from metadata.ingestion.source.pipeline.ligajupyterhub.k8s_client import HubKubernetes, KubernetesError

if TYPE_CHECKING:
    from metadata.core.connections.test_connection import ChecksProvider
    from metadata.generated.schema.entity.services.connections.pipeline.ligaJupyterHubConnection import (
        LigaJupyterHubConnection as LigaJupyterHubConnectionConfig,
    )
    from metadata.ingestion.connections.connection import Borrowed


class LigaJupyterHubStep(StepName):
    """Test-connection steps of Liga-JupyterHub (testConnections/pipeline/ligaJupyterHub.json)."""

    CheckAccess = "CheckAccess"
    GetEnvironments = "GetEnvironments"
    GetServers = "GetServers"
    GetImages = "GetImages"


LIGA_JUPYTERHUB_ERRORS = ErrorPack(
    when(Matchers.contains("rejected the login")).diagnose(
        "JupyterHub login rejected", fix="Check the hub Username and Password."
    ),
    when(Matchers.contains("No Username and Password")).diagnose(
        "No hub login", fix="Set the Username and Password: the spawn page lists the profiles only to a logged-in user."
    ),
    when(Matchers.contains("denied the user list")).diagnose(
        "User servers not readable",
        fix="Use a hub admin account, or an API Token with the read:users and read:servers scopes.",
    ),
    when(Matchers.contains("API not found")).diagnose(
        "JupyterHub API not found", fix="Check the JupyterHub URL, e.g. http://aifabric:8686 or .../hub."
    ),
    when(Matchers.exception(KubernetesError)).diagnose(
        "Kubernetes not readable",
        fix="Give the runner read access to the DaemonSet and pods of the hub namespace, or turn Kubernetes off.",
    ),
    when(Matchers.exception(HubError)).diagnose(
        "JupyterHub request failed", fix="Check the JupyterHub URL is reachable from the ingestion runner."
    ),
)


@dataclass
class HubClients:
    hub: LigaJupyterHubClient
    kubernetes: HubKubernetes | None


class LigaJupyterHubChecks:
    def __init__(self, clients: Borrowed[HubClients]) -> None:
        self._clients = clients
        self.errors = LIGA_JUPYTERHUB_ERRORS

    @check(LigaJupyterHubStep.CheckAccess)
    def check_access(self) -> Evidence:
        hub = self._clients.client.hub
        version = call_endpoint(hub.version, command="read the hub API version")
        command = verify_access(hub.login, command="log in to the hub").command if hub.username else None
        summary = f"JupyterHub {version}" if version else "JupyterHub API reachable"
        return Evidence(summary=summary, command=command or "read the hub API version")

    @check(LigaJupyterHubStep.GetEnvironments)
    def get_environments(self) -> Evidence:
        return fetch_list(self._clients.client.hub.profiles, noun="profile", command="read the spawn page profiles")

    @check(LigaJupyterHubStep.GetServers)
    def get_servers(self) -> Evidence:
        return fetch_list(self._clients.client.hub.servers, noun="active server", command="list the user servers")

    @check(LigaJupyterHubStep.GetImages)
    def get_images(self) -> Evidence:
        kubernetes = self._clients.client.kubernetes
        if kubernetes is None:
            return Evidence(summary="Kubernetes access is off: no profile images", command="none")
        images = kubernetes.images()
        return Evidence(
            summary=f"{len(images.by_profile)} profile image(s) in {kubernetes.namespace}/{kubernetes.image_puller}",
            command="read the image-puller DaemonSet",
        )


class LigaJupyterHubConnection(BaseConnection):
    service_connection: LigaJupyterHubConnectionConfig

    def _get_client(self) -> HubClients:
        kubernetes = self.service_connection.kubernetes
        return HubClients(
            hub=LigaJupyterHubClient(self.service_connection),
            kubernetes=HubKubernetes(kubernetes) if kubernetes and kubernetes.enabled else None,
        )

    def checks(self) -> ChecksProvider:
        return LigaJupyterHubChecks(self.borrow())
