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
"""Liga-JupyterHub against a fake JupyterHub 4.1 at the HTTP boundary and a fake Kubernetes API."""

import json
import uuid
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import pytest

from metadata.generated.schema.api.data.createPipeline import CreatePipelineRequest
from metadata.generated.schema.entity.data.pipeline import PipelineStatus, StatusType
from metadata.generated.schema.entity.services.connections.pipeline.ligaJupyterHubConnection import (
    LigaJupyterHubConnection,
)
from metadata.generated.schema.entity.services.pipelineService import PipelineConnection
from metadata.generated.schema.type.customProperty import PropertyType
from metadata.generated.schema.type.entityReference import EntityReference
from metadata.ingestion.api.parser import get_connection_class
from metadata.ingestion.models.pipeline_status import OMetaPipelineStatus
from metadata.ingestion.ometa.utils import model_str
from metadata.ingestion.source.pipeline.ligajupyterhub import mapping
from metadata.ingestion.source.pipeline.ligajupyterhub.connection import HubClients, LigaJupyterHubChecks
from metadata.ingestion.source.pipeline.ligajupyterhub.hub_client import (
    HubError,
    LigaJupyterHubClient,
    Server,
    hub_base,
    limits_from_text,
    parse_profiles,
)
from metadata.ingestion.source.pipeline.ligajupyterhub.k8s_client import PullerImages, ServerPod, puller_images
from metadata.ingestion.source.pipeline.ligajupyterhub.metadata import LigaJupyterHubSource

SPAWN_HTML = (Path(__file__).parents[2] / "resources" / "liga" / "jupyterhub_spawn.html").read_text()
HUB = "http://hub.test:8686"
XSRF = "xsrf-cookie"
STARTED = "2026-12-28T09:00:00.000000Z"
STARTED_MS = 1798448400000
IMAGE_0 = "ligadatainc/dismain:datasciencel4"


def user(name, servers):
    return {"name": name, "admin": False, "servers": servers}


ALICE = user(
    "alice",
    {
        "": {
            "name": "",
            "ready": True,
            "pending": None,
            "started": STARTED,
            "last_activity": "2026-12-28T10:30:00.000000Z",
            "url": "/user/alice/",
            "user_options": {"profile": "datascience-small-16gx2"},
        }
    },
)
BOB = user(
    "bob",
    {"gpu": {"name": "gpu", "ready": True, "started": STARTED, "url": "/user/bob/gpu/", "user_options": {}}},
)


class FakeResponse:
    def __init__(self, status_code=200, body="", url="", headers=None):
        self.status_code = status_code
        self.text = body if isinstance(body, str) else json.dumps(body)
        self.url = url
        self.headers = headers or {}
        self.ok = status_code < 400

    def json(self):
        return json.loads(self.text)


class FakeHub:
    """A JupyterHub 4.1 with LDAP form login: alice/pw logs in; `admin` decides whether users can be listed."""

    def __init__(self, users=(), admin=True, token=None):
        self.users = list(users)
        self.admin = admin
        self.token = token
        self.cookies = {}
        self.verify = None
        self.logins = 0
        self.calls = []

    def expire_session(self):
        self.cookies.pop("session", None)

    def request(self, method, url, params=None, data=None, headers=None, allow_redirects=True, timeout=None):
        path = url.removeprefix(HUB)
        headers = headers or {}
        self.calls.append((method, path, headers))
        if path == "/hub/api/":
            return FakeResponse(body={"version": "4.1.6"})
        if path == "/hub/login" and method == "GET":
            self.cookies["_xsrf"] = XSRF
            return FakeResponse(body='<form><input name="_xsrf" value="xsrf-cookie"></form>')
        if path == "/hub/login":
            if data["password"] != "pw" or data["_xsrf"] != XSRF:
                return FakeResponse(body="<form>Invalid username or password</form>")
            self.logins += 1
            self.cookies["session"] = "s"
            return FakeResponse(302, headers={"location": "/hub/spawn"})
        if path == "/hub/spawn":
            if "session" not in self.cookies:
                return FakeResponse(body="<form>login</form>", url=f"{HUB}/hub/login?next=%2Fhub%2Fspawn")
            return FakeResponse(body=SPAWN_HTML, url=url)
        if path == "/hub/api/users":
            by_token = self.token and headers.get("Authorization") == f"token {self.token}"
            by_session = "session" in self.cookies and headers.get("X-XSRFToken") == XSRF and self.admin
            if not (by_token or by_session):
                return FakeResponse(403, body={"status": 403, "message": "Forbidden"})
            return FakeResponse(body=self.users)
        return FakeResponse(404, body="not found")


