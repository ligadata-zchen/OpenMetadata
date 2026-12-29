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
Turns an engine's OpenMetadata payload (emit.to_openmetadata) into the requests the
ingestion sink writes. Port of the request bodies in ligameta-poc omclient.py: same
names, data types, descriptions and lineage; the REST calls are left to the sink.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field, replace
from pathlib import PurePosixPath
from typing import TYPE_CHECKING

from metadata.generated.schema.api.data.createContainer import CreateContainerRequest
from metadata.generated.schema.api.data.createDatabase import CreateDatabaseRequest
from metadata.generated.schema.api.data.createDatabaseSchema import (
    CreateDatabaseSchemaRequest,
)
from metadata.generated.schema.api.data.createPipeline import CreatePipelineRequest
from metadata.generated.schema.api.data.createTable import CreateTableRequest
from metadata.generated.schema.entity.data.container import ContainerDataModel
from metadata.generated.schema.entity.data.pipeline import Task
from metadata.generated.schema.entity.data.table import (
    Column,
    Constraint,
    DataType,
    TableConstraint,
    TableType,
)
from metadata.ingestion.ometa.utils import model_str
from metadata.ingestion.source.pipeline.liga_common.engine import UnitAnalysis
from metadata.utils import fqn

if TYPE_CHECKING:
    from collections.abc import Mapping

    from metadata.ingestion.source.pipeline.liga_common.engine import PublishConfig
    from metadata.ingestion.source.pipeline.liga_common.fetchers import DslUnit

LOCATION_ID = "locationId"
LOCATION_PATH = "locationPath"
LIGA_SOURCE = "ligaSource"
LIGA_VERSION = "ligaVersion"
TABLE = "table"
CONTAINER = "container"


@dataclass(frozen=True)
class LigaAsset:
    """A table or container the DSL reads or writes."""

    kind: str
    fqn: str
    request: CreateTableRequest | CreateContainerRequest
    location_id: int | None = None
    location_line: str | None = None
    location_path: str | None = None


def normalize_location_path(path: str | None) -> str | None:
    """The folder path a location is matched by: `hdfs://ns/data/lz//x/` -> `/data/lz/x`.

    Scheme and authority are dropped (one nameservice or NameNode reaches the same folder), duplicate
    separators collapsed, the trailing separator removed. The Liga Hadoop connectors store the same form.
    """
    value = (path or "").strip()
    if "://" in value:
        value = value.split("://", 1)[1]
        value = value[value.find("/") :] if "/" in value else "/"
    value = re.sub(r"/{2,}", "/", value)
    return (value.rstrip("/") or "/") if value.startswith("/") else None


def location_path_of(entity: dict) -> str | None:
    """The one folder a container's DSL object reads or writes; None for several folders or none."""
    paths = {p for p in (normalize_location_path(path) for path in entity.get("paths") or []) if p}
    return next(iter(paths)) if len(paths) == 1 else None


@dataclass(frozen=True)
class LineageSpec:
    """A lineage edge between two assets, by FQN; ids are resolved when it is written."""

    from_fqn: str
    from_type: str
    to_fqn: str
    to_type: str
    pipeline: str | None
    columns_lineage: tuple[dict, ...] = ()


@dataclass(frozen=True)
class LigaPipeline:
    name: str
    request: CreatePipelineRequest
    version: str | None = None


@dataclass
class LigaPlan:
    """Everything one unit publishes, in write order."""

    databases: list[CreateDatabaseRequest] = field(default_factory=list)
    schemas: list[CreateDatabaseSchemaRequest] = field(default_factory=list)
    assets: list[LigaAsset] = field(default_factory=list)
    pipelines: list[LigaPipeline] = field(default_factory=list)
    lineage: list[LineageSpec] = field(default_factory=list)


@dataclass(frozen=True)
class MapperContext:
    """Who publishes: the Liga service (label `Liga-DI`/`Liga-BSL`) and its name."""

    label: str
    service_name: str

    @property
    def liga_source(self) -> str:
        return f"{self.label}:{self.service_name}"


# -- POC omclient bodies ---------------------------------------------------


