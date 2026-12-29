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
"""Liga-MLflow against a fake MLflow at the HTTP boundary, shaped like 2.16.2 and 3.x servers."""

import json
import uuid
from types import SimpleNamespace
from unittest.mock import patch

import pytest

from metadata.generated.schema.api.data.createMlModel import CreateMlModelRequest
from metadata.generated.schema.api.data.createPipeline import CreatePipelineRequest
from metadata.generated.schema.api.lineage.addLineage import AddLineageRequest
from metadata.generated.schema.api.services.createPipelineService import CreatePipelineServiceRequest
from metadata.generated.schema.entity.data.mlmodel import FeatureType, MlModel
from metadata.generated.schema.entity.data.pipeline import Pipeline, StatusType
from metadata.generated.schema.entity.services.connections.mlmodel.ligaMLflowConnection import LigaMLflowConnection
from metadata.generated.schema.entity.services.mlmodelService import MlModelConnection
from metadata.generated.schema.type.customProperty import PropertyType
from metadata.generated.schema.type.entityReference import EntityReference
from metadata.ingestion.api.parser import get_connection_class
from metadata.ingestion.models.barrier import Barrier
from metadata.ingestion.models.ometa_lineage import OMetaLineageRequest
from metadata.ingestion.models.pipeline_status import OMetaPipelineStatus
from metadata.ingestion.ometa.utils import model_str
from metadata.ingestion.source.mlmodel.ligamlflow import mapping
from metadata.ingestion.source.mlmodel.ligamlflow.client import LigaMlflowClient, MlflowError
from metadata.ingestion.source.mlmodel.ligamlflow.metadata import LigaMlflowSource

HOST = "http://mlflow:5000"
SIGNATURE = json.dumps([{"type": "double", "name": "tenure"}, {"type": "string", "name": "plan"}])
HISTORY = json.dumps(
    [
        {
            "run_id": "r1",
            "artifact_path": "model",
            "flavors": {"python_function": {}, "sklearn": {}},
            "signature": {"inputs": SIGNATURE},
        }
    ]
)


class FakeResponse:
    def __init__(self, status, payload=None, text=None):
        self.status_code = status
        self.ok = 200 <= status < 300
        self._payload = payload
        self.text = text if text is not None else json.dumps(payload or {})

    def json(self):
        return self._payload if self._payload is not None else json.loads(self.text)


RUNS = {
    "r1": {
        "info": {
            "run_id": "r1",
            "run_name": "lr-1",
            "experiment_id": "1",
            "status": "FINISHED",
            "start_time": 1000,
            "end_time": 2000,
            "user_id": "ana",
        },
        "data": {
            "params": [{"key": "C", "value": "0.5"}],
            "metrics": [{"key": "auc", "value": 0.91234}],
            "tags": [
                {"key": "estimator_class", "value": "sklearn.linear_model.LogisticRegression"},
                {"key": "mlflow.log-model.history", "value": HISTORY},
                {"key": "aifabric.image", "value": "ligadatainc/dismain:datasciencel4"},
                {"key": "aifabric.inputs", "value": "hive:sales.orders"},
            ],
        },
        "inputs": {"dataset_inputs": [{"dataset": {"name": "df", "source_type": "code", "source": "{}"}}]},
    },
    "r2": {
        "info": {"run_id": "r2", "experiment_id": "1", "status": "FAILED", "start_time": 3000, "user_id": "bo"},
        "data": {"params": [], "metrics": [], "tags": [{"key": "mlflow.note.content", "value": "OOM"}]},
    },
}
EXPERIMENTS = [{"experiment_id": "1", "name": "/churn", "artifact_location": "s3://mlruns/1"}]
MODELS = [
    {"name": "churn-model", "description": "Churn classifier", "tags": []},
    {"name": "prompt-x", "tags": [{"key": "mlflow.prompt.is_prompt", "value": "true"}]},
]
VERSIONS = {
    "churn-model": [
        {
            "name": "churn-model",
            "version": "1",
            "current_stage": "Archived",
            "run_id": "r2",
            "source": "s3://m/1",
            "status": "READY",
        },
        {
            "name": "churn-model",
            "version": "2",
            "current_stage": "Production",
            "run_id": "r1",
            "source": "s3://m/2",
            "status": "READY",
        },
    ]
}