def connection(**overrides):
    values = {
        "type": "LigaJupyterHub",
        "hubUrl": f"{HUB}/hub/spawn",
        "username": "alice",
        "password": "pw",
        **overrides,
    }
    return LigaJupyterHubConnection.model_validate(values)


def hub_client(hub, **overrides):
    return LigaJupyterHubClient(connection(**overrides), hub)


class TestParsing:
    def test_profiles_come_in_page_order_with_their_slug_name_and_default(self):
        profiles = parse_profiles(SPAWN_HTML)

        assert [p.slug for p in profiles][:2] == ["datascience-small-16gx2", "datascience-medium-32gx4"]
        assert len(profiles) == 7
        assert profiles[0].display_name == "Datascience (Small-16Gx2)"
        assert profiles[0].description == "Python 3.11 16G mem with 2 cores"
        assert [p.default for p in profiles] == [True] + [False] * 6

    def test_resources_are_read_from_the_profile_text(self):
        small, _, tensorflow = parse_profiles(SPAWN_HTML)[:3]

        assert (small.memory, small.cpu) == ("16G", 2.0)
        assert (tensorflow.memory, tensorflow.cpu) == ("16G", 2.0)
        assert limits_from_text("4 CPU, 32Gi RAM, 2 GPUs") == {"cpu": 4.0, "memory": "32Gi", "gpu": 2}

    def test_profile_options_are_keyed_without_the_kubespawner_prefix(self):
        gpu = parse_profiles(SPAWN_HTML)[-1]

        assert [o["value"] for o in gpu.options["image"]] == [
            "ligadatainc/dismain:cuda12",
            "ligadatainc/dismain:cuda11",
        ]
        assert gpu.display_name == "GPU (custom image)"
        assert gpu.gpu == 1

    @pytest.mark.parametrize(
        "url", [HUB, f"{HUB}/", f"{HUB}/hub", f"{HUB}/hub/", f"{HUB}/hub/spawn", f"{HUB}/hub/login?next=x"]
    )
    def test_any_hub_page_url_gives_the_server_root(self, url):
        assert hub_base(url) == HUB

    def test_a_hub_behind_a_path_prefix_keeps_the_prefix(self):
        assert hub_base("https://gateway.test/aifabric/hub/spawn") == "https://gateway.test/aifabric"

    def test_puller_containers_give_the_image_of_each_profile_index(self):
        containers = [
            SimpleNamespace(name="image-pull-singleuser", image="jupyter/base:1"),
            SimpleNamespace(name="image-pull-singleuser-profilelist-0", image=IMAGE_0),
            SimpleNamespace(name="image-pull-singleuser-profilelist-2", image="ligadatainc/tf:2.14"),
            SimpleNamespace(name="pause", image="registry.k8s.io/pause:3.9"),
        ]

        images = puller_images(containers)

        assert images.by_profile == {0: IMAGE_0, 2: "ligadatainc/tf:2.14"}
        assert images.default == "jupyter/base:1"


class TestClient:
    def test_profiles_are_read_after_a_form_login_with_the_xsrf_cookie(self):
        hub = FakeHub()

        profiles = hub_client(hub).profiles()

        assert len(profiles) == 7
        assert hub.logins == 1

    def test_an_expired_session_logs_in_again(self):
        hub = FakeHub()
        client = hub_client(hub)
        client.profiles()
        hub.expire_session()

        assert len(client.profiles()) == 7
        assert hub.logins == 2

    def test_a_rejected_login_is_reported(self):
        with pytest.raises(HubError, match="rejected the login"):
            hub_client(FakeHub(), password="wrong").profiles()

    def test_servers_are_listed_with_the_session_and_the_xsrf_header(self):
        hub = FakeHub(users=[ALICE, BOB])

        servers = hub_client(hub).servers()

        assert [(s.user, s.name, s.profile) for s in servers] == [
            ("alice", "(default)", "datascience-small-16gx2"),
            ("bob", "gpu", None),
        ]
        assert ("GET", "/hub/api/users", {"X-XSRFToken": XSRF}) in hub.calls

    def test_servers_are_listed_with_an_api_token_without_a_login(self):
        hub = FakeHub(users=[ALICE], admin=False, token="t0k")

        servers = hub_client(hub, username=None, password=None, apiToken="t0k").servers()

        assert [s.user for s in servers] == ["alice"]
        assert hub.logins == 0

    def test_a_non_admin_login_cannot_list_servers(self):
        with pytest.raises(HubError, match="denied the user list"):
            hub_client(FakeHub(users=[ALICE], admin=False)).servers()


