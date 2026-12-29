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
"""Liga-HDFS against a fake WebHDFS / Ambari / KDC: containers, the folder picker, connect and test connection."""

import uuid
from types import SimpleNamespace
from unittest.mock import patch

import pytest
from tests.unit.topology.liga_hadoop.fakes import NN1, NN2, FakeAmbari, FakeKdc, FakeWebHdfs

from metadata.generated.schema.entity.automations.ligaSourceBrowseRequest import LigaSourceBrowseRequest
from metadata.generated.schema.entity.automations.response.ligaSourceBrowseResponse import Kind
from metadata.generated.schema.entity.data.container import FileFormat
from metadata.generated.schema.entity.data.table import DataType
from metadata.generated.schema.entity.services.connections.storage.ligaHDFSConnection import LigaHDFSConnection
from metadata.generated.schema.entity.services.storageService import StorageConnection
from metadata.generated.schema.type.customProperty import PropertyType
from metadata.generated.schema.type.entityReference import EntityReference
from metadata.ingestion.api.parser import get_connection_class
from metadata.ingestion.ometa.utils import model_str
from metadata.ingestion.source.liga_hadoop import access as hadoop_access
from metadata.ingestion.source.liga_hadoop.access import HdfsAccess
from metadata.ingestion.source.liga_hadoop.ambari import AmbariClient
from metadata.ingestion.source.liga_hadoop.kerberos import KerberosSettings, KerberosTicket
from metadata.ingestion.source.liga_hadoop.webhdfs import WebHdfsClient
from metadata.ingestion.source.storage.ligahdfs import browse as hdfs_browse
from metadata.ingestion.source.storage.ligahdfs import connection as hdfs_connection
from metadata.ingestion.source.storage.ligahdfs.connection import LigaHdfsChecks
from metadata.ingestion.source.storage.ligahdfs.mapping import location_id
from metadata.ingestion.source.storage.ligahdfs.metadata import LigaHdfsSource

PRINCIPAL = "om_ingest/edge@LDP.TEST"


def connection_config(**overrides):
    values = {"type": "LigaHDFS", "kerberos": {"principal": PRINCIPAL}, "namenodeUrls": [NN1, NN2], **overrides}
    return LigaHDFSConnection.model_validate(values)


def access_for(fake, roots=("/user/ldprod",)):
    ticket = SimpleNamespace(settings=KerberosSettings(PRINCIPAL))
    return HdfsAccess(client=WebHdfsClient([NN1, NN2], session=fake), ticket=ticket, discovery=None, roots=list(roots))


class FakeOpenMetadata:
    """Containers by FQN and id, filled by what the source writes."""

    config = None

    def __init__(self):
        self.by_fqn, self.by_id = {}, {}

    def get_by_name(self, entity, fqn, fields=None):
        return self.by_fqn.get(fqn)

    def get_by_id(self, entity, entity_id, nullable=True, fields=None):
        return self.by_id.get(str(model_str(entity_id)))

    def es_search_from_fqn(self, entity_type, fqn_search_string, fields=None):
        return []

    def get_entity_custom_properties(self, entity_type):
        return []

    def create_or_update_custom_property(self, record):
        pass

    def get_property_type_ref(self, data_type):
        return PropertyType(EntityReference(id=uuid.uuid4(), type="type"))

    def sink(self, request):
        parent = (
            self.by_id[str(request.parent.id.root)].fullyQualifiedName.root
            if request.parent
            else model_str(request.service)
        )
        name = model_str(request.name)
        fqn = f"{parent}.{name}" if "." not in name else f'{parent}."{name}"'
        entity = SimpleNamespace(id=SimpleNamespace(root=uuid.uuid4()), fullyQualifiedName=SimpleNamespace(root=fqn))
        self.by_fqn[fqn] = entity
        self.by_id[str(entity.id.root)] = entity
        return fqn


