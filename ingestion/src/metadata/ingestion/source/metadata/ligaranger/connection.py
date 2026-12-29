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
Liga-Ranger connection: the Kerberos ticket (always), the Ranger Admin login (SPNEGO, or an Auditor
user where Ranger Admin has no Kerberos login), and the test-connection steps.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

from metadata.core.connections.test_connection import ErrorPack, Evidence, Matchers, check, when
from metadata.core.connections.test_connection.check import StepName
from metadata.core.connections.test_connection.checks.rest import call_endpoint, fetch_list, verify_access
from metadata.generated.schema.entity.services.databaseService import DatabaseService
from metadata.generated.schema.entity.services.storageService import StorageService
from metadata.ingestion.connections.connection import BaseConnection
from metadata.ingestion.source.liga_aifabric.http import verify_for
from metadata.ingestion.source.liga_hadoop.kerberos import KerberosError, KerberosSettings, KerberosTicket, ticket_for
from metadata.ingestion.source.metadata.ligaranger.client import RangerClient, RangerError
from metadata.ingestion.source.metadata.ligaranger.matching import SUPPORTED_SERVICE_TYPES

if TYPE_CHECKING:
    from metadata.core.connections.test_connection import ChecksProvider
    from metadata.generated.schema.entity.services.connections.metadata.ligaRangerConnection import (
        LigaRangerConnection as LigaRangerConnectionConfig,
    )
    from metadata.ingestion.connections.connection import Borrowed
    from metadata.ingestion.ometa.ometa_api import OpenMetadata


@dataclass
class RangerAccess:
    client: RangerClient
    ticket: KerberosTicket


def connect(config: LigaRangerConnectionConfig) -> RangerAccess:
    ticket = ticket_for(KerberosSettings.from_config(config.kerberos))
    ticket.ensure()
    if config.username:
        auth = (config.username, config.password.get_secret_value() if config.password else "")
    else:
        auth = ticket.http_auth()
    client = RangerClient(
        str(config.hostPort), auth, verify_for(config.verifySSL, config.sslConfig), config.timeout or 30
    )
    return RangerAccess(client=client, ticket=ticket)


class LigaRangerStep(StepName):
    """Test-connection steps of Liga-Ranger (testConnections/metadata/ligaRanger.json)."""

    CheckAccess = "CheckAccess"
    GetPolicies = "GetPolicies"
    CheckServices = "CheckServices"


LIGA_RANGER_ERRORS = ErrorPack(
    when(Matchers.exception(KerberosError)).diagnose(
        "Kerberos login failed", fix="Check the principal, the keytab mounted on the runner and krb5.conf."
    ),
    when(Matchers.contains("denied access")).diagnose(
        "Ranger login rejected",
        fix="Give the principal (or the Ranger user) the Auditor role; without Ranger Kerberos login, set a Ranger user.",
    ),
    when(Matchers.exception(RangerError)).diagnose(
        "Ranger request failed", fix="Check the Ranger Admin URL is reachable from the ingestion runner."
    ),
)


class LigaRangerChecks:
    def __init__(self, access: Borrowed[RangerAccess], connection: LigaRangerConnection) -> None:
        self._access = access
        self._connection = connection
        self.errors = LIGA_RANGER_ERRORS

    @check(LigaRangerStep.CheckAccess)
    def check_access(self) -> Evidence:
        access = self._access.client
        evidence = verify_access(access.client.services, command="list the Ranger services")
        return Evidence(summary=f"{access.ticket.settings.principal} on {access.client.base}", command=evidence.command)

    @check(LigaRangerStep.GetPolicies)
    def get_policies(self) -> Evidence:
        client = self._access.client.client

        def policies():
            services = [s for s in client.services() if s.type in SUPPORTED_SERVICE_TYPES and s.enabled]
            return [p for s in services for p in client.policies(s.name)]

        return fetch_list(policies, noun="Hive / HDFS / HBase policy", command="list the policies")

    @check(LigaRangerStep.CheckServices)
    def check_services(self) -> Evidence:
        summary = call_endpoint(self._connection.describe_services, command="look up the mapped services")
        return Evidence(summary=summary, command="look up the mapped services")


class LigaRangerConnection(BaseConnection):
    service_connection: LigaRangerConnectionConfig
    metadata: OpenMetadata | None = None

    def _get_client(self) -> RangerAccess:
        return connect(self.service_connection)

    def describe_services(self) -> str:
        """The mapped OpenMetadata services, and which of them do not exist (yet)."""
        config = self.service_connection
        mapped = [(DatabaseService, n) for n in [*(config.hiveServiceNames or []), *(config.hbaseServiceNames or [])]]
        mapped += [(StorageService, n) for n in config.hdfsServiceNames or []]
        if not mapped:
            raise RangerError("No Hive, HDFS or HBase service mapped: policies would match nothing", 400)
        missing = (
            [n for entity, n in mapped if self.metadata.get_by_name(entity=entity, fqn=n) is None]
            if self.metadata
            else []
        )
        return f"{len(mapped)} service(s) mapped" + (f"; missing: {', '.join(missing)}" if missing else "")

    def test_connection(self, metadata, automation_workflow=None, timeout_seconds=None):
        self.metadata = metadata
        return super().test_connection(metadata, automation_workflow, timeout_seconds)

    def checks(self) -> ChecksProvider:
        return LigaRangerChecks(self.borrow(), self)