def om_name(part: str) -> str:
    """emit.om_name: an entity-name-safe version of a DSL name."""
    return re.sub(r"[^A-Za-z0-9_\- ]", "_", part).strip() or "unnamed"


def description(entity: dict) -> str:
    """The DSL facts, where a catalog user sees them (omclient._description)."""
    lines = [
        f"DI DSL {entity.get('dslKind', 'object')}" + (f" ({entity['dslSubtype']})" if entity.get("dslSubtype") else "")
    ]
    if entity.get("dslFqn"):
        lines.append(f"- dslFqn: `{entity['dslFqn']}`")
    for key, value in (entity.get("dslConfig") or {}).items():
        if isinstance(value, list):
            value = ", ".join(str(v) for v in value)  # noqa: PLW2901
        lines.append(f"- {key}: `{value}`")
    if entity.get("locationId") is not None:
        lines.append(location_line(entity))
    if entity.get("sourceUrl"):
        lines.append(f"- defined in: `{entity['sourceUrl']}`")
    return "\n".join(lines)


def location_line(entity: dict) -> str:
    return (
        f"- locationId: `{entity['locationId']}` "
        f"(kind=`{entity.get('locationKind')}`, key=`{entity.get('locationKey')}`)"
    )


def column(col: dict) -> Column:
    return Column(
        name=col["name"],
        displayName=col.get("displayName"),
        dataType=DataType(col["dataType"]),
        dataTypeDisplay=col.get("dataTypeDisplay"),
        ordinalPosition=col.get("ordinalPosition"),
        description=col.get("description"),
        constraint=Constraint(col["constraint"]) if col.get("constraint") else None,
    )


def pipeline_description(pipeline: dict) -> str:
    return f"DI DSL {pipeline.get('dslKind', '')} pipeline `{pipeline.get('dslFqn', pipeline['name'])}`".strip()


def columns_lineage(edge: dict, fqn_map: dict[str, str]) -> tuple[dict, ...]:
    """Column pairs re-addressed to the quoted entity FQNs."""
    from_fqn, to_fqn = fqn_map[edge["fromEntity"]], fqn_map[edge["toEntity"]]

    def readdress(column_fqn: str, payload_entity: str, entity_fqn: str) -> str:
        return entity_fqn + column_fqn[len(payload_entity) :]

    return tuple(
        {
            **mapping,
            "fromColumns": [readdress(c, edge["fromEntity"], from_fqn) for c in mapping.get("fromColumns", [])],
            "toColumn": readdress(mapping["toColumn"], edge["toEntity"], to_fqn),
        }
        for mapping in edge.get("columnsLineage") or []
    )


# -- plan ------------------------------------------------------------------


