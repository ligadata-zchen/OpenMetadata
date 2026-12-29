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
"""Exists -> update, else create: what the Liga source sinks for a table it finds or not."""

import uuid

import pytest

from metadata.generated.schema.api.data.createTable import CreateTableRequest
from metadata.generated.schema.entity.data.table import Column, DataType, Table
from metadata.generated.schema.type.entityReference import EntityReference
from metadata.ingestion.models.patch_request import (
    ALLOWED_COMMON_PATCH_FIELDS,
    ARRAY_ENTITY_FIELDS,
    RESTRICT_UPDATE_LIST,
    PatchRequest,
    build_patch,
)
from metadata.ingestion.source.pipeline.liga_common.om_mapper import (
    TABLE,
    LigaAsset,
    location_path_of,
    normalize_location_path,
)
from metadata.ingestion.source.pipeline.liga_common.reconcile import (
    ReconcileOptions,
    follow_up_patch,
    merge_location_description,
    reconcile,
)

FQN = "hive.dsl.flare4_k8.CCN_CDR"
LOCATION_ID = 1459052675471647637
LINE = "- locationId: `1459052675471647637` (kind=`dbsql`, key=`dbsql:hive_con_flare4_k8_ccn_cdr`)"
LIGA_SOURCE = "Liga-DI:prod"


def asset():
    request = CreateTableRequest(
        name="CCN_CDR",
        displayName="flare4_k8.CCN_CDR",
        databaseSchema="hive.dsl.flare4_k8",
        description=f"DI DSL destination (hdfs)\n{LINE}",
        columns=[
            Column(name="msisdn", dataType=DataType.STRING, ordinalPosition=1),
            Column(name="charge", dataType=DataType.DOUBLE, ordinalPosition=2),
        ],
        extension={"locationId": LOCATION_ID, "ligaSource": LIGA_SOURCE},
    )
    return LigaAsset(TABLE, FQN, request, LOCATION_ID, LINE)


def existing(description="Ingested by the Hive connector", extension=None, columns=("msisdn",)):
    return Table(
        id=uuid.uuid4(),
        name="CCN_CDR",
        fullyQualifiedName=FQN,
        databaseSchema=EntityReference(id=uuid.uuid4(), type="databaseSchema"),
        description=description,
        columns=[
            Column(name=name, dataType=DataType.VARCHAR, dataLength=20, ordinalPosition=position)
            for position, name in enumerate(columns, start=1)
        ],
        extension=extension,
    )


def sink_patch(record: PatchRequest):
    """The JSON patch the metadata-rest sink sends for this record."""
    return build_patch(
        record.original_entity,
        record.new_entity,
        allowed_fields=ALLOWED_COMMON_PATCH_FIELDS,
        restrict_update_fields=RESTRICT_UPDATE_LIST,
        array_entity_fields=ARRAY_ENTITY_FIELDS,
        override_metadata=record.override_metadata,
    )


def patch_paths(record: PatchRequest):
    patch = sink_patch(record)
    return sorted({op["path"].split("/")[1] for op in patch.patch}) if patch else []


def test_a_missing_table_is_created_with_its_location_and_owner():
    record = reconcile(None, asset(), ReconcileOptions())

    assert isinstance(record, CreateTableRequest)
    assert record.extension.root == {"locationId": LOCATION_ID, "ligaSource": LIGA_SOURCE}


def test_a_liga_managed_table_is_fully_updated():
    table = existing(description="old facts", extension={"ligaSource": LIGA_SOURCE})

    record = reconcile(table, asset(), ReconcileOptions())

    assert isinstance(record, PatchRequest)
    assert [c.name.root for c in record.new_entity.columns] == ["msisdn", "charge"]
    assert record.new_entity.extension.root == {"ligaSource": LIGA_SOURCE, "locationId": LOCATION_ID}
    assert {"columns", "description", "extension"} <= set(patch_paths(record))


