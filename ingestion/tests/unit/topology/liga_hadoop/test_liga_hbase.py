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
"""Liga-HBase against a fake WebHDFS holding an HBase root (namespaces, tables, regions, column families)."""

import uuid
from types import SimpleNamespace
from unittest.mock import patch

import pytest
from tests.unit.topology.liga_hadoop.fakes import NN1, FakeWebHdfs, status

from metadata.generated.schema.entity.data.table import DataType, TableType
from metadata.generated.schema.entity.services.connections.database.ligaHBaseConnection import LigaHBaseConnection
from metadata.generated.schema.type.customProperty import PropertyType
from metadata.generated.schema.type.entityReference import EntityReference
from metadata.ingestion.ometa.utils import model_str
from metadata.ingestion.source.database.ligahbase import connection as hbase_connection
from metadata.ingestion.source.database.ligahbase.connection import HBaseAccess, LigaHBaseChecks
from metadata.ingestion.source.database.ligahbase.layout import HBaseLayout, rootdir_path
from metadata.ingestion.source.database.ligahbase.metadata import LigaHBaseSource
from metadata.ingestion.source.liga_hadoop import access as hadoop_access
from metadata.ingestion.source.liga_hadoop.access import HdfsAccess
from metadata.ingestion.source.liga_hadoop.kerberos import KerberosSettings
from metadata.ingestion.source.liga_hadoop.webhdfs import HdfsError, WebHdfsClient
from metadata.ingestion.source.storage.ligahdfs.mapping import location_id

PRINCIPAL = "om_ingest@LDP.TEST"
DATA = "/apps/hbase/data/data"


class FakeHBaseHdfs(FakeWebHdfs):
    def __init__(self):
        super().__init__(standby=None)
        self.tree = {
            DATA: [status("default", "DIRECTORY"), status("hbase", "DIRECTORY"), status("telco", "DIRECTORY")],
            f"{DATA}/default": [],
            f"{DATA}/hbase": [status("meta", "DIRECTORY"), status("namespace", "DIRECTORY")],
            f"{DATA}/hbase/meta": [status("1588230740", "DIRECTORY")],
            f"{DATA}/hbase/meta/1588230740": [status("info", "DIRECTORY")],
            f"{DATA}/hbase/namespace": [],
            f"{DATA}/telco": [status("subscribers", "DIRECTORY")],
            f"{DATA}/telco/subscribers": [
                status(".tabledesc", "DIRECTORY"),
                status(".tmp", "DIRECTORY"),
                status("5f2c1a", "DIRECTORY"),
                status("9b7e44", "DIRECTORY"),
            ],
            f"{DATA}/telco/subscribers/5f2c1a": [
                status(".regioninfo", length=40),
                status("recovered.edits", "DIRECTORY"),
                status("profile", "DIRECTORY"),
                status("usage", "DIRECTORY"),
            ],
        }


def config(**overrides):
    values = {
        "type": "LigaHBase",
        "kerberos": {"principal": PRINCIPAL},
        "namenodeUrls": [NN1],
        "hbaseRootDir": "hdfs://ldpns/apps/hbase/data",
        **overrides,
    }
    return LigaHBaseConnection.model_validate(values)


def access_for(fake, rootdir="/apps/hbase/data"):
    client = WebHdfsClient([NN1], session=fake)
    hdfs = HdfsAccess(
        client=client, ticket=SimpleNamespace(settings=KerberosSettings(PRINCIPAL)), discovery=None, roots=[]
    )
    return HBaseAccess(hdfs=hdfs, layout=HBaseLayout(client, rootdir))


class FakeOpenMetadata:
    config = None

    def es_search_from_fqn(self, entity_type, fqn_search_string, fields=None):
        return []

    def get_by_name(self, entity, fqn, fields=None):
        return None

    def get_entity_custom_properties(self, entity_type):
        return []

    def create_or_update_custom_property(self, record):
        pass

    def get_property_type_ref(self, data_type):
        return PropertyType(EntityReference(id=uuid.uuid4(), type="type"))


def make_source(**overrides):
    workflow = {
        "type": "ligahbase",
        "serviceName": "ldp_hbase",
        "serviceConnection": {"config": config(**overrides).model_dump(mode="json", exclude_none=True)},
        "sourceConfig": {"config": {"type": "DatabaseMetadata"}},
    }
    with (
        patch("metadata.ingestion.source.database.common_nosql_source.CommonNoSQLSource.test_connection"),
        patch.object(hbase_connection, "connect", lambda c: access_for(FakeHBaseHdfs())),
    ):
        source = LigaHBaseSource.create(workflow, FakeOpenMetadata())
    source.context.get().database_service = "ldp_hbase"
    source.context.get().database = "hbase"
    source.prepare()
    return source


def tables_of(source, schema):
    source.context.get().database_schema = schema
    requests = []
    for name_and_type in source.query_table_names_and_types(schema):
        requests += [e.right for e in source.yield_table((name_and_type.name, name_and_type.type_)) if e.right]
    return requests


class TestSource:
    def test_namespaces_are_schemas_without_the_system_namespace(self):
        source = make_source()

        assert list(source.get_database_names()) == ["hbase"]
        assert source.get_schema_name_list() == ["default", "telco"]
        assert make_source(includeSystemNamespace=True).get_schema_name_list() == ["default", "hbase", "telco"]

    def test_a_table_has_the_row_key_and_its_column_families(self):
        (table,) = tables_of(make_source(), "telco")

        assert model_str(table.name) == "subscribers"
        assert table.displayName == "telco:subscribers"
        assert table.tableType == TableType.Regular
        assert [(model_str(c.name), c.dataType) for c in table.columns] == [
            ("rowkey", DataType.BINARY),
            ("profile", DataType.MAP),
            ("usage", DataType.MAP),
        ]
        assert "2 region(s)" in model_str(table.description)
        assert model_str(table.databaseSchema) == "ldp_hbase.hbase.telco"

    def test_a_table_carries_the_location_id_of_its_hdfs_folder(self):
        (table,) = tables_of(make_source(), "telco")

        assert table.extension.root["locationId"] == location_id(f"{DATA}/telco/subscribers")
        assert table.extension.root["ligaSource"] == "Liga-HBase:ldp_hbase"

    def test_an_empty_namespace_has_no_tables(self):
        assert tables_of(make_source(), "default") == []


class TestConnect:
    def test_the_root_directory_may_be_a_full_hdfs_uri(self):
        assert rootdir_path("hdfs://ldpns/apps/hbase/data/") == "/apps/hbase/data"
        assert rootdir_path("/apps/hbase/data") == "/apps/hbase/data"

    def test_without_a_root_directory_or_ambari_the_fix_is_named(self):
        ticket = SimpleNamespace(ensure=lambda: None, http_auth=lambda: None, settings=KerberosSettings(PRINCIPAL))
        with (
            patch.object(hadoop_access, "ticket_for", lambda s: ticket),
            patch.object(hadoop_access, "WebHdfsClient", lambda *a, **k: None),
            pytest.raises(HdfsError, match="root directory unknown"),
        ):
            hbase_connection.connect(config(hbaseRootDir=None))


class TestChecks:
    def checks(self):
        return LigaHBaseChecks(SimpleNamespace(client=access_for(FakeHBaseHdfs())))

    def test_access_names_the_principal_and_root(self):
        assert self.checks().check_access().summary == f"{PRINCIPAL}: /apps/hbase/data"

    def test_namespaces_and_tables_are_counted(self):
        checks = self.checks()

        assert "3" in checks.get_namespaces().summary
        assert "3" in checks.get_tables().summary