class _PlanBuilder:
    def __init__(
        self,
        analysis: UnitAnalysis,
        context: MapperContext,
        versions: dict[str, str],
        container_names: Mapping[str, str] | None = None,
        module_pipeline: bool = True,
    ) -> None:
        self.payload = analysis.payload
        self.unit = analysis.unit
        self.context = context
        self.versions = versions
        self.container_names = container_names or {}
        self.module_pipeline = module_pipeline
        self.services = self.payload["services"]
        self.fqn_map: dict[str, str] = {}
        self.plan = LigaPlan()

    def build(self) -> LigaPlan:
        self._databases()
        for table in self.payload["tables"]:
            self._table(table)
        for container in self.payload.get("containers") or []:
            self._container(container)
        for pipeline in self.payload["pipelines"]:
            self._pipeline(pipeline)
        if self.unit.is_module and self.module_pipeline:
            self._module_pipeline()
        self._lineage()
        return self.plan

    def _extension(self, entity: dict) -> dict:
        extension = {LIGA_SOURCE: self.context.liga_source}
        if entity.get("locationId") is not None:
            extension[LOCATION_ID] = entity["locationId"]
        if location_path_of(entity):
            extension[LOCATION_PATH] = location_path_of(entity)
        return extension

    def _databases(self) -> None:
        if not self.payload["tables"]:
            return
        database = self.payload["database"]["name"]
        db_service = self.services["database"]
        note = f"Created by {self.context.label} service {self.context.service_name}"
        self.plan.databases.append(CreateDatabaseRequest(name=database, service=db_service, description=note))
        database_fqn = fqn._build(db_service, database)
        for schema in self.payload["databaseSchemas"]:
            self.plan.schemas.append(
                CreateDatabaseSchemaRequest(
                    name=schema["name"], displayName=schema.get("displayName"), database=database_fqn, description=note
                )
            )

    def _table(self, table: dict) -> None:
        database = self.payload["database"]["name"]
        schema = table["databaseSchema"].rsplit(".", 1)[-1]
        schema_fqn = fqn._build(self.services["database"], database, schema)
        entity_fqn = fqn._build(self.services["database"], database, schema, table["name"])
        self.fqn_map[table["fullyQualifiedName"]] = entity_fqn
        request = CreateTableRequest(
            name=table["name"],
            displayName=table.get("displayName"),
            databaseSchema=schema_fqn,
            tableType=TableType(table.get("tableType", "Regular")),
            description=description(table),
            sourceUrl=table.get("sourceUrl"),
            columns=[column(c) for c in table["columns"]],
            tableConstraints=[TableConstraint.model_validate(c) for c in table.get("tableConstraints") or []] or None,
            extension=self._extension(table),
        )
        self.plan.assets.append(self._asset(TABLE, entity_fqn, request, table))

    def _container(self, container: dict) -> None:
        name = self.container_names.get(container["name"], container["name"])
        entity_fqn = fqn._build(self.services["storage"], name)
        self.fqn_map[container["fullyQualifiedName"]] = entity_fqn
        request = CreateContainerRequest(
            name=name,
            displayName=container.get("displayName") or (container["name"] if name != container["name"] else None),
            service=self.services["storage"],
            description=description(container),
            sourceUrl=container.get("sourceUrl"),
            prefix=container.get("prefix") or None,
            dataModel=ContainerDataModel(isPartitioned=False, columns=[column(c) for c in container["columns"]])
            if container.get("columns")
            else None,
            extension=self._extension(container),
        )
        self.plan.assets.append(self._asset(CONTAINER, entity_fqn, request, container))

    @staticmethod
    def _asset(kind: str, entity_fqn: str, request, entity: dict) -> LigaAsset:
        location_id = entity.get("locationId")
        return LigaAsset(
            kind,
            entity_fqn,
            request,
            location_id,
            location_line(entity) if location_id is not None else None,
            location_path_of(entity) if kind == CONTAINER else None,
        )

    def _pipeline_request(self, name, display_name, text, source_url, tasks, version) -> CreatePipelineRequest:
        extension = {LIGA_SOURCE: self.context.liga_source}
        if version:
            extension[LIGA_VERSION] = version
        return CreatePipelineRequest(
            name=name,
            displayName=display_name,
            service=self.context.service_name,
            description=text,
            sourceUrl=source_url,
            tasks=tasks,
            extension=extension,
        )

    def _pipeline(self, pipeline: dict) -> None:
        version = self.versions.get(pipeline["displayName"])
        text = pipeline_description(pipeline) + (f"\n- deployed version: `{version}`" if version else "")
        tasks = [Task(**{k: v for k, v in t.items() if v is not None}) for t in pipeline.get("tasks", [])]
        request = self._pipeline_request(
            pipeline["name"], pipeline.get("displayName"), text, pipeline.get("sourceUrl"), tasks, version
        )
        self.plan.pipelines.append(LigaPipeline(pipeline["displayName"], request, version))

    def _module_pipeline(self) -> None:
        """A BSL module has no `pipeline` block: the module itself is the pipeline, its files the tasks."""
        name = om_name(self.unit.name)
        tasks = [Task(name=om_name(PurePosixPath(f.name).stem), displayName=f.name) for f in self.unit.files]
        text = f"BSL module `{self.unit.name}` ({len(self.unit.files)} DSL files)"
        version = self.versions.get(self.unit.name)
        request = self._pipeline_request(name, self.unit.name, text, None, tasks, version)
        self.plan.pipelines.append(LigaPipeline(self.unit.name, request, version))

    def _edge_pipeline(self, edge: dict) -> str | None:
        names = {p.name for p in self.plan.pipelines}
        pipeline = next((name for name in edge.get("pipelines", []) if name in names), None)
        if pipeline is None and self.unit.is_module:
            pipeline = self.unit.name
        return pipeline

    def _lineage(self) -> None:
        for edge in self.payload["lineage"]:
            if edge["fromEntity"] not in self.fqn_map or edge["toEntity"] not in self.fqn_map:
                continue
            self.plan.lineage.append(
                LineageSpec(
                    from_fqn=self.fqn_map[edge["fromEntity"]],
                    from_type=edge.get("fromType", TABLE),
                    to_fqn=self.fqn_map[edge["toEntity"]],
                    to_type=edge.get("toType", TABLE),
                    pipeline=self._edge_pipeline(edge),
                    columns_lineage=columns_lineage(edge, self.fqn_map),
                )
            )


