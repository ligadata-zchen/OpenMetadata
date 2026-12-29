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
Liga-Ranger source: reads the enabled policies of the Ranger hive / hdfs / hbase services, matches
them to the entities of the mapped OpenMetadata services, and patches each entity whose Ranger state
changed (`rangerPolicies`, `rangerFindings`, `Ranger.Masked` / `Ranger.RowFiltered`). Read-only
towards Ranger; nothing in Ranger is changed.

A metadata service, like Atlas: it enriches entities other services own. (OpenMetadata 2.1.2 runs no
agent for security services: they have no Agents tab and no workflow source config.)
"""

from __future__ import annotations

import traceback
from typing import TYPE_CHECKING, cast

from metadata.generated.schema.entity.data.container import Container
from metadata.generated.schema.entity.data.table import Table
from metadata.generated.schema.entity.services.connections.metadata.ligaRangerConnection import (
    LigaRangerConnection,
)
from metadata.generated.schema.entity.services.ingestionPipelines.status import StackTraceError
from metadata.generated.schema.metadataIngestion.workflow import Source as WorkflowSource
from metadata.ingestion.api.models import Either
from metadata.ingestion.api.steps import InvalidSourceException, Source
from metadata.ingestion.source.connections import close_on_failure, create_connection, run_test_connection
from metadata.ingestion.source.metadata.ligaranger.evidence import (
    RANGER_PROPERTIES,
    Evidence,
    classification_requests,
    patch_for,
)
from metadata.ingestion.source.metadata.ligaranger.matching import (
    HBASE,
    HIVE,
    SUPPORTED_SERVICE_TYPES,
    CatalogEntity,
    container_entity,
    matches,
    table_entity,
)
from metadata.ingestion.source.pipeline.liga_common.custom_properties import ensure_liga_properties
from metadata.utils.filters import filter_by_pipeline
from metadata.utils.logger import ingestion_logger

if TYPE_CHECKING:
    from collections.abc import Iterable

    from metadata.ingestion.connections.connection import BaseConnection
    from metadata.ingestion.models.patch_request import PatchRequest
    from metadata.ingestion.ometa.ometa_api import OpenMetadata
    from metadata.ingestion.source.metadata.ligaranger.client import RangerPolicy
    from metadata.ingestion.source.metadata.ligaranger.connection import RangerAccess

logger = ingestion_logger()

LABEL = "Liga-Ranger"
TABLE_FIELDS = ["columns", "tags", "extension"]
CONTAINER_FIELDS = ["tags", "extension"]


class LigaRangerSource(Source):
    def __init__(self, config: WorkflowSource, metadata: OpenMetadata) -> None:
        super().__init__()
        self.config = config
        self.metadata = metadata
        self.service_connection: LigaRangerConnection = config.serviceConnection.root.config
        self._connection = create_connection(self.service_connection)
        self.connection: RangerAccess = cast("BaseConnection", self._connection).client
        with close_on_failure(self._connection):
            self.test_connection()

    @classmethod
    def create(cls, config_dict: dict, metadata: OpenMetadata, pipeline_name: str | None = None):
        config: WorkflowSource = WorkflowSource.model_validate(config_dict)
        connection = config.serviceConnection.root.config  # pyright: ignore[reportOptionalMemberAccess]
        if not isinstance(connection, LigaRangerConnection):
            raise InvalidSourceException(f"Expected LigaRangerConnection, but got {connection}")
        return cls(config, metadata)

    def test_connection(self) -> None:
        run_test_connection(self.metadata, cast("BaseConnection", self._connection))

    def prepare(self) -> None:
        for problem in ensure_liga_properties(self.metadata, RANGER_PROPERTIES):
            logger.warning(f"{LABEL} custom property not registered: {problem}")

    def close(self) -> None:
        if self._connection is not None:
            self._connection.close()

    def _iter(self, *_, **__) -> Iterable[Either]:
        for request in classification_requests():
            yield Either(right=request)
        for evidence in self.get_evidence():
            yield from self.yield_entity_patch(evidence)

    # -- reading ----------------------------------------------------------
    def _policies(self) -> dict[str, list[RangerPolicy]]:
        """Enabled policies per Ranger service type (hive / hdfs / hbase)."""
        client = self.connection.client
        pattern = self.service_connection.rangerServiceFilterPattern
        by_type: dict[str, list[RangerPolicy]] = {t: [] for t in SUPPORTED_SERVICE_TYPES}
        for service in client.services():
            if service.type not in by_type or not service.enabled or filter_by_pipeline(pattern, service.name):
                continue
            policies = [p for p in client.policies(service.name) if p.enabled]
            by_type[service.type].extend(policies)
            logger.info(f"{LABEL}: {len(policies)} enabled {service.type} policies in {service.name}")
        return by_type

    def _catalog(self) -> list[CatalogEntity]:
        config = self.service_connection
        entities: list[CatalogEntity] = []
        for service_type, names in ((HIVE, config.hiveServiceNames), (HBASE, config.hbaseServiceNames)):
            for name in names or []:
                tables = self.metadata.list_all_entities(entity=Table, fields=TABLE_FIELDS, params={"service": name})
                entities += [table_entity(t, service_type) for t in tables]
        for name in config.hdfsServiceNames or []:
            containers = self.metadata.list_all_entities(
                entity=Container, fields=CONTAINER_FIELDS, params={"service": name}
            )
            entities += [e for e in (container_entity(c) for c in containers) if e]
        return entities

    def get_evidence(self) -> Iterable[Evidence]:
        policies = self._policies()
        catalog = self._catalog()
        evidence = {e.fqn: Evidence(e) for e in catalog}
        unmatched = []
        for service_type, service_policies in policies.items():
            for policy in service_policies:
                found = matches(policy, service_type, catalog)
                if not found:
                    unmatched.append(f"{policy.service}/{policy.id} {policy.name}")
                for match in found:
                    evidence[match.entity.fqn].add(policy, match.columns)
        covered = sum(1 for e in evidence.values() if e.coverage)
        logger.info(f"{LABEL}: {covered} of {len(catalog)} entities covered by Ranger policies")
        if unmatched:
            logger.warning(f"{LABEL}: {len(unmatched)} policies match no cataloged entity: {', '.join(unmatched[:20])}")
        yield from evidence.values()

    def yield_entity_patch(self, evidence: Evidence) -> Iterable[Either[PatchRequest]]:
        try:
            governance = self.service_connection.governanceChecks is not False
            for finding in evidence.findings() if governance else []:
                self.status.warning(evidence.entity.fqn, finding)
            patch = patch_for(evidence, governance)
            if patch is not None:
                yield Either(right=patch)
        except Exception as exc:
            yield Either(
                left=StackTraceError(
                    name=evidence.entity.fqn,
                    error=f"{LABEL}: Ranger state of {evidence.entity.fqn} not written: {exc}",
                    stackTrace=traceback.format_exc(),
                )
            )