def test_a_foreign_table_only_gets_its_location_id_and_description_line():
    table = existing()

    record = reconcile(table, asset(), ReconcileOptions())

    assert [c.name.root for c in record.new_entity.columns] == ["msisdn"]
    assert record.new_entity.extension.root == {"locationId": LOCATION_ID}
    assert record.new_entity.description.root == f"Ingested by the Hive connector\n{LINE}"
    assert patch_paths(record) == ["description", "extension"]


def test_a_foreign_table_columns_follow_the_dsl_when_asked():
    record = reconcile(existing(), asset(), ReconcileOptions(update_foreign_columns=True))

    assert [c.name.root for c in record.new_entity.columns] == ["msisdn", "charge"]


def test_a_different_location_id_is_kept_unless_overwrite_is_on():
    table = existing(extension={"locationId": 42})

    kept = reconcile(table, asset(), ReconcileOptions())
    replaced = reconcile(table, asset(), ReconcileOptions(location_overwrite=True))

    assert kept.new_entity.extension.root["locationId"] == 42
    assert replaced.new_entity.extension.root["locationId"] == LOCATION_ID


def test_an_unchanged_table_produces_an_empty_patch():
    current = asset()
    table = existing(
        description=current.request.description.root,
        extension={"locationId": LOCATION_ID, "ligaSource": LIGA_SOURCE},
        columns=(),
    ).model_copy(update={"columns": current.request.columns, "displayName": current.request.displayName})

    record = reconcile(table, current, ReconcileOptions())

    assert sink_patch(record) is None


def test_the_location_line_replaces_an_older_one():
    text = "facts\n- locationId: `1` (kind=`fs`, key=`old`)\n- defined in: `x.dsl#L1`"

    merged = merge_location_description(text, LINE)

    assert merged == f"facts\n{LINE}\n- defined in: `x.dsl#L1`"


def test_follow_up_patch_restores_an_extension_the_create_dropped():
    created = existing(description=asset().request.description.root)

    record = follow_up_patch(created, asset(), ReconcileOptions())

    assert record.new_entity.extension.root == {"locationId": LOCATION_ID, "ligaSource": LIGA_SOURCE}
    assert patch_paths(record) == ["extension"]


def test_follow_up_patch_is_skipped_when_the_create_kept_everything():
    created = existing(
        description=asset().request.description.root,
        extension={"locationId": LOCATION_ID, "ligaSource": LIGA_SOURCE},
    )

    assert follow_up_patch(created, asset(), ReconcileOptions()) is None


@pytest.mark.parametrize(
    ("path", "expected"),
    [
        ("hdfs://ldpns/user/ldprod//cdr/", "/user/ldprod/cdr"),
        ("/user/ldprod/cdr", "/user/ldprod/cdr"),
        ("hdfs://nn1:8020/", "/"),
        ("abfss://lz@acct.dfs.core.windows.net/raw/x", "/raw/x"),
        ("${HDFS_OUTPUT}/x", None),
        ("", None),
    ],
)
def test_location_paths_drop_scheme_host_and_separators(path, expected):
    assert normalize_location_path(path) == expected


def test_only_a_single_folder_is_a_location_path():
    assert location_path_of({"paths": ["hdfs://ns/lz/a/", "/lz/a"]}) == "/lz/a"
    assert location_path_of({"paths": ["/lz/a", "/lz/b"]}) is None
    assert location_path_of({}) is None


def test_a_liga_hdfs_table_is_foreign_and_its_location_is_kept_without_a_warning(caplog):
    table = existing(extension={"ligaSource": "Liga-HBase:hb", "locationId": 7, "locationPath": "/apps/hbase/data/t"})
    current = LigaAsset(TABLE, FQN, asset().request, LOCATION_ID, LINE, "/apps/hbase/data/t")

    record = reconcile(table, current, ReconcileOptions())

    assert record.new_entity.columns == table.columns
    assert record.new_entity.extension.root == {
        "ligaSource": "Liga-HBase:hb",
        "locationId": 7,
        "locationPath": "/apps/hbase/data/t",
    }
    assert "keeps locationId" not in caplog.text
