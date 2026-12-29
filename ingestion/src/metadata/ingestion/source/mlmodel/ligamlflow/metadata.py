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
Liga-MLflow source: ML models of an MLflow 2.x / 3.x server, its experiments as pipelines with
their recent runs, and the lineage between data, environments, experiments and models.

Experiments go to a pipeline service this agent creates when missing (CustomPipeline, no
connection, no agent of its own), so MLflow is configured once, in the Liga-MLflow service.
"""

from __future__ import annotations

import traceback
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Annotated, Any

from cachetools import LRUCache
from pydantic import Field

from metadata.generated.schema.api.lineage.addLineage import AddLineageRequest
from metadata.generated.schema.api.services.createPipelineService import (
    CreatePipelineServiceRequest,
)
from metadata.generated.schema.entity.data.container import Container
from metadata.generated.schema.entity.data.mlmodel import MlFeature, MlHyperParameter, MlModel, MlStore
from metadata.generated.schema.entity.data.pipeline import Pipeline
from metadata.generated.schema.entity.data.table import Table
from metadata.generated.schema.entity.services.connections.mlmodel.ligaMLflowConnection import (
    LigaMLflowConnection,
)
from metadata.generated.schema.entity.services.connections.pipeline.customPipelineConnection import (
    CustomPipelineConnection,
    CustomPipelineType,
)
from metadata.generated.schema.entity.services.ingestionPipelines.status import StackTraceError
from metadata.generated.schema.entity.services.pipelineService import (
    PipelineConnection,
    PipelineService,
    PipelineServiceType,
)
from metadata.generated.schema.metadataIngestion.workflow import Source as WorkflowSource
from metadata.generated.schema.type.entityLineage import EntitiesEdge, LineageDetails
from metadata.generated.schema.type.entityLineage import Source as LineageSource
from metadata.generated.schema.type.entityReference import EntityReference
from metadata.ingestion.api.models import Either
from metadata.ingestion.api.steps import InvalidSourceException
from metadata.ingestion.models.barrier import Barrier
from metadata.ingestion.models.pipeline_status import OMetaPipelineStatus
from metadata.ingestion.models.topology import NodeStage, TopologyNode
from metadata.ingestion.ometa.utils import model_str
from metadata.ingestion.source.liga_aifabric.custom_properties import AIFABRIC_PROPERTIES, LIGA_IMAGES
from metadata.ingestion.source.liga_aifabric.datasets import Resolver, refs_from_run
from metadata.ingestion.source.mlmodel.ligamlflow.client import MlflowError
from metadata.ingestion.source.mlmodel.ligamlflow.mapping import (
    algorithm,
    experiment_name,
    experiment_request,
    features,
    hyper_params,
    ml_store,
    model_request,
    primary_version,
    run_images,
    run_status,
    safe_name,
)
from metadata.ingestion.source.mlmodel.mlmodel_service import MlModelServiceSource, MlModelServiceTopology
from metadata.ingestion.source.pipeline.liga_common.custom_properties import ensure_liga_properties
from metadata.utils import fqn
from metadata.utils.filters import filter_by_mlmodel, filter_by_pipeline
from metadata.utils.logger import ingestion_logger

if TYPE_CHECKING:
    from collections.abc import Iterable

    from metadata.ingestion.ometa.ometa_api import OpenMetadata
    from metadata.ingestion.source.mlmodel.ligamlflow.client import LigaMlflowClient

logger = ingestion_logger()

LABEL = "Liga-MLflow"
ENTITY_ID_CACHE_SIZE = 1000
LOGGED_MODEL_PREFIX = "models:/"
_BASE_TOPOLOGY = MlModelServiceTopology()


class LigaMlflowTopology(MlModelServiceTopology):
    """ML model topology with the experiments (pipelines, runs, data lineage) written before the models."""

    root: Annotated[TopologyNode, Field(description="Root node for the topology")] = _BASE_TOPOLOGY.root.model_copy(
        update={
            "children": ["mlflow_experiment", "mlmodel"],
            "post_process": [*_BASE_TOPOLOGY.root.post_process, "yield_environment_lineage"],
        }
    )
    mlflow_experiment: Annotated[TopologyNode, Field(description="MLflow experiments and runs")] = TopologyNode(
        producer="get_experiment_batches",
        stages=[NodeStage(type_=Pipeline, processor="yield_experiments", nullable=True)],
    )


@dataclass
class MlflowData:
    """Everything read from MLflow in one pass (bounded by filters and runs per experiment)."""

    experiments: list[dict] = field(default_factory=list)
    runs: dict[str, list[dict]] = field(default_factory=dict)  # experiment id -> recent runs
    models: list[dict] = field(default_factory=list)
    versions: dict[str, list[dict]] = field(default_factory=dict)  # model name -> versions
    run_by_id: dict[str, dict] = field(default_factory=dict)
    errors: list[str] = field(default_factory=list)


class LigaMlflowSource(MlModelServiceSource):
    topology = LigaMlflowTopology()
    client: LigaMlflowClient

    def __init__(self, config: WorkflowSource, metadata: OpenMetadata) -> None:
        super().__init__(config, metadata)
        self._entity_ids: LRUCache = LRUCache(maxsize=ENTITY_ID_CACHE_SIZE)
        self._data: MlflowData | None = None
        self.resolver = Resolver(metadata)

    @classmethod
    def create(cls, config_dict: dict, metadata: OpenMetadata, pipeline_name: str | None = None):
        config: WorkflowSource = WorkflowSource.model_validate(config_dict)
        connection = config.serviceConnection.root.config  # pyright: ignore[reportOptionalMemberAccess]
        if not isinstance(connection, LigaMLflowConnection):
            raise InvalidSourceException(f"Expected LigaMLflowConnection, but got {connection}")
        return cls(config, metadata)

    # -- settings ---------------------------------------------------------
    @property
    def service_name(self) -> str:
        return self.config.serviceName

    @property
    def liga_source(self) -> str:
        return f"{LABEL}:{self.service_name}"

    @property
    def ui_url(self) -> str:
        url = self.service_connection.uiUrl or self.service_connection.apiUrl
        return str(url).rstrip("/").removesuffix("/api/2.0/mlflow")

    @property
    def experiments_service(self) -> str:
        return self.service_connection.experimentPipelineServiceName or f"{self.service_name}_experiments"

    # -- reading ----------------------------------------------------------
    def prepare(self) -> None:
        problems = ensure_liga_properties(self.metadata, AIFABRIC_PROPERTIES)
        for problem in problems:
            logger.warning(f"{LABEL} custom property not registered: {problem}")

    @property
    def data(self) -> MlflowData:
        if self._data is None:
            self._data = self._read()
        return self._data

    def _read(self) -> MlflowData:
        data = MlflowData()
        connection = self.service_connection
        if connection.includeExperiments is not False:
            for experiment in self.client.experiments():
                if filter_by_pipeline(connection.experimentFilterPattern, experiment["name"]):
                    continue
                data.experiments.append(experiment)
                try:
                    runs = self.client.runs(experiment["experiment_id"], connection.maxRunsPerExperiment or 50)
                except MlflowError as exc:
                    data.errors.append(f"experiment {experiment['name']}: {exc}")
                    runs = []
                data.runs[experiment["experiment_id"]] = runs
                data.run_by_id.update({r["run_id"]: r for r in runs})
        for model in self.client.registered_models():
            if filter_by_mlmodel(connection.mlModelFilterPattern, model["name"]):
                continue
            data.models.append(model)
            data.versions[model["name"]] = self.client.model_versions(model["name"])
            run_id = primary_version(data.versions[model["name"]]).get("run_id")
            if run_id and run_id not in data.run_by_id:
                try:
                    data.run_by_id[run_id] = self.client.run(run_id)
                except MlflowError as exc:
                    data.errors.append(f"run {run_id} of model {model['name']}: {exc}")
        logger.info(
            f"{LABEL}: {len(data.experiments)} experiment(s), {sum(len(r) for r in data.runs.values())} recent run(s), "
            f"{len(data.models)} model(s)"
        )
        return data

    # -- lineage helpers --------------------------------------------------
    def _entity_id(self, entity_class: type, entity_fqn: str):
        key = (entity_class.__name__, entity_fqn)
        if key not in self._entity_ids:
            entity = self.metadata.get_by_name(entity=entity_class, fqn=entity_fqn)
            self._entity_ids[key] = entity.id if entity is not None else None
        return self._entity_ids[key]

    def _edge(self, from_ref: tuple[type, str, str], to_ref: tuple[type, str, str], why: str) -> Either | None:
        from_id = self._entity_id(from_ref[0], from_ref[1])
        to_id = self._entity_id(to_ref[0], to_ref[1])
        if from_id is None or to_id is None:
            logger.warning(f"{LABEL} lineage skipped, entity not found: {from_ref[1]} -> {to_ref[1]}")
            return None
        return Either(
            right=AddLineageRequest(
                edge=EntitiesEdge(
                    fromEntity=EntityReference(id=from_id, type=from_ref[2]),
                    toEntity=EntityReference(id=to_id, type=to_ref[2]),
                    lineageDetails=LineageDetails(description=why, source=LineageSource.PipelineLineage),
                )
            )
        )

    def _experiment_fqn(self, experiment: dict) -> str:
        return fqn.build(
            self.metadata,
            entity_type=Pipeline,
            service_name=self.experiments_service,
            pipeline_name=experiment_name(experiment),
        )

    # -- experiments ------------------------------------------------------
    def get_experiment_batches(self) -> Iterable[MlflowData]:
        yield self.data

    def _pipeline_service(self) -> Iterable[Either]:
        if self.metadata.get_by_name(entity=PipelineService, fqn=self.experiments_service) is None:
            yield Either(
                right=CreatePipelineServiceRequest(
                    name=self.experiments_service,
                    serviceType=PipelineServiceType.CustomPipeline,
                    description=f"MLflow experiments, created by {LABEL} service {self.service_name}.",
                    connection=PipelineConnection(
                        config=CustomPipelineConnection(type=CustomPipelineType.CustomPipeline)
                    ),
                )
            )

    def _run_data(self, run: dict) -> tuple[list[tuple[str, str]], list[tuple[str, str]]]:
        """Resolved inputs and outputs of a run as (entity type, fqn); unresolved ones are reported."""
        resolved: tuple[list, list] = ([], [])
        for side, refs in enumerate(refs_from_run(run)):
            for ref in refs:
                hit = self.resolver.resolve(ref)
                if hit:
                    resolved[side].append((hit.entity_type, hit.fqn))
                else:
                    logger.debug(f"{LABEL} run {run['run_id']}: unresolved data reference {ref.raw} ({ref.via})")
        return resolved

    def yield_experiments(self, data: MlflowData) -> Iterable[Either]:
        for error in data.errors:
            yield Either(left=StackTraceError(name=LABEL, error=error, stackTrace=None))
        if not data.experiments:
            return
        yield from self._pipeline_service()
        yield Either(right=Barrier(reason=f"liga_mlflow_service:{self.experiments_service}"))  # pyright: ignore[reportCallIssue]
        for experiment in data.experiments:
            runs = data.runs.get(experiment["experiment_id"], [])
            yield Either(
                right=experiment_request(experiment, runs, self.experiments_service, self.ui_url, self.liga_source)
            )
        yield Either(right=Barrier(reason="liga_mlflow_experiments"))  # pyright: ignore[reportCallIssue]
        entity_classes = {"table": Table, "container": Container}
        for experiment in data.experiments:
            pipeline_fqn = self._experiment_fqn(experiment)
            edges: set[tuple[str, str, bool]] = set()
            for run in data.runs.get(experiment["experiment_id"], []):
                try:
                    inputs, outputs = self._run_data(run)
                    yield Either(
                        right=OMetaPipelineStatus(
                            pipeline_fqn=pipeline_fqn,
                            pipeline_status=run_status(run, [f for _, f in inputs], [f for _, f in outputs]),
                        )
                    )
                    edges.update((t, f, True) for t, f in inputs)
                    edges.update((t, f, False) for t, f in outputs)
                except Exception as exc:
                    logger.debug(traceback.format_exc())
                    yield Either(
                        left=StackTraceError(
                            name=pipeline_fqn, error=f"run {run.get('run_id')}: {exc}", stackTrace=None
                        )
                    )
            pipeline_ref = (Pipeline, pipeline_fqn, "pipeline")
            for entity_type, entity_fqn, is_input in sorted(edges):
                data_ref = (entity_classes[entity_type], entity_fqn, entity_type)
                edge = (
                    self._edge(data_ref, pipeline_ref, f"read by experiment {experiment['name']}")
                    if is_input
                    else self._edge(pipeline_ref, data_ref, f"written by experiment {experiment['name']}")
                )
                if edge:
                    yield edge

    # -- models -----------------------------------------------------------
    def get_mlmodels(self, *args, **kwargs) -> Iterable[tuple[dict, list[dict]]]:
        for model in self.data.models:
            yield model, self.data.versions.get(model["name"], [])

    def _logged_model(self, version: dict) -> dict | None:
        source = version.get("source") or ""
        if not source.startswith(LOGGED_MODEL_PREFIX):
            return None
        try:
            return self.client.logged_model(source[len(LOGGED_MODEL_PREFIX) :].split("/")[0])
        except MlflowError as exc:
            logger.warning(f"{LABEL} logged model of {source}: {exc}")
            return None

    def yield_mlmodel(self, model_and_versions: tuple[dict, list[dict]], *args, **kwargs) -> Iterable[Either]:
        model, versions = model_and_versions
        try:
            representative = primary_version(versions)
            run = self.data.run_by_id.get(representative.get("run_id") or "") or {}
            request = model_request(
                model,
                versions,
                run,
                self.context.get().mlmodel_service,
                self.ui_url,
                self.liga_source,
                self._logged_model(representative),
            )
            yield Either(right=request)
            self.register_record(mlmodel_request=request)
        except Exception as exc:
            logger.debug(traceback.format_exc())
            yield Either(left=StackTraceError(name=model.get("name", LABEL), error=str(exc), stackTrace=None))

    # MlModelServiceSource hooks, over a flattened run and model version
    def _get_algorithm(self, run: dict | None = None) -> str:
        return algorithm(run or {})

    def _get_hyper_params(self, run: dict | None = None) -> list[MlHyperParameter] | None:
        return hyper_params(run or {})

    def _get_ml_features(self, run: dict | None = None, logged_model: dict | None = None) -> list[MlFeature] | None:
        return features(run or {}, logged_model)

    def _get_ml_store(self, version: dict | None = None) -> MlStore | None:
        return ml_store(version or {})

    def yield_mlmodel_lineage_details(self, mlmodel_details: Any, db_service_prefix: str | None = None):
        """Experiment -> model: the first version whose source run belongs to an ingested experiment."""
        model, versions = mlmodel_details
        experiments = {e["experiment_id"]: e for e in self.data.experiments}
        model_fqn = fqn.build(
            self.metadata,
            entity_type=MlModel,
            service_name=self.context.get().mlmodel_service,
            mlmodel_name=safe_name(model["name"]),
        )
        for version in sorted(versions, key=lambda v: int(v.get("version") or 0), reverse=True):
            run = self.data.run_by_id.get(version.get("run_id") or "")
            if run and run.get("experiment_id") in experiments:
                experiment = experiments[run["experiment_id"]]
                edge = self._edge(
                    (Pipeline, self._experiment_fqn(experiment), "pipeline"),
                    (MlModel, model_fqn, "mlmodel"),
                    f"version {version.get('version')} trained by run {run.get('run_name') or run['run_id']}",
                )
                if edge:
                    yield edge
                return

    # -- environments -----------------------------------------------------
    def _environments_by_image(self, service: str) -> dict[str, str]:
        by_image: dict[str, str] = {}
        for pipeline in self.metadata.list_all_entities(
            entity=Pipeline, fields=["extension"], params={"service": service}
        ):
            extension = pipeline.extension.root if pipeline.extension else {}
            for image in str(extension.get(LIGA_IMAGES) or "").split(","):
                if image.strip():
                    by_image[image.strip()] = model_str(pipeline.fullyQualifiedName)
        return by_image

    def yield_environment_lineage(self) -> Iterable[Either]:
        """Environment -> experiment, from the notebook image the runs recorded."""
        service = self.service_connection.environmentServiceName
        if not service or not self.data.experiments:
            return
        try:
            by_image = self._environments_by_image(service)
        except Exception as exc:
            logger.debug(traceback.format_exc())
            yield Either(left=StackTraceError(name=LABEL, error=f"environments of {service}: {exc}", stackTrace=None))
            return
        for experiment in self.data.experiments:
            environments = {
                by_image[image]
                for run in self.data.runs.get(experiment["experiment_id"], [])
                for image in run_images(run)
                if image in by_image
            }
            for environment_fqn in sorted(environments):
                edge = self._edge(
                    (Pipeline, environment_fqn, "pipeline"),
                    (Pipeline, self._experiment_fqn(experiment), "pipeline"),
                    f"experiment {experiment['name']} runs in this environment",
                )
                if edge:
                    yield edge
