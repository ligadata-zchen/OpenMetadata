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
"""Where the DSL comes from: the mounted volume and the Flare 4 API."""

import base64
import json

import pytest

from metadata.generated.schema.entity.services.connections.pipeline.liga.flareSource import (
    Flare4Api,
)
from metadata.generated.schema.entity.services.connections.pipeline.liga.volumeSource import (
    MountedVolume,
)
from metadata.ingestion.source.pipeline.liga_common.engine import PublishConfig
from metadata.ingestion.source.pipeline.liga_common.fetchers import (
    FlareDIFetcher,
    VolumeFetcher,
)
from metadata.ingestion.source.pipeline.liga_common.flare_client import (
    FlareClient,
    FlareError,
    parse_env_variables,
)
from metadata.ingestion.source.pipeline.liga_common.volume import (
    VolumePathError,
    list_folder,
    resolve_under,
    volume_root,
)
from metadata.ingestion.source.pipeline.ligabsl.connection import LIGA_BSL_ENGINE
from metadata.ingestion.source.pipeline.ligadi.connection import LIGA_DI_ENGINE

PIPELINE_DSL = """package base is com.example
Data Integration Package Demo as
  define schema S as
    a: String
  end
  define fs origin o as
    json config c as
      schemaName: S
      lzFolders: ["${LZ}/in"]
    end
  end
end
"""


@pytest.fixture
def volume(tmp_path):
    (tmp_path / "voice").mkdir()
    (tmp_path / "voice" / "ucl.voice.entity.dsl").write_text(PIPELINE_DSL, encoding="utf-8")
    (tmp_path / "voice" / "ucl.voice.cache.dsl").write_text(PIPELINE_DSL, encoding="utf-8")
    (tmp_path / "sms" / "nested").mkdir(parents=True)
    (tmp_path / "sms" / "nested" / "ucl.sms.entity.dsl").write_text(PIPELINE_DSL, encoding="utf-8")
    (tmp_path / "voice" / "README.md").write_text("not a dsl", encoding="utf-8")
    (tmp_path / "envVars").mkdir()
    (tmp_path / "envVars" / "envVars.json").write_text(json.dumps({"EnvKV": {"${LZ}": "/data/lz"}}), encoding="utf-8")
    return tmp_path


def fetcher(root, per_module, selections=None):
    config = MountedVolume(sourceType="Volume", rootPath=str(root), selections=selections)
    return VolumeFetcher(config, LIGA_BSL_ENGINE.load_env_vars, per_module)


class TestVolume:
    def test_bsl_modules_are_the_folders_holding_dsl_files(self, volume):
        units = list(fetcher(volume, per_module=True).units())

        assert [u.name for u in units] == ["sms/nested", "voice"]
        assert [f.name for f in units[1].files] == ["voice/ucl.voice.cache.dsl", "voice/ucl.voice.entity.dsl"]
        assert all(u.is_module for u in units)

    def test_di_reads_every_selected_file_as_one_unit(self, volume):
        (unit,) = fetcher(volume, per_module=False, selections=["voice"]).units()

        assert [f.name for f in unit.files] == ["voice/ucl.voice.cache.dsl", "voice/ucl.voice.entity.dsl"]
        assert unit.env_vars == {"${LZ}": "/data/lz"}

    def test_a_selection_outside_the_root_is_refused(self, volume):
        with pytest.raises(VolumePathError):
            list(fetcher(volume / "voice", per_module=False, selections=["../sms"]).units())

    def test_a_symlink_out_of_the_root_is_refused(self, volume, tmp_path_factory):
        outside = tmp_path_factory.mktemp("outside")
        (volume / "escape").symlink_to(outside)

        with pytest.raises(VolumePathError):
            resolve_under(volume_root(str(volume)), "escape")

    def test_browsing_lists_folders_then_dsl_files_and_counts_module_files(self, volume):
        entries, truncated = list_folder(volume_root(str(volume)), "", "*.dsl")

        assert [(e.path, e.is_dir, e.dsl_file_count) for e in entries] == [
            ("envVars", True, 0),
            ("sms", True, 0),
            ("voice", True, 2),
        ]
        assert truncated is False

    def test_browsing_is_capped(self, volume):
        entries, truncated = list_folder(volume_root(str(volume)), "", "*.dsl", limit=2)

        assert len(entries) == 2
        assert truncated is True

    def test_a_missing_root_is_reported(self, tmp_path):
        with pytest.raises(VolumePathError, match="not a directory"):
            fetcher(tmp_path / "absent", per_module=False).check_access()