def run_source(fake, metadata=None, **overrides):
    metadata = metadata or FakeOpenMetadata()
    config = {
        "type": "ligahdfs",
        "serviceName": "ldp_hdfs",
        "serviceConnection": {"config": connection_config(**overrides).model_dump(mode="json", exclude_none=True)},
        "sourceConfig": {"config": {"type": "StorageMetadata"}},
    }
    with (
        patch("metadata.ingestion.source.storage.storage_service.StorageServiceSource.test_connection"),
        patch.object(hdfs_connection, "connect", lambda c: access_for(fake, hdfs_connection.configured_roots(c))),
    ):
        source = LigaHdfsSource.create(config, metadata)
    source.context.get().objectstore_service = "ldp_hdfs"
    source.prepare()
    written = {}
    for details in source.get_containers():
        for either in source.yield_create_container_requests(details):
            written[metadata.sink(either.right)] = either.right
    return source, written


class TestSource:
    def test_containers_follow_the_folders_down_to_each_dataset(self):
        _, written = run_source(FakeWebHdfs(standby=None))

        assert sorted(written) == [
            "ldp_hdfs.user_ldprod",
            "ldp_hdfs.user_ldprod.cdr",
            "ldp_hdfs.user_ldprod.raw",
            "ldp_hdfs.user_ldprod.raw.events",
        ]
        assert written["ldp_hdfs.user_ldprod"].displayName == "/user/ldprod"

    def test_a_partitioned_parquet_dataset_carries_its_schema_partition_key_and_location(self):
        _, written = run_source(FakeWebHdfs(standby=None))
        cdr = written["ldp_hdfs.user_ldprod.cdr"]

        columns = [(model_str(c.name), c.dataType) for c in cdr.dataModel.columns]
        assert columns == [
            ("msisdn", DataType.STRING),
            ("duration", DataType.INT),
            ("charge", DataType.DOUBLE),
            ("ts", DataType.TIMESTAMP),
            ("date_key", DataType.STRING),
        ]
        assert cdr.dataModel.isPartitioned is True
        assert cdr.fileFormats == [FileFormat.parquet]
        assert cdr.fullPath == "hdfs://nn1.test/user/ldprod/cdr"
        assert cdr.extension.root["locationId"] == location_id("/user/ldprod/cdr")
        assert cdr.extension.root["locationPath"] == "/user/ldprod/cdr"
        assert cdr.size == 1234

    def test_a_csv_dataset_is_cataloged_without_a_schema(self):
        _, written = run_source(FakeWebHdfs(standby=None))
        events = written["ldp_hdfs.user_ldprod.raw.events"]

        assert events.fileFormats == [FileFormat.csv]
        assert events.dataModel is None
        assert written["ldp_hdfs.user_ldprod.raw"].fileFormats is None

    def test_the_filter_pattern_drops_datasets_and_the_folders_that_only_led_to_them(self):
        _, written = run_source(FakeWebHdfs(standby=None), containerFilterPattern={"excludes": [".*/raw/.*"]})

        assert sorted(written) == ["ldp_hdfs.user_ldprod", "ldp_hdfs.user_ldprod.cdr"]

    def test_an_unreadable_folder_keeps_existing_containers(self):
        source, written = run_source(FakeWebHdfs(standby=None), hdfsRoots=["/user/ldprod", "/missing"])

        assert source._listing_incomplete is True
        assert "ldp_hdfs.user_ldprod.cdr" in written

    def test_deletion_spares_the_containers_other_connectors_publish_into_the_service(self):
        metadata = FakeOpenMetadata()
        source, _ = run_source(FakeWebHdfs(standby=None), metadata)
        dsl = SimpleNamespace(
            fullyQualifiedName=SimpleNamespace(root="ldp_hdfs.CCN_CDR_out"),
            extension=SimpleNamespace(root={"ligaSource": "Liga-DI:prod"}),
        )
        own = SimpleNamespace(
            fullyQualifiedName=SimpleNamespace(root="ldp_hdfs.gone"),
            extension=SimpleNamespace(root={"ligaSource": "Liga-HDFS:ldp_hdfs"}),
        )
        metadata.list_all_entities = lambda entity, fields=None, params=None: iter([dsl, own])
        deleted = []
        with patch(
            "metadata.ingestion.source.storage.storage_service.delete_entity_from_source",
            lambda metadata, entity_type, entity_source_state, recursive, params: (
                deleted.append(set(entity_source_state)) or iter(())
            ),
        ):
            list(source.mark_containers_as_deleted())

        assert "ldp_hdfs.CCN_CDR_out" in deleted[0]
        assert "ldp_hdfs.gone" not in deleted[0]

    def test_the_framework_finds_the_connection_from_the_service_type(self):
        assert get_connection_class("LigaHDFS", StorageConnection) is LigaHDFSConnection


