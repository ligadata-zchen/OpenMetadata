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
"""The "Discover from Ambari" browse action of the Liga-HDFS / Liga-HBase / Liga-Ranger forms."""

from types import SimpleNamespace
from unittest.mock import patch

from tests.unit.topology.liga_hadoop.fakes import FakeAmbari

from metadata.automations.execute_runner import run_workflow
from metadata.generated.schema.entity.automations.ligaSourceBrowseRequest import LigaSourceBrowseRequest
from metadata.generated.schema.entity.services.connections.database.ligaHBaseConnection import LigaHBaseConnection
from metadata.generated.schema.entity.services.connections.metadata.ligaRangerConnection import LigaRangerConnection
from metadata.ingestion.source.liga_hadoop import discover as discover_module
from metadata.ingestion.source.liga_hadoop.ambari import AmbariClient
from metadata.ingestion.source.liga_hadoop.discover import discover

AMBARI = {"ambariUrl": "http://ambari.test:8080", "username": "viewer", "password": "pw"}
KERBEROS = {"principal": "om_ingest@LDP.TEST"}


def fake_ambari(denied=False):
    def make(url, cluster, auth, verify, timeout):
        make.auth = auth
        return AmbariClient(url, cluster, auth, verify, timeout, session=FakeAmbari(denied=denied))

    return make


def hbase_config(**overrides):
    return LigaHBaseConnection.model_validate(
        {"type": "LigaHBase", "kerberos": KERBEROS, "ambari": AMBARI, **overrides}
    )


class TestDiscover:
    def test_the_cluster_settings_come_back_for_the_form(self):
        with patch.object(discover_module, "AmbariClient", fake_ambari()):
            found = discover(hbase_config()).discovery

        assert (found.cluster, found.stack, found.realm) == ("ldprod", "HDP-3.1", "LDP.TEST")
        assert found.namenodeUrls == ["http://nn2.test:50070", "http://nn1.test:50070"]
        assert found.hbaseRootDir == "hdfs://ldpns/apps/hbase/data"
        assert found.rangerUrl == "http://ranger.test:6080"
        assert found.webhdfsAuthentication == "simple"
        assert any("hadoop.http.authentication.type" in p for p in found.problems)

    def test_without_an_ambari_user_the_kerberos_ticket_logs_in(self):
        make = fake_ambari()
        ticket = SimpleNamespace(http_auth=lambda: "spnego")
        config = hbase_config(ambari={"ambariUrl": AMBARI["ambariUrl"]})
        with (
            patch.object(discover_module, "AmbariClient", make),
            patch.object(discover_module, "ticket_for", lambda s: ticket),
        ):
            assert discover(config).discovery.cluster == "ldprod"

        assert make.auth == "spnego"

    def test_without_an_ambari_url_the_form_says_so(self):
        assert discover(hbase_config(ambari=None)).error == "Set the Ambari URL first"

    def test_a_rejected_ambari_login_is_an_error_not_an_exception(self):
        with patch.object(discover_module, "AmbariClient", fake_ambari(denied=True)):
            assert "Ambari denied access" in discover(hbase_config()).error


class TestBrowseDispatch:
    def test_the_ranger_form_discovers_through_the_browse_automation(self):
        import metadata.automations.liga_browse

        config = LigaRangerConnection.model_validate(
            {"type": "LigaRanger", "hostPort": "http://placeholder:6080", "kerberos": KERBEROS, "ambari": AMBARI}
        )
        request = LigaSourceBrowseRequest.model_validate(
            {
                "action": "DISCOVER",
                "connectionType": "LigaRanger",
                "serviceType": "Metadata",
                "connection": {"config": config.model_dump(mode="json", exclude_none=True) | {"ambari": AMBARI}},
            }
        )
        responses = []
        metadata = SimpleNamespace(
            patch_automation_workflow_response=lambda wf, response, status: responses.append(response)
        )
        with patch.object(discover_module, "AmbariClient", fake_ambari()):
            run_workflow.dispatch(LigaSourceBrowseRequest)(request, SimpleNamespace(), metadata)

        assert responses[0].discovery.rangerUrl == "http://ranger.test:6080"
