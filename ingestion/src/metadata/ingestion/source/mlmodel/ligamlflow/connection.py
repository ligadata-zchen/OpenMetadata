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
Liga-MLflow connection: the MLflow REST client and the test-connection steps.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from metadata.core.connections.test_connection import ErrorPack, Evidence, Matchers, check, when
from metadata.core.connections.test_connection.check import StepName
from metadata.core.connections.test_connection.checks.rest import fetch_list, verify_access
from metadata.generated.schema.entity.services.pipelineService import PipelineService
from metadata.ingestion.connections.connection import BaseConnection
from metadata.ingestion.source.mlmodel.ligamlflow.client import LigaMlflowClient, MlflowError

if TYPE_CHECKING:
    from metadata.core.connections.test_connection import ChecksProvider
    from metadata.generated.schema.entity.services.connections.mlmodel.ligaMlflowConnection import (
        LigaMlflowConnection as LigaMlflowConnectionConfig,
    )
    from metadata.ingestion.connections.connection import Borrowed
    from metadata.ingestion.ometa.ometa_api import OpenMetadata


class LigaMlflowStep(StepName):
    """Test-connection steps of Liga-MLflow (testConnections/mlmodel/ligaMLflow.json)."""

    CheckAccess = "CheckAccess"
    GetModels = "GetModels"
    GetExperiments = "GetExperiments"
    CheckPipelineService = "CheckPipelineService"


LIGA_MLFLOW_ERRORS = ErrorPack(
    when(Matchers.contains("rejected the login")).diagnose(
        "MLflow login rejected", fix="Check the MLflow Username and Password, or the Token."
    ),
    when(Matchers.contains("API not found")).diagnose(
        "MLflow API not found",
        fix="Check the MLflow API URL: it should be the server base (e.g. http://mlflowapi:8686), not the UI page.",
    ),
    when(Matchers.exception(MlflowError)).diagnose(
        "MLflow request failed", fix="Check the MLflow API URL is reachable from the ingestion runner."
    ),
)


class LigaMlflowChecks:
    def __init__(self, client: Borrowed[LigaMlflowClient], connection: LigaMlflowConnection) -> None:
        self._client = client
        self._connection = connection
        self.errors = LIGA_MLFLOW_ERRORS

    @check(LigaMlflowStep.CheckAccess)
    def check_access(self) -> Evidence:
        evidence = verify_access(lambda: self._client.client.experiments(limit=1), command="log in to the MLflow API")
        version = self._client.client.version()
        return Evidence(summary=f"MLflow {version}" if version else evidence.summary, command=evidence.command)

    @check(LigaMlflowStep.GetModels)
    def get_models(self) -> Evidence:
        return fetch_list(
            lambda: self._client.client.registered_models(),  # noqa: PLW0108
            noun="registered model",
            command="list the registered models",
        )

    @check(LigaMlflowStep.GetExperiments)
    def get_experiments(self) -> Evidence:
        return fetch_list(
            lambda: self._client.client.experiments(),  # noqa: PLW0108
            noun="experiment",
            command="list the experiments",
        )

    @check(LigaMlflowStep.CheckPipelineService)
    def check_pipeline_service(self) -> Evidence:
        return Evidence(summary=self._connection.describe_pipeline_service(), command="look up the experiments service")


class LigaMlflowConnection(BaseConnection):
    service_connection: LigaMlflowConnectionConfig
    metadata: OpenMetadata | None = None
    service_name: str | None = None

    def _get_client(self) -> LigaMlflowClient:
        return LigaMlflowClient(self.service_connection)

    def describe_pipeline_service(self) -> str:
        name = self.service_connection.experimentPipelineServiceName
        if not name:
            return "<service>_experiments, created on the first run when missing"
        if self.metadata is None:
            return name
        exists = self.metadata.get_by_name(entity=PipelineService, fqn=name) is not None
        return f"{name} ({'exists' if exists else 'will be created'})"

    def test_connection(self, metadata, automation_workflow=None, timeout_seconds=None):
        self.metadata = metadata
        return super().test_connection(metadata, automation_workflow, timeout_seconds)

    def checks(self) -> ChecksProvider:
        return LigaMlflowChecks(self.borrow(), self)