class TestMapping:
    def test_profiles_get_the_puller_image_of_their_index_and_slots_past_the_page_become_placeholders(self):
        profiles = parse_profiles(SPAWN_HTML)
        environments = mapping.build_environments(profiles, PullerImages(by_profile={0: IMAGE_0, 9: "x/nine:1"}))

        assert environments[0].images == [IMAGE_0]
        assert environments[6].images == ["ligadatainc/dismain:cuda12", "ligadatainc/dismain:cuda11"]
        assert (environments[-1].slug, environments[-1].on_spawn_page) == ("profile-9", False)

    def test_an_environment_is_a_pipeline_carrying_its_images(self):
        environment = mapping.build_environments(parse_profiles(SPAWN_HTML), PullerImages(by_profile={0: IMAGE_0}))[0]

        request = mapping.environment_request(environment, "hub", f"{HUB}/hub/spawn", "Liga-JupyterHub:hub")

        assert model_str(request.name) == "datascience-small-16gx2"
        assert request.displayName == "Datascience (Small-16Gx2)"
        assert request.extension.root == {"ligaSource": "Liga-JupyterHub:hub", "ligaImages": IMAGE_0}
        assert "2 CPU, 16G memory" in model_str(request.description)
        assert str(request.sourceUrl.root) == f"{HUB}/hub/spawn"

    def test_a_server_belongs_to_its_profile_else_to_the_profile_with_its_image(self):
        environments = mapping.build_environments(parse_profiles(SPAWN_HTML), PullerImages(by_profile={1: IMAGE_0}))
        server = Server("bob", "x", STARTED, None, True, None, None, None, None)

        assert mapping.environment_of(server, IMAGE_0, environments).slug == "datascience-medium-32gx4"
        assert mapping.environment_of(server, "other/image:1", environments) is None

    def test_a_running_server_is_a_pending_run_keyed_by_its_start(self):
        server = Server("alice", "(default)", STARTED, "2026-12-28T10:30:00Z", True, None, "/user/alice/", None, None)
        pod = ServerPod("alice", "", IMAGE_0, "node-3", "2", "16G", None)

        status = mapping.server_status(server, pod, IMAGE_0)

        assert status.executionId == f"alice/(default)/{STARTED}"
        assert (status.timestamp.root, status.executionStatus) == (STARTED_MS, StatusType.Pending)
        assert status.parameters["node"] == "node-3"
        assert status.parameters["image"] == IMAGE_0

    def test_a_stopped_server_closes_its_run_at_its_last_activity(self):
        server = Server("alice", "(default)", STARTED, "2026-12-28T10:30:00Z", True, None, None, None, None)

        closed = mapping.stopped_status(mapping.server_status(server, None, None))

        assert closed.executionStatus == StatusType.Successful
        assert closed.endTime.root == STARTED_MS + 90 * 60 * 1000


class FakeOpenMetadata:
    config = None

    def __init__(self, statuses=()):
        self.statuses = list(statuses)

    def get_by_name(self, entity, fqn, fields=None):
        return None

    def get_entity_custom_properties(self, entity_type):
        return []

    def create_or_update_custom_property(self, record):
        pass

    def get_property_type_ref(self, data_type):
        return PropertyType(EntityReference(id=uuid.uuid4(), type="type"))

    def list_pipeline_statuses(self, fqn, start_ts, end_ts, limit=None):
        return list(self.statuses)


class FakeKubernetes:
    namespace, image_puller = "jphub", "continuous-image-puller"

    def __init__(self, config):
        pass

    def images(self):
        return PullerImages(by_profile={0: IMAGE_0, 6: "ligadatainc/dismain:cuda12"})

    def server_pods(self):
        return [ServerPod("bob", "gpu", "ligadatainc/dismain:cuda12", "gpu-node", "8", "64G", "1")]


def run_source(hub, metadata=None, **overrides):
    values = connection(**overrides).model_dump(mode="json", exclude_none=True)
    for secret in ("password", "apiToken"):
        if overrides.get(secret):
            values[secret] = overrides[secret]
    values.setdefault("password", "pw")
    config = {
        "type": "ligajupyterhub",
        "serviceName": "hub",
        "serviceConnection": {"config": values},
        "sourceConfig": {"config": {"type": "PipelineMetadata"}},
    }
    metadata = metadata or FakeOpenMetadata()
    package = "metadata.ingestion.source.pipeline.ligajupyterhub.connection"
    with (
        patch("metadata.ingestion.source.pipeline.pipeline_service.PipelineServiceSource.test_connection"),
        patch(f"{package}.LigaJupyterHubClient", lambda c: LigaJupyterHubClient(c, hub)),
        patch(f"{package}.HubKubernetes", FakeKubernetes),
    ):
        source = LigaJupyterHubSource.create(config, metadata)
    source.context.get().pipeline_service = "hub"
    source.prepare()
    records = []
    for environment in source.get_pipelines_list():
        records += [e.right for e in source.yield_pipeline(environment) if e.right is not None]
        records += [e.right for e in source.yield_pipeline_status(environment) if e.right is not None]
    return records


