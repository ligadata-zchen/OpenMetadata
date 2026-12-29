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
The Liga-BSL source end to end over a real BSL module, with only the OpenMetadata
API replaced by an in-memory store that plays the sink.
"""

import uuid
from pathlib import Path
from unittest.mock import patch

import pytest

from metadata.generated.schema.api.data.createContainer import CreateContainerRequest
from metadata.generated.schema.api.data.createPipeline import CreatePipelineRequest
from metadata.generated.schema.api.data.createTable import CreateTableRequest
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
from metadata.generated.schema.type.customProperty import PropertyType
from metadata.generated.schema.type.entityReference import EntityReference
from metadata.ingestion.models.barrier import Barrier
from metadata.ingestion.models.ometa_lineage import OMetaLineageRequest
from metadata.ingestion.models.patch_request import PatchRequest
from metadata.ingestion.ometa.utils import model_str
from metadata.ingestion.source.pipeline.ligabsl.metadata import LigaBSLSource
from metadata.ingestion.source.pipeline.ligadi.metadata import LigaDISource

RESOURCES = Path(__file__).resolve().parents[3] / "resources" / "liga"
SERVICE = "liga_bsl_test"
FOREIGN_TABLE = "liga_db.dsl.com_mtn_fivebyfive_CachesPackage.DimUc18DataRevProduct"


class FakeOpenMetadata:
    """The OpenMetadata API: entities by FQN, filled by what the source writes."""

    config = None

    def __init__(self):
        self.entities = {}
        self.registered_properties = []

    def get_by_name(self, entity, fqn, fields=None):
        # the real API refuses a field the entity type does not have (a Container has no columns)
        unknown = [field for field in fields or [] if field not in entity.model_fields]
        if unknown:
            raise ValueError(f"Invalid field name {unknown[0]}")
        return self.entities.get((entity, fqn))

    def list_all_entities(self, entity, fields=None, params=None):
        service = (params or {}).get("service", "")
        return iter(
            e
            for (kind, entity_fqn), e in self.entities.items()
            if kind is entity and entity_fqn.startswith(f"{service}.")
        )

    def get_entity_custom_properties(self, entity_type):
        return []

    def create_or_update_custom_property(self, record):
        self.registered_properties.append(
            (record.entity_type.__name__, model_str(record.createCustomPropertyRequest.name))
        )

    def get_property_type_ref(self, data_type):
        return PropertyType(EntityReference(id=uuid.uuid4(), type="type"))

    def store(self, entity_type, entity_fqn, **fields):
        entity = entity_type.model_validate({"id": str(uuid.uuid4()), "fullyQualifiedName": entity_fqn, **fields})
        self.entities[(entity_type, entity_fqn)] = entity
        return entity

    def sink(self, record):
        """What the metadata-rest sink would persist."""
        if isinstance(record, CreateTableRequest):
            schema = model_str(record.databaseSchema)
            self.store(
                Table,
                f"{schema}.{model_str(record.name)}",
                name=model_str(record.name),
                columns=[c.model_dump() for c in record.columns],
                databaseSchema={"id": str(uuid.uuid4()), "type": "databaseSchema"},
                description=model_str(record.description),
                extension=record.extension.root,
            )
        elif isinstance(record, CreateContainerRequest):
            self.store(
                Container,
                f"{model_str(record.service)}.{model_str(record.name)}",
                name=model_str(record.name),
                service={"id": str(uuid.uuid4()), "type": "storageService"},
                description=model_str(record.description),
                extension=record.extension.root,
            )
        elif isinstance(record, CreatePipelineRequest):
            self.store(
                Pipeline,
                f"{SERVICE}.{model_str(record.name)}",
                name=model_str(record.name),
                service={"id": str(uuid.uuid4()), "type": "pipelineService"},
                description=model_str(record.description),
                extension=record.extension.root,
            )


def workflow_source():
    return {
        "type": "ligabsl",
        "serviceName": SERVICE,
        "serviceConnection": {
            "config": {
                "type": "LigaBSL",
                "dslSource": {
                    "sourceType": "Volume",
                    "rootPath": str(RESOURCES / "bsllineage" / "bsls"),
                    "selections": ["OOB"],
                },
                "publish": {"databaseServiceName": "liga_db", "storageServiceName": "liga_lz"},
            }
        },
        "sourceConfig": {"config": {"type": "PipelineMetadata", "includeLineage": True}},
    }


def run_source(source_class, config, metadata):
    """All records the source yields, in order; each is written to `metadata` as the sink would."""
    with patch("metadata.ingestion.source.pipeline.pipeline_service.run_test_connection"):
        source = source_class.create(config, metadata)
    source.context.get().pipeline_service = SERVICE
    records = []
    for node in (source.topology.liga_asset, source.topology.pipeline):
        for either in source.process_nodes([node]):
            assert either.left is None, either.left
            if either.right is not None:
                records.append(either.right)
                metadata.sink(either.right)
    records += [either.right for either in source.process_pipeline_bulk_lineage() if either.right is not None]
    return [r.lineage_request if isinstance(r, OMetaLineageRequest) else r for r in records]


@pytest.fixture(scope="module")
def run():
    """All records the source yields, in order, and the store they left behind."""
    metadata = FakeOpenMetadata()
    metadata.store(
        Table,
        FOREIGN_TABLE,
        name="DimUc18DataRevProduct",
        columns=[{"name": "hive_col", "dataType": "STRING", "ordinalPosition": 1}],
        databaseSchema={"id": str(uuid.uuid4()), "type": "databaseSchema"},
        description="Owned by the Hive connector",
    )
    return run_source(LigaBSLSource, workflow_source(), metadata), metadata


def di_workflow_source():
    return {
        "type": "ligadi",
        "serviceName": SERVICE,
        "serviceConnection": {
            "config": {
                "type": "LigaDI",
                "dslSource": {
                    "sourceType": "Volume",
                    "rootPath": str(RESOURCES / "dsllineage" / "dsls"),
                    "selections": ["CCN_CDR.dsl"],
                },
                "publish": {"databaseServiceName": "liga_db", "storageServiceName": "liga_lz"},
            }
        },
        "sourceConfig": {"config": {"type": "PipelineMetadata", "includeLineage": True}},
    }


def index_of(records, kind):
    return next(i for i, r in enumerate(records) if isinstance(r, kind))


def test_missing_target_services_are_created_first(run):
    records, _ = run

    assert isinstance(records[0], CreateDatabaseServiceRequest)
    assert isinstance(records[1], CreateStorageServiceRequest)


def test_the_liga_custom_properties_are_registered(run):
    _, metadata = run

    assert ("Table", "locationId") in metadata.registered_properties
    assert ("Container", "locationId") in metadata.registered_properties
    assert ("Pipeline", "ligaVersion") in metadata.registered_properties


def test_assets_are_flushed_before_pipelines_and_lineage(run):
    records, _ = run
    barriers = [i for i, r in enumerate(records) if isinstance(r, Barrier)]

    assert barriers[0] < index_of(records, CreateTableRequest) < barriers[1]
    assert barriers[1] < index_of(records, CreatePipelineRequest) < index_of(records, AddLineageRequest)


def test_an_existing_foreign_table_is_patched_not_recreated(run):
    records, _ = run
    patches = [r for r in records if isinstance(r, PatchRequest) and isinstance(r.original_entity, Table)]
    created = [model_str(r.name) for r in records if isinstance(r, CreateTableRequest)]

    assert "DimUc18DataRevProduct" not in created
    (foreign,) = [p for p in patches if model_str(p.original_entity.fullyQualifiedName) == FOREIGN_TABLE]
    assert [model_str(c.name) for c in foreign.new_entity.columns] == ["hive_col"]
    assert foreign.new_entity.extension.root == {"locationId": 9097159455112799072}
    assert foreign.new_entity.description.root.startswith("Owned by the Hive connector\n- locationId:")


def test_the_module_is_one_pipeline_with_its_files_as_tasks(run):
    records, _ = run
    (pipeline,) = [r for r in records if isinstance(r, CreatePipelineRequest)]

    assert model_str(pipeline.name) == "OOB"
    assert [t.displayName for t in pipeline.tasks] == sorted(t.displayName for t in pipeline.tasks)
    assert pipeline.extension.root == {"ligaSource": f"Liga-BSL:{SERVICE}"}


def test_every_edge_is_attributed_to_the_module_pipeline(run):
    records, metadata = run
    lineage = [r for r in records if isinstance(r, AddLineageRequest)]
    pipeline = metadata.get_by_name(Pipeline, f"{SERVICE}.OOB")

    assert lineage
    assert {r.edge.lineageDetails.pipeline.id.root for r in lineage} == {pipeline.id.root}


def test_a_second_run_patches_the_containers_the_first_one_created():
    metadata = FakeOpenMetadata()
    first = run_source(LigaDISource, di_workflow_source(), metadata)
    created = {model_str(r.name) for r in first if isinstance(r, CreateContainerRequest)}

    second = run_source(LigaDISource, di_workflow_source(), metadata)

    assert created
    assert not [r for r in second if isinstance(r, CreateContainerRequest)]
    assert {
        model_str(r.original_entity.name)
        for r in second
        if isinstance(r, PatchRequest) and isinstance(r.original_entity, Container)
    } == created


def test_a_dsl_container_reuses_the_liga_hdfs_container_of_the_same_folder():
    """Liga-HDFS cataloged the folder first: the DSL object points at that container, no duplicate is made."""
    first = run_source(LigaBSLSource, workflow_source(), FakeOpenMetadata())
    created = next(r for r in first if isinstance(r, CreateContainerRequest) and "locationPath" in r.extension.root)
    folder = created.extension.root["locationPath"]

    metadata = FakeOpenMetadata()
    hdfs = metadata.store(
        Container,
        "liga_lz.user_ldprod.landing",
        name="landing",
        service={"id": str(uuid.uuid4()), "type": "storageService"},
        prefix=folder,
        extension={"locationPath": folder, "locationId": 42, "ligaSource": "Liga-HDFS:liga_lz"},
    )
    records = run_source(LigaBSLSource, workflow_source(), metadata)

    assert model_str(created.name) not in {model_str(r.name) for r in records if isinstance(r, CreateContainerRequest)}
    (patched,) = [r for r in records if isinstance(r, PatchRequest) and r.original_entity.id == hdfs.id]
    assert model_str(patched.new_entity.name) == "landing"
    assert patched.new_entity.extension.root["ligaSource"] == "Liga-HDFS:liga_lz"
    assert patched.new_entity.extension.root["locationId"] == 42
    edges = [r for r in records if isinstance(r, AddLineageRequest)]
    assert any(hdfs.id.root in (e.edge.fromEntity.id.root, e.edge.toEntity.id.root) for e in edges)