class FakeMlflow:
    """`requests.Session` stand-in. mode: '2.x' | 'static-prefix' (UI api only) | '3.x' (logged models)."""

    def __init__(self, mode="2.x", page_size=None):
        self.mode = mode
        self.page_size = page_size
        self.verify = True
        self.calls = []

    def get(self, url, auth=None, headers=None, timeout=None):
        return FakeResponse(200, text="3.4.0" if self.mode == "3.x" else "2.16.2")

    def request(self, method, url, params=None, json=None, auth=None, headers=None, timeout=None):
        self.calls.append((method, url, params or json, auth, headers))
        prefix = "/ajax-api/2.0/mlflow/" if self.mode == "static-prefix" else "/api/2.0/mlflow/"
        if prefix not in url:
            return FakeResponse(404, text="<html>Not Found</html>")
        if auth is None and not (headers or {}).get("Authorization"):
            return FakeResponse(401, text="Your login has been cancelled")
        path = url.split(prefix, 1)[1]
        body = params or json or {}
        if path == "registered-models/search":
            if "prompt" in str(body.get("filter", "")):
                return FakeResponse(200, {})  # MLflow 2.x matches no model for the 3.x prompt filter
            return self._page(MODELS, "registered_models", body)
        if path == "model-versions/search":
            name = body["filter"].split("'")[1]
            return FakeResponse(200, {"model_versions": VERSIONS.get(name, [])})
        if path == "experiments/search":
            return FakeResponse(200, {"experiments": EXPERIMENTS})
        if path == "runs/search":
            return FakeResponse(200, {"runs": [RUNS["r1"], RUNS["r2"]][: body.get("max_results")]})
        if path == "runs/get":
            return FakeResponse(200, {"run": RUNS[body["run_id"]]})
        if path.startswith("logged-models/"):
            if self.mode != "3.x":
                return FakeResponse(404, text="<html>Not Found</html>")
            return FakeResponse(200, {"model": {"info": {"signature": {"inputs": SIGNATURE}}}})
        return FakeResponse(404, {"error_code": "RESOURCE_DOES_NOT_EXIST"})

    def _page(self, items, key, body):
        if not self.page_size:
            return FakeResponse(200, {key: items})
        start = int(body.get("page_token") or 0)
        end = start + self.page_size
        return FakeResponse(200, {key: items[start:end], **({"next_page_token": str(end)} if end < len(items) else {})})


def connection(**overrides):
    values = {
        "type": "LigaMLflow",
        "apiUrl": f"{HOST}/api/2.0/mlflow",
        "username": "ana",
        "password": "pw",
        **overrides,
    }
    return LigaMLflowConnection.model_validate(values)


class TestClient:
    def test_accepts_the_api_url_with_or_without_the_api_path(self):
        assert LigaMlflowClient(connection(), FakeMlflow()).base == HOST
        assert LigaMlflowClient(connection(apiUrl=HOST), FakeMlflow()).base == HOST

    def test_sends_basic_auth_or_a_bearer_token(self):
        basic = FakeMlflow()
        LigaMlflowClient(connection(), basic).experiments()
        bearer = FakeMlflow()
        LigaMlflowClient(connection(username=None, password=None, token="t0k"), bearer).experiments()

        assert basic.calls[0][3] == ("ana", "pw")
        assert bearer.calls[0][4] == {"Authorization": "Bearer t0k"}

    def test_lists_models_without_the_prompt_filter_and_skips_prompts(self):
        session = FakeMlflow()

        names = [m["name"] for m in LigaMlflowClient(connection(), session).registered_models()]

        assert names == ["churn-model"]
        assert "filter" not in session.calls[0][2]

    def test_follows_paging(self):
        names = [m["name"] for m in LigaMlflowClient(connection(), FakeMlflow(page_size=1)).registered_models()]

        assert names == ["churn-model"]

    def test_falls_back_to_the_ui_api_under_a_static_prefix(self):
        client = LigaMlflowClient(connection(apiUrl=f"{HOST}/mlflow"), FakeMlflow("static-prefix"))

        assert [e["name"] for e in client.experiments()] == ["/churn"]
        assert client.api_path == "ajax-api/2.0"

    def test_a_rejected_login_is_reported(self):
        with pytest.raises(MlflowError, match="rejected the login"):
            LigaMlflowClient(connection(username=None, password=None), FakeMlflow()).experiments()

    def test_logged_models_exist_only_on_mlflow_3(self):
        assert LigaMlflowClient(connection(), FakeMlflow("2.x")).logged_model("m-1") is None
        assert LigaMlflowClient(connection(), FakeMlflow("3.x")).logged_model("m-1") is not None

    def test_runs_are_flattened(self):
        (run, _) = LigaMlflowClient(connection(), FakeMlflow()).runs("1", 50)

        assert run["params"] == {"C": "0.5"}
        assert run["flavors"] == ["sklearn"]
        assert "mlflow.log-model.history" not in run["tags"]


