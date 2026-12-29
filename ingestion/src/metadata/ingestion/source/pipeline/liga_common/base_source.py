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
Source shared by Liga-DI and Liga-BSL.

The topology adds an asset node before the pipeline node: the tables and containers a
DSL reads and writes (and the target services, database and schemas they live in)
are created or patched first, then the pipelines, then the lineage between assets.
"""

from __future__ import annotations

import traceback
from dataclasses import dataclass
from functools import cached_property
from typing import TYPE_CHECKING, Annotated, Any, ClassVar

from cachetools import LRUCache
from pydantic import Field

from metadata.generated.schema.api.lineage.addLineage import AddLineageRequest
from metadata.generated.schema.api.services.createDatabaseService import (
    CreateDatabaseServiceRequest,
)
from metadata.generated.schema.api.services.createStorageService import (
    CreateStorageServiceRequest,
)
from metadata.generated.schema.entity.data.container import Container
from metadata.generated.schema.entity.data.pipeline import Pipeline
from metadata.generated.schema.entity.data.table import Table
from metadata.generated.schema.entity.services.connections.database.customDatabaseConnection import (
    CustomDatabaseConnection,
    CustomDatabaseType,
)
from metadata.generated.schema.entity.services.connections.storage.customStorageConnection import (
    CustomStorageConnection,
    CustomStorageType,
)
from metadata.generated.schema.entity.services.databaseService import (
    DatabaseConnection,
    DatabaseService,
    DatabaseServiceType,
)
from metadata.generated.schema.entity.services.ingestionPipelines.status import (
    StackTraceError,
)
from metadata.generated.schema.entity.services.storageService import (
    StorageConnection,
    StorageService,
    StorageServiceType,
)
from metadata.generated.schema.metadataIngestion.workflow import (
    Source as WorkflowSource,
)
from metadata.generated.schema.type.entityLineage import (
    ColumnLineage,
    EntitiesEdge,
    LineageDetails,
)
from metadata.generated.schema.type.entityLineage import Source as LineageSource
from metadata.generated.schema.type.entityReference import EntityReference
from metadata.ingestion.api.models import Either
from metadata.ingestion.api.steps import InvalidSourceException
from metadata.ingestion.models.barrier import Barrier
from metadata.ingestion.models.patch_request import PatchRequest
from metadata.ingestion.models.topology import NodeStage, TopologyNode
from metadata.ingestion.ometa.utils import model_str
from metadata.ingestion.source.pipeline.liga_common.custom_properties import (
    ensure_liga_properties,
)
from metadata.ingestion.source.pipeline.liga_common.engine import (
    LigaEngine,
    PublishConfig,
    UnitAnalysis,
)
from metadata.ingestion.source.pipeline.liga_common.om_mapper import (
    CONTAINER,
    LOCATION_PATH,
    LigaAsset,
    LigaPipeline,
    LigaPlan,
    LineageSpec,
    MapperContext,
    normalize_location_path,
    plan_unit,
)
from metadata.ingestion.source.pipeline.liga_common.reconcile import (
    ReconcileOptions,
    entity_class,
    extension_of,
    follow_up_patch,
    reconcile,
)
from metadata.ingestion.source.pipeline.pipeline_service import (
    PipelineServiceSource,
    PipelineServiceTopology,
)
from metadata.utils import fqn
from metadata.utils.logger import ingestion_logger

if TYPE_CHECKING:
    from collections.abc import Iterable

    from metadata.ingestion.ometa.ometa_api import OpenMetadata

logger = ingestion_logger()

ENTITY_ID_CACHE_SIZE = 1000
ENTITY_TYPES = {"table": Table, "container": Container, "pipeline": Pipeline}
# What reconcile reads per entity type. Each list holds only that type's fields: the API
# refuses the whole lookup on a field the type lacks (a Container has no columns).
TABLE_FIELDS = ["columns", "extension", "tableConstraints"]
CONTAINER_FIELDS = ["dataModel", "extension"]

_BASE_TOPOLOGY = PipelineServiceTopology()


class LigaPipelineTopology(PipelineServiceTopology):
    """Pipeline topology with the DSL assets written before the pipelines."""

    root: Annotated[TopologyNode, Field(description="Root node for the topology")] = _BASE_TOPOLOGY.root.model_copy(
        update={"children": ["liga_asset", "pipeline"]}
    )
    liga_asset: Annotated[TopologyNode, Field(description="Tables and containers of the DSL")] = TopologyNode(
        producer="get_liga_plans",
        stages=[NodeStage(type_=Table, processor="yield_liga_assets", nullable=True)],
    )
    pipeline: Annotated[TopologyNode, Field(description="Processing Pipelines Node")] = (
        _BASE_TOPOLOGY.pipeline.model_copy(
            update={
                "stages": [
                    *_BASE_TOPOLOGY.pipeline.stages,
                    NodeStage(type_=Pipeline, processor="yield_liga_pipeline_extension", nullable=True),
                ]
            }
        )
    )


@dataclass(frozen=True)
class LigaPipelineItem:
    plan: LigaPlan
    pipeline: LigaPipeline


class LigaSourceBase(PipelineServiceSource):
    """A Liga service: one subclass per engine (LigaDISource, LigaBSLSource)."""

    topology = LigaPipelineTopology()
    engine: ClassVar[LigaEngine]
    connection_class: ClassVar[type]

    def __init__(self, config: WorkflowSource, metadata: OpenMetadata) -> None:
        super().__init__(config, metadata)
        self._entity_ids: LRUCache = LRUCache(maxsize=ENTITY_ID_CACHE_SIZE)
        self._properties_ready = False
        self._services_ready = False
        # Containers of the storage service by folder path, read once per run (a lookup table of that
        # service, not a cache), and the DSL container FQNs that resolved to one of them.
        self._containers_by_path: dict[str, Any] | None = None
        self._aliases: dict[str, str] = {}

    @classmethod
    def create(cls, config_dict: dict, metadata: OpenMetadata, pipeline_name: str | None = None):
        config: WorkflowSource = WorkflowSource.model_validate(config_dict)
        connection = config.serviceConnection.root.config  # pyright: ignore[reportOptionalMemberAccess]
        if not isinstance(connection, cls.connection_class):
            raise InvalidSourceException(f"Expected {cls.connection_class.__name__}, got {connection}")
        return cls(config, metadata)

    # -- analysis ---------------------------------------------------------
    @property
    def service_name(self) -> str:
        return self.config.serviceName

    def publish_config(self) -> PublishConfig:
        publish = self.service_connection.publish
        return PublishConfig(
            database_service=publish.databaseServiceName,
            storage_service=publish.storageServiceName,
            pipeline_service=self.service_name,
            database=publish.databaseName or "dsl",
            default_schema=publish.defaultSchemaName or "dsl",
            include_stages=bool(publish.includeStages),
            include_dsl_objects=bool(self.service_connection.includeDslObjects),
            column_lineage=publish.columnLineage is not False,
        )

    @cached_property
    def analyses(self) -> list[tuple[UnitAnalysis, LigaPlan]]:
        config = self.publish_config()
        overrides = self.service_connection.publish.envVarOverrides or {}
        context = MapperContext(self.engine.label, self.service_name)
        analyses = []
        for unit in self.client.units():
            analyses.append(plan_unit(self.engine, unit, config, overrides, context))
            logger.info(f"{self.engine.label} unit [{unit.name}]: {len(unit.files)} DSL file(s)")
        return analyses

    def reconcile_options(self) -> ReconcileOptions:
        publish = self.service_connection.publish
        return ReconcileOptions(
            update_foreign_columns=bool(publish.updateExistingColumns),
            location_overwrite=bool(publish.locationIdOverwrite),
        )

    # -- assets -----------------------------------------------------------
    def get_liga_plans(self) -> Iterable[UnitAnalysis]:
        yield from (analysis for analysis, _ in self.analyses)

    def _plan_of(self, analysis: UnitAnalysis) -> LigaPlan:
        return next(plan for candidate, plan in self.analyses if candidate is analysis)

    def yield_liga_assets(self, analysis: UnitAnalysis) -> Iterable[Either]:
        yield from self._diagnostics(analysis)
        self._ensure_properties()
        yield from self._target_services()
        plan = self._plan_of(analysis)
        yield from (Either(right=request) for request in [*plan.databases, *plan.schemas])
        yield Either(right=Barrier(reason=f"liga_schemas:{analysis.unit.name}"))  # pyright: ignore[reportCallIssue]
        created = []
        for asset in plan.assets:
            record = self._asset_record(asset)
            if record is asset.request:
                created.append(asset)
            if record is not None:
                yield Either(right=record)
        yield Either(right=Barrier(reason=f"liga_assets:{analysis.unit.name}"))  # pyright: ignore[reportCallIssue]
        for asset in created:
            patch = follow_up_patch(self._fetch_asset(asset), asset, self.reconcile_options())
            if patch is not None:
                yield Either(right=patch)

    def _diagnostics(self, analysis: UnitAnalysis) -> Iterable[Either]:
        for error in analysis.errors:
            yield Either(left=StackTraceError(name=analysis.unit.name, error=error, stackTrace=None))
        for warning in analysis.warnings:
            self.status.warning(analysis.unit.name, warning)

    def _ensure_properties(self) -> None:
        if not self._properties_ready:
            for problem in ensure_liga_properties(self.metadata):
                logger.warning(f"Liga custom property not available: {problem}")
            self._properties_ready = True

    def _target_services(self) -> Iterable[Either]:
        if self._services_ready:
            return
        self._services_ready = True
        publish = self.service_connection.publish
        note = f"Created by {self.engine.label} service {self.service_name}"
        if self.metadata.get_by_name(entity=DatabaseService, fqn=publish.databaseServiceName) is None:
            yield Either(
                right=CreateDatabaseServiceRequest(
                    name=publish.databaseServiceName,
                    serviceType=DatabaseServiceType.CustomDatabase,
                    description=note,
                    connection=DatabaseConnection(
                        config=CustomDatabaseConnection(type=CustomDatabaseType.CustomDatabase)
                    ),
                )
            )
        if self.metadata.get_by_name(entity=StorageService, fqn=publish.storageServiceName) is None:
            yield Either(
                right=CreateStorageServiceRequest(
                    name=publish.storageServiceName,
                    serviceType=StorageServiceType.CustomStorage,
                    description=note,
                    connection=StorageConnection(config=CustomStorageConnection(type=CustomStorageType.CustomStorage)),
                )
            )

    def _fetch_asset(self, asset: LigaAsset) -> Any:
        fields = CONTAINER_FIELDS if asset.kind == CONTAINER else TABLE_FIELDS
        existing = self.metadata.get_by_name(entity=entity_class(asset), fqn=asset.fqn, fields=fields)
        if existing is None and asset.kind == CONTAINER and asset.location_path:
            existing = self._container_at(asset.location_path)
            if existing is not None:
                self._aliases[asset.fqn] = model_str(existing.fullyQualifiedName)
                logger.info(f"{asset.fqn} is {self._aliases[asset.fqn]} (same folder {asset.location_path})")
        return existing

    def _container_at(self, path: str) -> Any:
        """The container of the storage service for a folder (its locationPath, else its prefix), e.g. Liga-HDFS's."""
        if self._containers_by_path is None:
            containers = self.metadata.list_all_entities(
                entity=Container,
                fields=CONTAINER_FIELDS,
                params={"service": self.service_connection.publish.storageServiceName},
            )
            self._containers_by_path = {}
            for container in containers:
                key = extension_of(container).get(LOCATION_PATH) or normalize_location_path(container.prefix)
                if key:
                    self._containers_by_path.setdefault(key, container)
        return self._containers_by_path.get(path)

    def _asset_record(self, asset: LigaAsset) -> Any:
        try:
            return reconcile(self._fetch_asset(asset), asset, self.reconcile_options())
        except Exception as exc:
            logger.debug(traceback.format_exc())
            logger.warning(f"Could not look up {asset.fqn}, creating it: {exc}")
            return asset.request

    # -- pipelines --------------------------------------------------------
    def get_pipelines_list(self) -> Iterable[LigaPipelineItem]:
        for _, plan in self.analyses:
            yield from (LigaPipelineItem(plan, pipeline) for pipeline in plan.pipelines)

    def get_pipeline_name(self, pipeline_details: LigaPipelineItem) -> str:
        return pipeline_details.pipeline.name

    def yield_pipeline(self, pipeline_details: LigaPipelineItem) -> Iterable[Either]:
        request = pipeline_details.pipeline.request
        yield Either(right=request)
        self.register_record(pipeline_request=request)

    def yield_liga_pipeline_extension(self, pipeline_details: LigaPipelineItem) -> Iterable[Either]:
        """Make sure ligaSource / ligaVersion landed on the pipeline (see reconcile.follow_up_patch)."""
        request = pipeline_details.pipeline.request
        entity_fqn = self._pipeline_fqn(model_str(request.name))
        pipeline = self.metadata.get_by_name(entity=Pipeline, fqn=entity_fqn, fields=["extension"])
        if pipeline is None:
            return
        update = {"description": request.description, "extension": request.extension}
        candidate = pipeline.model_copy(update=update)
        if candidate.extension != pipeline.extension or candidate.description != pipeline.description:
            yield Either(right=PatchRequest(original_entity=pipeline, new_entity=candidate, override_metadata=True))

    def yield_pipeline_status(self, pipeline_details: LigaPipelineItem) -> Iterable[Either]:
        """Flare reports deployment state, not runs: there is no run status to publish."""
        yield from ()

    # -- lineage ----------------------------------------------------------
    def _pipeline_fqn(self, pipeline_name: str) -> str:
        return fqn.build(
            self.metadata, entity_type=Pipeline, service_name=self.service_name, pipeline_name=pipeline_name
        )

    def _entity_id(self, entity_type: str, entity_fqn: str):
        entity_fqn = self._aliases.get(entity_fqn, entity_fqn)
        key = (entity_type, entity_fqn)
        if key not in self._entity_ids:
            entity = self.metadata.get_by_name(entity=ENTITY_TYPES[entity_type], fqn=entity_fqn)
            self._entity_ids[key] = entity.id if entity is not None else None
        return self._entity_ids[key]

    def _lineage_request(self, spec: LineageSpec, pipeline_fqn: str | None) -> Either:
        from_id = self._entity_id(spec.from_type, spec.from_fqn)
        to_id = self._entity_id(spec.to_type, spec.to_fqn)
        if from_id is None or to_id is None:
            missing = spec.from_fqn if from_id is None else spec.to_fqn
            return Either(
                left=StackTraceError(
                    name="Liga lineage", error=f"{missing} not found for lineage {spec.from_fqn} -> {spec.to_fqn}"
                )
            )
        pipeline_id = self._entity_id("pipeline", pipeline_fqn) if pipeline_fqn else None
        details = LineageDetails(
            pipeline=EntityReference(id=pipeline_id, type="pipeline") if pipeline_id else None,
            columnsLineage=[ColumnLineage.model_validate(c) for c in spec.columns_lineage] or None,
            source=LineageSource.PipelineLineage,
        )
        edge = EntitiesEdge(
            fromEntity=EntityReference(id=from_id, type=spec.from_type),
            toEntity=EntityReference(id=to_id, type=spec.to_type),
            lineageDetails=details,
        )
        return Either(right=AddLineageRequest(edge=edge))

    def yield_pipeline_lineage_details(self, pipeline_details: LigaPipelineItem) -> Iterable[Either]:
        name = pipeline_details.pipeline.name
        pipeline_fqn = self._pipeline_fqn(model_str(pipeline_details.pipeline.request.name))
        for spec in pipeline_details.plan.lineage:
            if spec.pipeline == name:
                yield self._lineage_request(spec, pipeline_fqn)

    def yield_pipeline_bulk_lineage_details(self) -> Iterable[Either]:
        """Edges no pipeline produces, e.g. entity lineage between DSL objects."""
        for _, plan in self.analyses:
            for spec in plan.lineage:
                if spec.pipeline is None:
                    yield self._lineage_request(spec, None)