class TestEnvVars:
    def test_overrides_win_over_the_env_vars_file(self, volume):
        (unit,) = fetcher(volume, per_module=False, selections=["voice"]).units()

        sources, warnings = LIGA_DI_ENGINE.substitute(unit, {"LZ": "/override"})

        assert '"/override/in"' in sources[0][1]
        assert warnings == []

    def test_unresolved_placeholders_are_reported(self, volume):
        (unit,) = fetcher(volume, per_module=False, selections=["voice"]).units()
        unit = type(unit)(unit.name, unit.files, {})

        analysis = LIGA_DI_ENGINE.analyse(unit, PublishConfig("db", "lz", "svc"), {})

        assert any("${LZ}" in w for w in analysis.warnings)

    def test_flare_master_env_values_and_missing_names(self):
        values, missing = parse_env_variables(
            {"envVariables": [{"name": "HDFS_OUTPUT", "value": "/user/out/"}, {"key": "SECRET_PATH"}]}
        )

        assert values == {"${HDFS_OUTPUT}": "/user/out/"}
        assert missing == ["${SECRET_PATH}"]

    def test_flare_master_env_as_plain_names_has_no_values(self):
        values, missing = parse_env_variables({"envVariables": ["${RFS_FS_Live}", "HDFS_OUTPUT"]})

        assert values == {}
        assert missing == ["${HDFS_OUTPUT}", "${RFS_FS_Live}"]

    def test_flare_master_env_as_a_mapping(self):
        values, missing = parse_env_variables({"envVariables": {"${A}": "1", "B": ""}})

        assert values == {"${A}": "1"}
        assert missing == ["${B}"]


class FakeResponse:
    def __init__(self, status, payload):
        self.status_code = status
        self._payload = payload
        self.ok = 200 <= status < 300
        self.text = payload if isinstance(payload, str) else json.dumps(payload)

    def json(self):
        if isinstance(self._payload, str):
            raise json.JSONDecodeError("not json", self.text, 0)
        return self._payload


class FakeFlare:
    """The HTTP boundary: Flare portal + one DIEnvService."""

    def __init__(self, routes):
        self.routes = routes
        self.verify = True
        self.logins = []
        self.gets = []

    def post(self, url, data, headers, timeout):
        self.logins.append(json.loads(data))
        return FakeResponse(200, {"data": {"token": f"tok{len(self.logins)}"}})

    def get(self, url, headers, timeout):
        self.gets.append((url, headers["Authorization"]))
        status, payload = self.routes[url.split("?")[0]](headers["Authorization"])
        return FakeResponse(status, payload)


PORTAL = "http://flare/dataflare"
DI = "http://flare/env-prod/DIEnvService"
ENVS = [{"id": "e1", "name": "prod", "namespace": "flare4-prod"}, {"id": "e2", "name": "stage"}]
DEPLOYED = [
    {"id": "p1", "name": "CCN_CDR", "version": "1", "status": "RUNNING"},
    {"id": "p1", "name": "CCN_CDR", "version": "3", "status": "RUNNING"},
    {"id": "p2", "name": "DPI_CDR", "version": "-1"},
]


def flare_config(**overrides):
    values = {
        "sourceType": "Flare",
        "portalUrl": PORTAL,
        "diBaseUrl": "http://flare",
        "username": "svc",
        "password": "s3cret",
        "environment": "prod",
        **overrides,
    }
    return Flare4Api.model_validate(values)