class TestMapping:
    def run(self, run_id="r1"):
        return LigaMlflowClient(connection(), FakeMlflow()).run(run_id)

    def test_the_representative_version_is_production_then_staging_then_newest(self):
        versions = VERSIONS["churn-model"]

        assert mapping.primary_version(versions)["version"] == "2"
        assert (
            mapping.primary_version([{"version": "1", "current_stage": "Staging"}, {"version": "3"}])["version"] == "1"
        )
        assert mapping.primary_version([{"version": "1"}, {"version": "3"}])["version"] == "3"

    def test_algorithm_prefers_the_estimator_class_then_the_flavor(self):
        assert mapping.algorithm(self.run()) == "LogisticRegression"
        assert mapping.algorithm({"flavors": ["xgboost"]}) == "xgboost"
        assert mapping.algorithm({}) == "unknown"

    def test_features_come_from_the_2x_signature_tag_or_an_mlflow_3_logged_model(self):
        from_tag = mapping.features(self.run())
        from_logged_model = mapping.features({}, {"info": {"signature": {"inputs": SIGNATURE}}})

        assert [(model_str(f.name), f.dataType) for f in from_tag] == [
            ("tenure", FeatureType.numerical),
            ("plan", FeatureType.categorical),
        ]
        assert [model_str(f.name) for f in from_logged_model] == ["tenure", "plan"]

    def test_model_request_carries_versions_metrics_store_and_link(self):
        request = mapping.model_request(
            MODELS[0], VERSIONS["churn-model"], self.run(), "svc", "http://ui", "Liga-MLflow:svc"
        )

        assert model_str(request.name) == "churn-model"
        assert "| 2 | Production |" in model_str(request.description)
        assert "auc=0.9123" in model_str(request.description)
        assert request.mlStore.storage == "s3://m/2"
        assert str(request.sourceUrl.root) == "http://ui/#/models/churn-model"
        assert request.extension.root == {"ligaSource": "Liga-MLflow:svc"}

    def test_a_failed_run_becomes_a_failed_status_with_its_note(self):
        status = mapping.run_status(self.run("r2"), [], [])

        assert status.executionStatus == StatusType.Failed
        assert status.error.errorMessage == "OOM"

    def test_names_are_entity_safe(self):
        assert mapping.safe_name("/team/churn.v2") == "team_churn_v2"


class FakeOpenMetadata:
    """The OpenMetadata API: entities by FQN, filled by what the source writes."""

    config = None

    def __init__(self, environments=()):
        self.entities = {}
        self.environments = list(environments)

    def get_by_name(self, entity, fqn, fields=None):
        return self.entities.get((entity.__name__, fqn))

    def list_all_entities(self, entity, fields=None, params=None):
        return iter(self.environments)

    def search_in_any_service(self, entity_type, fqn_search_string, fetch_multiple_entities=False):
        return []

    def get_entity_custom_properties(self, entity_type):
        return []

    def create_or_update_custom_property(self, record):
        pass

    def get_property_type_ref(self, data_type):
        return PropertyType(EntityReference(id=uuid.uuid4(), type="type"))

    def sink(self, record):
        if isinstance(record, CreatePipelineRequest):
            self.store("Pipeline", f"{model_str(record.service)}.{model_str(record.name)}")
        elif isinstance(record, CreateMlModelRequest):
            self.store("MlModel", f"{model_str(record.service)}.{model_str(record.name)}")

    def store(self, kind, entity_fqn):
        self.entities[(kind, entity_fqn)] = SimpleNamespace(id=uuid.uuid4(), fullyQualifiedName=entity_fqn)


