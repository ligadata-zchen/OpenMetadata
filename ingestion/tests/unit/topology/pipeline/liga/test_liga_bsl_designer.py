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
"""The BSL Designer source: the online equivalent of a volume of BSL module folders."""

from pathlib import Path

import pytest

from metadata.generated.schema.entity.automations.ligaSourceBrowseRequest import (
    LigaSourceBrowseRequest,
)
from metadata.generated.schema.entity.services.connections.pipeline.liga.bslApiSource import (
    BslDesigner,
)
from metadata.ingestion.source.pipeline.liga_common.browse import browse
from metadata.ingestion.source.pipeline.liga_common.bsl_client import (
    BslDesignerClient,
    BslDesignerError,
)
from metadata.ingestion.source.pipeline.liga_common.engine import PublishConfig
from metadata.ingestion.source.pipeline.liga_common.fetchers import BslApiFetcher
from metadata.ingestion.source.pipeline.ligabsl.connection import LIGA_BSL_ENGINE

VAS = Path(__file__).resolve().parents[3] / "resources" / "liga" / "bsllineage" / "bsls" / "vas"
HOST = "https://bsl:3955"
API = f"{HOST}/api"


class FakeResponse:
    def __init__(self, status, payload):
        self.status_code = status
        self.ok = 200 <= status < 300
        self._payload = payload
        self.text = str(payload)

    def json(self):
        return self._payload


def node(bsl_id, name, files, subs=()):
    return {"bslId": bsl_id, "bslName": name, "version": 2, "files": files, "subBsls": list(subs)}


def dsl(kind, content, override=None):
    return {"type": kind, "content": content, "fileNameOverride": override}


class FakeBslDesigner:
    """The BSL Designer API at the HTTP boundary, shaped like its real responses."""

    def __init__(self, trees, rejected=False):
        self.verify = True
        self.trees = trees
        self.rejected = rejected
        self.logins = []
        self.tokens = []
        self.expire_next = False

    def post(self, url, json, timeout):
        assert url == f"{API}/auth/login"
        self.logins.append(json)
        if self.rejected:
            return FakeResponse(401, {"message": "Bad credentials", "status": 401})
        return FakeResponse(200, {"status": 200, "data": {"token": f"tok{len(self.logins)}", "refreshToken": "r"}})

    def get(self, url, headers, timeout):
        self.tokens.append(headers["Authorization"])
        if self.expire_next:
            self.expire_next = False
            return FakeResponse(401, "")
        path = url.removeprefix(API)
        if path == "/bsl/all/latest":
            listing = [
                {"id": tree["bslId"], "name": tree["bslName"], "version": tree["version"], "parentId": None}
                for tree in self.trees.values()
            ]
            listing.append({"id": "sub-1", "name": "A_SUB", "version": 1, "parentId": "a"})
            return FakeResponse(200, {"status": 200, "data": listing})
        bsl_id, version, _ = path.removeprefix("/bsl/").split("/")
        assert version == "2"
        return FakeResponse(200, {"status": 200, "data": self.trees[bsl_id]})


TREES = {
    "a": node(
        "a",
        "ORDERS",
        [dsl("ENTITY", "entity orders"), dsl("UPDATER_AND_SNAPSHOT", "upd orders"), dsl("CACHE", "caches")],
        [node("a1", "ORDERS_SUB", [dsl("ENTITY", "entity sub"), dsl("POPULATE_CACHE", "populate", "custom.dsl")])],
    ),
    "b": node("b", "BILLING", [dsl("ENTITY", "entity billing")]),
}


def config(**overrides):
    return BslDesigner.model_validate(
        {"sourceType": "BslApi", "hostPort": HOST, "username": "me@x.com", "password": "pw", **overrides}
    )


def client(trees=TREES, **overrides):
    session = FakeBslDesigner(trees, **overrides)
    return BslDesignerClient(config(), session), session