def statuses_of(records):
    return {(r.pipeline_fqn, r.pipeline_status.executionId, r.pipeline_status.executionStatus) for r in records}


class TestSource:
    def test_each_profile_is_a_pipeline_with_the_images_kubernetes_reports(self):
        records = run_source(FakeHub(), kubernetes={"enabled": True})
        pipelines = {model_str(r.name): r for r in records if isinstance(r, CreatePipelineRequest)}

        assert len(pipelines) == 7
        assert pipelines["datascience-small-16gx2"].extension.root["ligaImages"] == IMAGE_0
        assert "ligaImages" not in pipelines["datascience-medium-32gx4"].extension.root

    def test_active_servers_are_pending_runs_of_their_environment(self):
        records = run_source(FakeHub(users=[ALICE, BOB]), kubernetes={"enabled": True})
        runs = [r for r in records if isinstance(r, OMetaPipelineStatus)]

        assert statuses_of(runs) == {
            ("hub.datascience-small-16gx2", f"alice/(default)/{STARTED}", StatusType.Pending),
            ("hub.gpu-custom", f"bob/gpu/{STARTED}", StatusType.Pending),
        }
        (bob,) = [r for r in runs if r.pipeline_fqn == "hub.gpu-custom"]
        assert bob.pipeline_status.parameters["node"] == "gpu-node"

    def test_a_run_whose_server_is_gone_is_closed(self):
        gone = PipelineStatus(
            timestamp=STARTED_MS - 1000,
            executionStatus=StatusType.Pending,
            executionId="carol/(default)/earlier",
            parameters={"lastActivity": STARTED},
        )
        records = run_source(FakeHub(users=[ALICE]), FakeOpenMetadata(statuses=[gone]))
        closed = [
            r.pipeline_status
            for r in records
            if isinstance(r, OMetaPipelineStatus) and r.pipeline_status.executionId == "carol/(default)/earlier"
        ]

        assert {c.executionStatus for c in closed} == {StatusType.Successful}
        assert {c.endTime.root for c in closed} == {STARTED_MS}

    def test_servers_can_be_left_out(self):
        records = run_source(FakeHub(users=[ALICE]), includeServers=False)

        assert not [r for r in records if isinstance(r, OMetaPipelineStatus)]
        assert [r for r in records if isinstance(r, CreatePipelineRequest)]

    def test_environments_are_written_when_the_account_may_not_list_servers(self):
        records = run_source(FakeHub(users=[ALICE], admin=False))

        assert len([r for r in records if isinstance(r, CreatePipelineRequest)]) == 7
        assert not [r for r in records if isinstance(r, OMetaPipelineStatus)]

    def test_the_connection_filter_drops_environments(self):
        records = run_source(FakeHub(), pipelineFilterPattern={"includes": ["^pyspark"]})

        assert sorted(model_str(r.name) for r in records) == [
            "pyspark-large-64g-mem-with-8-core",
            "pyspark-medium-32g-mem-with-4-core",
        ]


class TestChecks:
    def checks(self, hub, kubernetes=None, **overrides):
        clients = HubClients(hub=hub_client(hub, **overrides), kubernetes=kubernetes)
        return LigaJupyterHubChecks(SimpleNamespace(client=clients))

    def test_access_reports_the_hub_version(self):
        assert self.checks(FakeHub()).check_access().summary == "JupyterHub 4.1.6"

    def test_environments_count_the_spawn_profiles(self):
        assert "7" in self.checks(FakeHub()).get_environments().summary

    def test_images_are_skipped_without_kubernetes_and_counted_with_it(self):
        assert "off" in self.checks(FakeHub()).get_images().summary
        assert self.checks(FakeHub(), FakeKubernetes(None)).get_images().summary.startswith("2 profile image(s)")


class TestServiceType:
    def test_the_framework_finds_the_connection_from_the_service_type(self):
        """OpenMetadata derives `<module>.<type>Connection` from the type: the schema title must match it."""
        assert get_connection_class("LigaJupyterHub", PipelineConnection) is LigaJupyterHubConnection
