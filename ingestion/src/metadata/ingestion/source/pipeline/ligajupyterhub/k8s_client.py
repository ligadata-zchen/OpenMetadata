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
Optional read-only Kubernetes access to the hub namespace (port of POC environments.py).

The continuous image puller pre-pulls every profile's image: its `image-pull-singleuser-profilelist-<N>`
containers carry the image of profile N (page order), `image-pull-singleuser` the default image.
Running notebook pods (`component=singleuser-server`) add the node and resources of user servers.
The hub's own secrets are never read.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from metadata.generated.schema.entity.services.connections.pipeline.ligaJupyterHubConnection import (
        KubernetesConfig,
    )

PROFILE_SLOT = re.compile(r"profilelist-(\d+)$")
DEFAULT_SLOT = "singleuser"
SERVER_PODS = "component=singleuser-server"
USERNAME_KEY = "hub.jupyter.org/username"
SERVERNAME_KEY = "hub.jupyter.org/servername"
GPU_RESOURCE = "nvidia.com/gpu"


class KubernetesError(RuntimeError):
    pass


@dataclass
class PullerImages:
    by_profile: dict[int, str] = field(default_factory=dict)
    default: str | None = None


@dataclass
class ServerPod:
    user: str
    server: str
    image: str
    node: str | None
    cpu_limit: str | None
    memory_limit: str | None
    gpu: str | None


def puller_images(containers) -> PullerImages:
    """Profile images from the init containers and containers of the image-puller DaemonSet."""
    images = PullerImages()
    for container in containers:
        match = PROFILE_SLOT.search(container.name or "")
        if match:
            images.by_profile[int(match.group(1))] = container.image
        elif (container.name or "").endswith(DEFAULT_SLOT):
            images.default = container.image
    return images


def _quantity(resources: dict, key: str) -> str | None:
    value = resources.get(key)
    return str(value) if value is not None else None


def server_pod(pod) -> ServerPod:
    container = pod.spec.containers[0]
    limits = (container.resources.limits if container.resources else None) or {}
    labels, annotations = pod.metadata.labels or {}, pod.metadata.annotations or {}
    return ServerPod(
        user=annotations.get(USERNAME_KEY) or labels.get(USERNAME_KEY) or "",
        server=labels.get(SERVERNAME_KEY) or "",
        image=container.image,
        node=pod.spec.node_name,
        cpu_limit=_quantity(limits, "cpu"),
        memory_limit=_quantity(limits, "memory"),
        gpu=_quantity(limits, GPU_RESOURCE),
    )


class HubKubernetes:
    """In-cluster service account when the runner runs in Kubernetes, else the runner's kubeconfig."""

    def __init__(self, config: KubernetesConfig) -> None:
        self.namespace = config.namespace or "jphub"
        self.image_puller = config.imagePullerName or "continuous-image-puller"
        self._api = None

    def _client(self):
        if self._api is None:
            from kubernetes import client
            from kubernetes import config as kube_config

            try:
                configuration = client.Configuration()
                kube_config.load_incluster_config(client_configuration=configuration)
                self._api = client.ApiClient(configuration)
            except kube_config.ConfigException:
                try:
                    self._api = kube_config.new_client_from_config()
                except (kube_config.ConfigException, OSError) as exc:
                    raise KubernetesError(f"No Kubernetes access (in-cluster or kubeconfig): {exc}") from exc
        return self._api

    def images(self) -> PullerImages:
        from kubernetes import client

        try:
            daemon_set = client.AppsV1Api(self._client()).read_namespaced_daemon_set(self.image_puller, self.namespace)
        except client.ApiException as exc:
            raise KubernetesError(
                f"DaemonSet {self.namespace}/{self.image_puller} -> HTTP {exc.status} {exc.reason}"
            ) from exc
        spec = daemon_set.spec.template.spec
        return puller_images([*(spec.init_containers or []), *(spec.containers or [])])

    def server_pods(self) -> list[ServerPod]:
        from kubernetes import client

        try:
            pods = client.CoreV1Api(self._client()).list_namespaced_pod(self.namespace, label_selector=SERVER_PODS)
        except client.ApiException as exc:
            raise KubernetesError(f"Pods of {self.namespace} -> HTTP {exc.status} {exc.reason}") from exc
        return [server_pod(pod) for pod in pods.items]
