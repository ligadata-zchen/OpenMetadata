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
Connection and test-connection checks shared by Liga-DI and Liga-BSL. The client
is the DSL fetcher of the configured source.
"""

from __future__ import annotations

from dataclasses import replace
from typing import TYPE_CHECKING, ClassVar

from metadata.core.connections.test_connection import Diagnosis, ErrorPack, Evidence, Matchers, check, when
from metadata.core.connections.test_connection.check import CheckError, StepName
from metadata.core.connections.test_connection.checks.rest import fetch_list, verify_access
from metadata.generated.schema.entity.services.databaseService import DatabaseService
from metadata.generated.schema.entity.services.storageService import StorageService
from metadata.ingestion.connections.connection import BaseConnection
from metadata.ingestion.source.pipeline.liga_common.bsl_client import BslDesignerError
from metadata.ingestion.source.pipeline.liga_common.custom_properties import LIGA_PROPERTIES
from metadata.ingestion.source.pipeline.liga_common.engine import LigaEngine, PublishConfig
from metadata.ingestion.source.pipeline.liga_common.fetchers import (
    DslFetcher,
    DslUnit,
    build_fetcher,
)
from metadata.ingestion.source.pipeline.liga_common.flare_client import FlareError
from metadata.ingestion.source.pipeline.liga_common.volume import VolumePathError

if TYPE_CHECKING:
    from metadata.core.connections.lifetime import Borrowed
    from metadata.core.connections.test_connection import ChecksProvider
    from metadata.ingestion.ometa.ometa_api import OpenMetadata


class LigaStep(StepName):
    """Test-connection steps of the Liga services (testConnections/pipeline/liga*.json)."""

    CheckAccess = "CheckAccess"
    GetPipelines = "GetPipelines"
    GetModules = "GetModules"
    ParseDsl = "ParseDsl"
    CheckTargetServices = "CheckTargetServices"
    CheckCustomProperties = "CheckCustomProperties"


LIGA_ERRORS = ErrorPack(
    when(Matchers.exception(VolumePathError)).diagnose(
        "Volume path not found",
        fix="The Root Path or a selection is not on this ingestion runner. Ask the deployment team to mount the "
        "DSL volume at the same path on every runner, and check the Root Path.",
    ),
    when(Matchers.contains("BSL Designer rejected the login")).diagnose(
        "BSL Designer login rejected", fix="Check the BSL Designer Username and Password."
    ),
    when(Matchers.exception(BslDesignerError)).diagnose(
        "BSL Designer request failed",
        fix="Check the BSL Designer URL is reachable from the ingestion runner. For a self-signed certificate, "
        "set Verify SSL to ignore, or give its CA certificate.",
    ),
    when(Matchers.contains("rejected the login")).diagnose(
        "Flare login rejected", fix="Check the Flare Username and Password, or the Portal Token."
    ),
    when(Matchers.contains("not found")).diagnose(
        "Flare environment not found", fix="Load the environments again and pick one from the list."
    ),
    when(Matchers.exception(FlareError)).diagnose(
        "Flare request failed",
        fix="Check the Portal URL, DI Base URL and DI URL overrides are reachable from the ingestion runner.",
    ),
)

NOTHING_TO_INGEST = Diagnosis(
    title="Nothing to ingest",
    remediation="The source is reachable but offers no DSL. Check the environment, the selections or the filters.",
)


class LigaChecks:
    def __init__(self, fetcher: Borrowed[DslFetcher], connection: LigaConnectionBase) -> None:
        self._fetcher = fetcher
        self._connection = connection
        self.errors = LIGA_ERRORS

    @check(LigaStep.CheckAccess)
    def check_access(self) -> Evidence:
        return verify_access(lambda: self._fetcher.client.check_access(), command="reach the DSL source")  # noqa: PLW0108

    @check(LigaStep.GetPipelines)
    def get_pipelines(self) -> Evidence:
        return fetch_list(
            lambda: self._fetcher.client.list_sources(),  # noqa: PLW0108
            noun="pipeline",
            command="list the DSL pipelines",
            empty_caveat=NOTHING_TO_INGEST,
        )

    @check(LigaStep.GetModules)
    def get_modules(self) -> Evidence:
        return fetch_list(
            lambda: self._fetcher.client.list_sources(),  # noqa: PLW0108
            noun="module",
            command="list the BSL modules",
            empty_caveat=NOTHING_TO_INGEST,
        )

    @check(LigaStep.ParseDsl)
    def parse_dsl(self) -> Evidence:
        # Only the smallest file of the first unit that has any: it proves the DSL is fetched
        # and parses, while Python ANTLR can spend tens of seconds on one BSL entity file,
        # past the 60 s step budget. The agent run parses every file.
        command = "fetch the first DSL unit and parse its smallest file"
        try:
            unit = next((u for u in self._fetcher.client.units() if u.files), None)
            probe = None if unit is None else replace(unit, files=(min(unit.files, key=lambda f: len(f.text)),))
            errors = self._connection.parse_errors(probe) if probe else []
        except Exception as cause:
            raise CheckError(cause, Evidence(command=command)) from cause
        if errors:
            raise CheckError(ValueError("; ".join(errors[:3])), Evidence(command=command))
        summary = f"parsed {probe.files[0].name} of {probe.name}" if probe else "no DSL file to parse"
        return Evidence(summary=summary, command=command)

    @check(LigaStep.CheckTargetServices)
    def check_target_services(self) -> Evidence:
        return Evidence(summary=self._connection.describe_target_services(), command="look up the target services")

    @check(LigaStep.CheckCustomProperties)
    def check_custom_properties(self) -> Evidence:
        missing = self._connection.missing_custom_properties()
        summary = "registered" if not missing else f"registered on the first run: {', '.join(missing)}"
        return Evidence(summary=summary, command="look up the Liga custom properties")


class LigaConnectionBase(BaseConnection):
    """Client: the fetcher of the configured DSL source."""

    engine: ClassVar[LigaEngine]
    per_module: ClassVar[bool] = False
    metadata: OpenMetadata | None = None

    def _get_client(self) -> DslFetcher:
        connection = self.service_connection
        return build_fetcher(
            connection.dslSource, self.engine.load_env_vars, self.is_per_module(), connection.pipelineFilterPattern
        )

    def is_per_module(self) -> bool:
        return self.per_module

    def parse_errors(self, unit: DslUnit) -> list[str]:
        publish = self.service_connection.publish
        config = PublishConfig(publish.databaseServiceName, publish.storageServiceName, "test_connection")
        return self.engine.analyse(unit, config, publish.envVarOverrides or {}).errors

    def describe_target_services(self) -> str:
        publish = self.service_connection.publish
        if self.metadata is None:
            return f"{publish.databaseServiceName} / {publish.storageServiceName}"
        found = [
            f"{name} ({'exists' if self.metadata.get_by_name(entity=kind, fqn=name) else 'will be created'})"
            for kind, name in (
                (DatabaseService, publish.databaseServiceName),
                (StorageService, publish.storageServiceName),
            )
        ]
        return ", ".join(found)

    def missing_custom_properties(self) -> list[str]:
        if self.metadata is None:
            return []
        missing = []
        for name, _, entity_types, _ in LIGA_PROPERTIES:
            for entity_type in entity_types:
                defined = self.metadata.get_entity_custom_properties(entity_type=entity_type) or []
                if name not in {prop.get("name") for prop in defined}:
                    missing.append(f"{entity_type.__name__}.{name}")
        return missing

    def test_connection(self, metadata, automation_workflow=None, timeout_seconds=None):
        self.metadata = metadata
        return super().test_connection(metadata, automation_workflow, timeout_seconds)

    def checks(self) -> ChecksProvider:
        return LigaChecks(self.borrow(), self)