def build_plan(analysis: UnitAnalysis, context: MapperContext) -> LigaPlan:
    """The requests one analysed unit publishes."""
    versions = {name: facts.version for name, facts in analysis.unit.facts.items()}
    return _PlanBuilder(analysis, context, versions).build()


def _shared_container_names(analyses: Mapping[str, UnitAnalysis]) -> dict[str, dict[str, str]]:
    """Per module, the container names other modules use for a different location, renamed `<module>_<name>`."""
    locations: dict[str, set] = {}
    for analysis in analyses.values():
        for container in analysis.payload.get("containers") or []:
            location = container.get("locationId") or container.get("prefix")
            locations.setdefault(container["name"], set()).add(location)
    shared = {name for name, found in locations.items() if len(found) > 1}
    return {
        module: {
            c["name"]: om_name(f"{module}_{c['name']}")
            for c in analysis.payload.get("containers") or []
            if c["name"] in shared
        }
        for module, analysis in analyses.items()
    }


def _merge(plan: LigaPlan, part: LigaPlan) -> None:
    for target, items, key in (
        (plan.databases, part.databases, lambda r: model_str(r.name)),
        (plan.schemas, part.schemas, lambda r: model_str(r.name)),
        (plan.assets, part.assets, lambda a: a.fqn),
        (plan.pipelines, part.pipelines, lambda p: p.name),
        (plan.lineage, part.lineage, lambda e: (e.from_fqn, e.to_fqn, e.pipeline)),
    ):
        seen = {key(item) for item in target}
        target.extend(item for item in items if key(item) not in seen)


def plan_unit(
    engine, unit: DslUnit, config: PublishConfig, overrides: Mapping[str, str], context: MapperContext
) -> tuple[UnitAnalysis, LigaPlan]:
    """Analyse a unit and build what it publishes.

    A BSL Designer unit is analysed one sub-BSL at a time: the engine keys destinations by
    name, and sub-BSLs reuse a name (CustomerEntityDest1, retainZ) for different paths, which
    analysed together collapse into one container that flips between them on every run. A
    name used for different locations becomes one container per sub-BSL; the unit stays one
    pipeline.
    """
    versions = {name: facts.version for name, facts in unit.facts.items()}
    modules: dict[str, list] = {}
    for dsl_file in unit.files:
        modules.setdefault(dsl_file.module, []).append(dsl_file)
    if len(modules) <= 1:
        analysis = engine.analyse(unit, config, overrides)
        return analysis, _PlanBuilder(analysis, context, versions).build()
    analyses = {
        module: engine.analyse(replace(unit, files=tuple(files), failures=()), config, overrides)
        for module, files in modules.items()
    }
    renames = _shared_container_names(analyses)
    plan = LigaPlan()
    for module, analysis in analyses.items():
        _merge(plan, _PlanBuilder(analysis, context, versions, renames[module], module_pipeline=False).build())
    first = next(iter(analyses.values()))
    whole = UnitAnalysis(
        unit,
        first.payload,
        [error for analysis in analyses.values() for error in analysis.errors],
        [warning for analysis in analyses.values() for warning in analysis.warnings] + list(unit.failures),
    )
    pipeline = _PlanBuilder(whole, context, versions)
    pipeline._module_pipeline()
    _merge(plan, pipeline.plan)
    return whole, plan