def flare_routes(dsl_calls):
    def dsl(auth):
        dsl_calls.append(auth)
        return 200, {"data": {"pipelineDsl": PIPELINE_DSL}}

    return {
        f"{PORTAL}/environments/getEnvironments": lambda auth: (200, {"data": ENVS}),
        f"{DI}/pipeline/getDeployedPipelines": lambda auth: (200, {"data": DEPLOYED}),
        f"{DI}/masterEnv/getMasterEnv": lambda auth: (200, {"envVariables": [{"name": "LZ", "value": "/lz"}]}),
        f"{PORTAL}/pipeline/getDeployedDSL/p1/e1/3": dsl,
        f"{PORTAL}/environments/getEnvironment/e1": lambda auth: (200, {"data": {"id": "e1", "parameters": []}}),
    }


class TestFlare:
    def test_login_sends_base64_credentials(self):
        session = FakeFlare(flare_routes([]))

        FlareClient(flare_config(), session).environments()

        assert session.logins == [
            {"email": base64.b64encode(b"svc").decode(), "password": base64.b64encode(b"s3cret").decode()}
        ]

    def test_the_latest_deployed_version_is_read_and_undeployed_pipelines_fail_alone(self):
        dsl_calls = []
        session = FakeFlare(flare_routes(dsl_calls))

        (unit,) = FlareDIFetcher(flare_config(), client=FlareClient(flare_config(), session)).units()

        assert [f.name for f in unit.files] == ["CCN_CDR.dsl"]
        assert unit.facts["CCN_CDR"].version == "3"
        assert unit.env_vars == {"${LZ}": "/lz"}
        assert len(unit.failures) == 1
        assert "DPI_CDR" in unit.failures[0]

    def test_the_pipeline_selection_and_filter_apply(self):
        session = FakeFlare(flare_routes([]))
        config = flare_config(pipelines=["DPI_CDR"])

        names = FlareDIFetcher(config, client=FlareClient(config, session)).list_sources()

        assert names == ["DPI_CDR"]

    def test_a_rejected_token_logs_in_again(self):
        routes = flare_routes([])
        seen = []

        def envs(auth):
            seen.append(auth)
            return (401, {}) if len(seen) == 1 else (200, {"data": ENVS})

        routes[f"{PORTAL}/environments/getEnvironments"] = envs
        session = FakeFlare(routes)

        FlareClient(flare_config(token="stale"), session).environments()

        assert seen == ["Bearer stale", "Bearer tok1"]

    def test_env_var_values_come_from_the_portal_environment_when_master_env_lists_names(self):
        routes = flare_routes([])
        routes[f"{DI}/masterEnv/getMasterEnv"] = lambda auth: (
            200,
            {"envVariables": ["${RFS_FS_Live}", "${HDFS_OUTPUT}"]},
        )
        routes[f"{PORTAL}/environments/getEnvironment/e1"] = lambda auth: (
            200,
            {"data": {"id": "e1", "parameters": [{"name": "RFS_FS_Live", "value": "rfs://live"}]}},
        )
        client = FlareClient(flare_config(), FakeFlare(routes))

        values, missing = client.env_variables(client.environment("prod"))

        assert values == {"${RFS_FS_Live}": "rfs://live"}
        assert missing == ["${HDFS_OUTPUT}"]

    def test_env_vars_still_resolve_from_master_env_when_the_portal_environment_fails(self):
        routes = flare_routes([])
        routes[f"{PORTAL}/environments/getEnvironment/e1"] = lambda auth: (500, {})
        client = FlareClient(flare_config(), FakeFlare(routes))

        values, missing = client.env_variables(client.environment("prod"))

        assert values == {"${LZ}": "/lz"}
        assert missing == []

    def test_an_unknown_environment_is_reported(self):
        session = FakeFlare(flare_routes([]))

        with pytest.raises(FlareError, match="not found"):
            FlareClient(flare_config(), session).environment("qa")