class TestClient:
    def test_logs_in_once_and_sends_the_token_as_bearer(self):
        bsl, session = client()

        bsl.bsls()
        bsl.bsls()

        assert session.logins == [{"email": "me@x.com", "password": "pw"}]
        assert session.tokens == ["Bearer tok1", "Bearer tok1"]

    def test_an_api_base_url_is_accepted_as_is(self):
        bsl = BslDesignerClient(config(hostPort=f"{API}/"), FakeBslDesigner(TREES))

        assert [b.name for b in bsl.bsls()] == ["BILLING", "ORDERS"]

    def test_only_top_level_bsls_are_listed_sorted_by_name(self):
        bsl, _ = client()

        listed = bsl.bsls()

        assert [(b.id, b.name, b.version) for b in listed] == [("b", "BILLING", 2), ("a", "ORDERS", 2)]

    def test_an_expired_token_logs_in_again(self):
        bsl, session = client()
        bsl.bsls()
        session.expire_next = True

        bsl.bsls()

        assert len(session.logins) == 2
        assert session.tokens[-1] == "Bearer tok2"

    def test_a_rejected_login_is_reported(self):
        bsl, _ = client(rejected=True)

        with pytest.raises(BslDesignerError, match="rejected the login"):
            bsl.bsls()

    def test_the_bsl_tree_becomes_module_files_named_like_the_volume(self):
        bsl, _ = client()
        (_, orders) = bsl.bsls()

        files = bsl.files(orders)

        assert [(f.name, f.text) for f in files] == [
            ("ORDERS.entity.dsl", "entity orders"),
            ("ORDERS.entity.upd.state1.dsl", "upd orders"),
            ("ORDERS.caches.dsl", "caches"),
            ("ORDERS_SUB.entity.dsl", "entity sub"),
            ("custom.dsl", "populate"),
        ]


class TestFetcher:
    def test_each_selected_bsl_is_one_module_unit_with_its_latest_version(self):
        bsl, _ = client()

        (unit,) = BslApiFetcher(config(bsls=["ORDERS"]), client=bsl).units()

        assert (unit.name, unit.is_module) == ("ORDERS", True)
        assert len(unit.files) == 5
        assert (unit.facts["ORDERS"].flare_id, unit.facts["ORDERS"].version) == ("a", "2")

    def test_no_selection_ingests_every_top_level_bsl(self):
        bsl, _ = client()

        assert [u.name for u in BslApiFetcher(config(), client=bsl).units()] == ["BILLING", "ORDERS"]

    def test_a_selected_bsl_that_no_longer_exists_is_reported(self):
        bsl, _ = client()

        units = list(BslApiFetcher(config(bsls=["ORDERS", "GONE"]), client=bsl).units())

        assert [u.name for u in units] == ["ORDERS", "GONE"]
        assert units[1].files == ()
        assert "GONE" in units[1].failures[0]

    def test_real_bsl_files_from_the_designer_parse_as_one_module(self):
        files = sorted(VAS.glob("*.dsl"))
        kinds = {
            "entity.dsl": "ENTITY",
            "entity.upd.state1.dsl": "UPDATER_AND_SNAPSHOT",
            "cahces.dsl": "POPULATE_CACHE",
        }
        tree = node(
            "v",
            "VAS",
            [
                dsl(next((k for suffix, k in kinds.items() if f.name.endswith(suffix)), "CACHE"), f.read_text())
                for f in files
            ],
        )
        bsl, _ = client({"v": tree})

        (unit,) = BslApiFetcher(config(), client=bsl).units()
        analysis = LIGA_BSL_ENGINE.analyse(unit, PublishConfig("db", "lz", "svc", include_dsl_objects=True), {})

        assert analysis.errors == []
        assert analysis.payload["tables"]


def browse_request(action, path=""):
    return LigaSourceBrowseRequest.model_validate(
        {
            "action": action,
            "connectionType": "LigaBSL",
            "path": path,
            "connection": {
                "config": {
                    "type": "LigaBSL",
                    "dslSource": config().model_dump(mode="json", exclude_none=True),
                    "publish": {"databaseServiceName": "db", "storageServiceName": "lz"},
                }
            },
        }
    )


class TestBrowse:
    def test_lists_the_top_level_bsls(self):
        response = browse(browse_request("LIST_BSLS"), FakeBslDesigner(TREES))

        assert response.error is None
        assert [(i.id, i.name, i.kind.value, i.version) for i in response.items] == [
            ("b", "BILLING", "bsl", "2"),
            ("a", "ORDERS", "bsl", "2"),
        ]

    def test_previews_every_file_of_a_bsl(self):
        response = browse(browse_request("PREVIEW", "ORDERS"), FakeBslDesigner(TREES))

        assert response.error is None
        assert "// ORDERS_SUB.entity.dsl" in response.content
        assert "entity sub" in response.content
        assert response.content.index("ORDERS.entity.dsl") < response.content.index("custom.dsl")

    def test_a_rejected_login_is_an_error_not_a_listing(self):
        response = browse(browse_request("LIST_BSLS"), FakeBslDesigner(TREES, rejected=True))

        assert response.items == []
        assert "rejected the login" in response.error
