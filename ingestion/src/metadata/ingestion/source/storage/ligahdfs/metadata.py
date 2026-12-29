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
Liga-HDFS source: a container per configured HDFS folder, per dataset found under it (Parquet /
ORC schema, partition keys, size, file count, `locationId`), and per folder on the way.
"""

from __future__ import annotations

import posixpath
import traceback
from typing import TYPE_CHECKING

from cachetools import LRUCache

from metadata.generated.schema.entity.data.container import Container
from metadata.generated.schema.entity.services.connections.storage.ligaHDFSConnection import (
    LigaHDFSConnection,
)
from metadata.generated.schema.entity.services.ingestionPipelines.status import StackTraceError
from metadata.generated.schema.metadataIngestion.workflow import Source as WorkflowSource
from metadata.generated.schema.type.entityReference import EntityReference
from metadata.ingestion.api.models import Either
from metadata.ingestion.api.steps import InvalidSourceException
from metadata.ingestion.ometa.utils import model_str
from metadata.ingestion.source.liga_hadoop.webhdfs import HdfsError
from metadata.ingestion.source.pipeline.liga_common.custom_properties import ensure_liga_properties
from metadata.ingestion.source.pipeline.liga_common.om_mapper import LIGA_SOURCE
from metadata.ingestion.source.storage.ligahdfs.mapping import ContainerDetails, container_request, root_name
from metadata.ingestion.source.storage.ligahdfs.scan import DEFAULT_MAX_DEPTH, Dataset, describe, walk
from metadata.ingestion.source.storage.storage_service import StorageServiceSource
from metadata.utils import fqn
from metadata.utils.filters import filter_by_container
from metadata.utils.logger import ingestion_logger

if TYPE_CHECKING:
    from collections.abc import Iterable

    from metadata.generated.schema.api.data.createContainer import CreateContainerRequest
    from metadata.ingestion.ometa.ometa_api import OpenMetadata
    from metadata.ingestion.source.liga_hadoop.access import HdfsAccess

logger = ingestion_logger()

LABEL = "Liga-HDFS"
PARENT_CACHE_SIZE = 1000


class LigaHdfsSource(StorageServiceSource):
    connection: HdfsAccess

    def __init__(self, config: WorkflowSource, metadata: OpenMetadata) -> None:
        super().__init__(config, metadata)
        self._parents: LRUCache = LRUCache(maxsize=PARENT_CACHE_SIZE)

    @classmethod
    def create(cls, config_dict: dict, metadata: OpenMetadata, pipeline_name: str | None = None):
        config: WorkflowSource = WorkflowSource.model_validate(config_dict)
        connection = config.serviceConnection.root.config  # pyright: ignore[reportOptionalMemberAccess]
        if not isinstance(connection, LigaHDFSConnection):
            raise InvalidSourceException(f"Expected LigaHDFSConnection, but got {connection}")
        return cls(config, metadata)

    @property
    def service_name(self) -> str:
        return self.config.serviceName

    @property
    def liga_source(self) -> str:
        return f"{LABEL}:{self.service_name}"

    def prepare(self) -> None:
        for problem in ensure_liga_properties(self.metadata):
            logger.warning(f"{LABEL} custom property not registered: {problem}")

    def _excluded(self, path: str) -> bool:
        pattern = self.service_connection.containerFilterPattern or self.source_config.containerFilterPattern
        return filter_by_container(pattern, path)

    def _fqn(self, root: str, path: str) -> str:
        segments = [s for s in posixpath.relpath(path, root).split("/") if s not in ("", ".")]
        return fqn._build(self.service_name, root_name(root), *segments)

    def _parent(self, root: str, path: str) -> EntityReference | None:
        """The container of the parent folder, created earlier in this run (looked up once, then cached)."""
        parent = None
        if path != root:
            parent_path = posixpath.dirname(path)
            parent = self._parents.get(parent_path)
            if parent is None:
                entity = self.metadata.get_by_name(entity=Container, fqn=self._fqn(root, parent_path))
                if entity is None:
                    raise HdfsError(f"Parent container of {path} was not created", 500)
                parent = EntityReference(id=entity.id.root, type="container")
                self._parents[parent_path] = parent
        return parent

    def _details(self, root: str, path: str, dataset: Dataset | None = None) -> ContainerDetails:
        client = self.connection.client
        summary = None
        if dataset is not None:
            if self.service_connection.readSchema is not False:
                try:
                    describe(client, dataset)
                except Exception as exc:
                    logger.debug(traceback.format_exc())
                    logger.warning(f"{LABEL}: no schema for {path}: {exc}")
            try:
                summary = client.content_summary(path)
            except HdfsError as exc:
                logger.warning(f"{LABEL}: no size for {path}: {exc}")
        return ContainerDetails(
            path=path,
            name=root_name(path) if path == root else posixpath.basename(path),
            display_name=path,
            parent=self._parent(root, path),
            container_fqn=self._fqn(root, path),
            dataset=dataset,
            summary=summary,
        )

    def _containers_of(self, root: str) -> Iterable[ContainerDetails]:
        scan = walk(self.connection.client, root, self.service_connection.maxDepth or DEFAULT_MAX_DEPTH, self._excluded)
        if not scan.complete:
            self._listing_incomplete = True
            if scan.truncated:
                logger.warning(f"{LABEL}: stopped at {len(scan.datasets)} datasets under {root}")
            for error in scan.errors:
                self.status.failed(StackTraceError(name=root, error=f"{LABEL}: {error}", stackTrace=None))
        by_path = {d.path: d for d in scan.datasets}
        logger.info(f"{LABEL}: {len(scan.datasets)} dataset(s) under {root}")
        yield self._details(root, root, by_path.get(root))
        # bounded by MAX_DATASETS_PER_ROOT x the folder depth
        created = {root}
        for dataset in scan.datasets:
            for folder in dataset.folders:
                if folder not in created:
                    created.add(folder)
                    yield self._details(root, folder)
            if dataset.path not in created:
                created.add(dataset.path)
                yield self._details(root, dataset.path, dataset)

    def get_containers(self) -> Iterable[ContainerDetails]:
        for root in self.connection.roots:
            try:
                yield from self._containers_of(root)
            except Exception as exc:
                self._listing_incomplete = True
                logger.debug(traceback.format_exc())
                self.status.failed(
                    StackTraceError(
                        name=root, error=f"{LABEL}: {root} not cataloged: {exc}", stackTrace=traceback.format_exc()
                    )
                )

    def mark_containers_as_deleted(self) -> Iterable[Either]:
        """Delete only Liga-HDFS's own stale containers: Liga-DI / Liga-BSL may publish into this service too."""
        if self.source_config.markDeletedContainers and not self._listing_incomplete:
            for container in self.metadata.list_all_entities(
                entity=Container, fields=["extension"], params={"service": self.service_name}
            ):
                extension = container.extension.root if container.extension else {}
                if not str(extension.get(LIGA_SOURCE) or "").startswith(f"{LABEL}:"):
                    self.container_source_state.add(model_str(container.fullyQualifiedName))
        yield from super().mark_containers_as_deleted()

    def yield_create_container_requests(
        self, container_details: ContainerDetails
    ) -> Iterable[Either[CreateContainerRequest]]:
        access = self.connection
        request = container_request(
            container_details, self.service_name, access.filesystem, access.namenode_ui, self.liga_source
        )
        yield Either(right=request)
        self.register_record(container_request=request)