def run_source(metadata, **overrides):
    config = {
        "type": "ligamlflow",
        "serviceName": "ai_mlflow",
        "serviceConnection": {"config": connection(**overrides).model_dump(mode="json", exclude_none=True)},
        "sourceConfig": {"config": {"type": "MlModelMetadata"}},
    }
    config["serviceConnection"]["config"]["password"] = "pw"
    with (
        patch("metadata.ingestion.source.mlmodel.mlmodel_service.MlModelServiceSource.test_connection"),
        patch(
            "metadata.ingestion.source.mlmodel.ligamlflow.connection.LigaMlflowClient",
            lambda c: LigaMlflowClient(c, FakeMlflow()),
        ),
    ):
        source = LigaMlflowSource.create(config, metadata)
    source.context.get().mlmodel_service = "ai_mlflow"
    source.prepare()
    records = []
    for node in (source.topology.mlflow_experiment, source.topology.mlmodel):
        for either in source.process_nodes([node]):
            if either.right is not None:
                records.append(either.right)
                metadata.sink(either.right)
    records += [e.right for e in source.yield_environment_lineage() if e.right is not None]
    return [r.lineage_request if isinstance(r, OMetaLineageRequest) else r for r in records]


class TestSource:
    def test_experiments_are_published_before_the_models_into_a_created_pipeline_service(self):
        records = run_source(FakeOpenMetadata())
        kinds = [type(r).__name__ for r in records]

        (service,) = [r for r in records if isinstance(r, CreatePipelineServiceRequest)]
        assert model_str(service.name) == "ai_mlflow_experiments"
        assert (
            kinds.index("CreatePipelineServiceRequest") < kinds.index("Barrier") < kinds.index("CreatePipelineRequest")
        )
        assert kinds.index("CreatePipelineRequest") < kinds.index("CreateMlModelRequest")

    def test_each_recent_run_is_a_status_of_its_experiment(self):
        records = run_source(FakeOpenMetadata())
        statuses = [r for r in records if isinstance(r, OMetaPipelineStatus)]

        assert {s.pipeline_fqn for s in statuses} == {"ai_mlflow_experiments.churn"}
        assert sorted(s.pipeline_status.executionId for s in statuses) == ["r1", "r2"]

    def test_only_registered_models_not_prompts_become_ml_models(self):
        records = run_source(FakeOpenMetadata())

        assert [model_str(r.name) for r in records if isinstance(r, CreateMlModelRequest)] == ["churn-model"]

    def test_the_experiment_that_trained_a_model_is_linked_to_it(self):
        metadata = FakeOpenMetadata()
        records = run_source(metadata)
        edges = [r for r in records if isinstance(r, AddLineageRequest)]
        experiment = metadata.get_by_name(Pipeline, "ai_mlflow_experiments.churn")
        model = metadata.get_by_name(MlModel, "ai_mlflow.churn-model")

        assert [(e.edge.fromEntity.id.root, e.edge.toEntity.id.root) for e in edges] == [(experiment.id, model.id)]

    def test_runs_link_their_experiment_to_the_environment_with_the_same_image(self):
        environment = SimpleNamespace(
            fullyQualifiedName="hub.datascience-small",
            extension=SimpleNamespace(root={"ligaImages": "ligadatainc/dismain:datasciencel4"}),
        )
        metadata = FakeOpenMetadata(environments=[environment])
        metadata.store("Pipeline", "hub.datascience-small")

        records = run_source(metadata, environmentServiceName="hub")
        environment = metadata.get_by_name(Pipeline, "hub.datascience-small")  # the stored entity, with an id
        experiment = metadata.get_by_name(Pipeline, "ai_mlflow_experiments.churn")

        assert (environment.id, experiment.id) in {
            (r.edge.fromEntity.id.root, r.edge.toEntity.id.root) for r in records if isinstance(r, AddLineageRequest)
        }

    def test_experiments_can_be_left_out(self):
        records = run_source(FakeOpenMetadata(), includeExperiments=False)

        assert not [r for r in records if isinstance(r, (CreatePipelineRequest, Barrier))]
        assert [r for r in records if isinstance(r, CreateMlModelRequest)]


class TestServiceType:
    def test_the_framework_finds_the_connection_from_the_service_type(self):
        """OpenMetadata derives `<module>.<type>Connection` from the type: the schema title must match it."""
        assert get_connection_class("LigaMLflow", MlModelConnection) is LigaMLflowConnection