def browse_request(action, path=""):
    return LigaSourceBrowseRequest.model_validate(
        {
            "action": action,
            "connectionType": "LigaHDFS",
            "serviceType": "Storage",
            "connection": {"config": connection_config().model_dump(mode="json", exclude_none=True)},
            "path": path,
        }
    )


class TestBrowse:
    def browse(self, action, path=""):
        with patch.object(hdfs_browse, "connect", lambda c: access_for(FakeWebHdfs(standby=None))):
            return hdfs_browse.browse(browse_request(action, path))

    def test_the_picker_opens_at_the_first_folder_and_marks_datasets(self):
        response = self.browse("LIST_FOLDER")

        assert [(i.name, i.kind) for i in response.items] == [
            ("cdr", Kind.dataset),
            ("notes", Kind.folder),
            ("raw", Kind.folder),
        ]
        assert response.items[0].partitionKeys == ["date_key"]
        assert response.items[0].id == "/user/ldprod/cdr"

    def test_a_dataset_preview_shows_columns_and_first_rows(self):
        content = self.browse("PREVIEW", "/user/ldprod/cdr").content

        assert "parquet, partitioned by date_key" in content
        assert "msisdn  STRING" in content
        assert "2348000000001" in content

    def test_a_csv_file_preview_shows_its_first_lines(self):
        content = self.browse("PREVIEW", "/user/ldprod/raw/events").content

        assert "event_id,msisdn,kind" in content

    def test_a_missing_folder_is_an_error_not_an_exception(self):
        response = self.browse("LIST_FOLDER", "/missing")

        assert "not found" in response.error


class TestConnect:
    def test_namenodes_come_from_ambari_and_a_simple_auth_filter_gets_the_principal_name(self, tmp_path):
        keytab = tmp_path / "ldp.keytab"
        keytab.write_bytes(b"\x05\x02")
        config = connection_config(
            namenodeUrls=[],
            kerberos={"principal": PRINCIPAL, "keytabPath": str(keytab)},
            ambari={"ambariUrl": "http://ambari.test:8080", "username": "viewer", "password": "pw"},
        )
        ticket = KerberosTicket(KerberosSettings.from_config(config.kerberos), run=FakeKdc())

        def ambari(url, cluster, auth, verify, timeout):
            return AmbariClient(url, cluster, auth, verify, timeout, session=FakeAmbari())

        with (
            patch.object(hadoop_access, "ticket_for", lambda s: ticket),
            patch.object(hadoop_access, "AmbariClient", ambari),
        ):
            access = hdfs_connection.connect(config)

        assert access.client.bases == [f"{NN2}/webhdfs/v1", f"{NN1}/webhdfs/v1"]
        assert (access.client.pseudo_user, access.client.auth) == ("om_ingest", None)
        assert access.filesystem == "hdfs://ldpns"
        assert access.roots == ["/user/ldprod"]

    def test_without_ambari_or_namenodes_the_fix_is_named(self):
        ticket = SimpleNamespace(ensure=lambda: None, settings=KerberosSettings(PRINCIPAL))
        with (
            patch.object(hadoop_access, "ticket_for", lambda s: ticket),
            pytest.raises(Exception, match="No NameNode"),
        ):
            hdfs_connection.connect(connection_config(namenodeUrls=[]))


class TestChecks:
    def checks(self):
        access = access_for(FakeWebHdfs(standby=None))
        return LigaHdfsChecks(SimpleNamespace(client=access))

    def test_access_names_the_principal(self):
        assert self.checks().check_access().summary == PRINCIPAL

    def test_folders_are_listed(self):
        assert "4" in self.checks().list_folders().summary

    def test_one_dataset_schema_is_read(self):
        assert self.checks().read_schema().summary == "/user/ldprod/cdr: parquet, 4 column(s)"
