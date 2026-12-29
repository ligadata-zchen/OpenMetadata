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
Liga-HBase connection: the cluster access (liga_hadoop.access) plus the HBase root directory, and the
test-connection steps.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

from metadata.core.connections.test_connection import ErrorPack, Evidence, Matchers, check, when
from metadata.core.connections.test_connection.check import StepName
from metadata.core.connections.test_connection.checks.rest import fetch_list, verify_access
from metadata.ingestion.connections.connection import BaseConnection
from metadata.ingestion.source.database.ligahbase.layout import HBaseLayout
from metadata.ingestion.source.liga_hadoop.access import HdfsAccess, connect_hadoop
from metadata.ingestion.source.liga_hadoop.ambari import AmbariError
from metadata.ingestion.source.liga_hadoop.kerberos import KerberosError
from metadata.ingestion.source.liga_hadoop.webhdfs import HdfsError

if TYPE_CHECKING:
    from metadata.core.connections.test_connection import ChecksProvider
    from metadata.generated.schema.entity.services.connections.database.ligaHBaseConnection import (
        LigaHBaseConnection as LigaHBaseConnectionConfig,
    )
    from metadata.ingestion.connections.connection import Borrowed


@dataclass
class HBaseAccess:
    hdfs: HdfsAccess
    layout: HBaseLayout


def connect(config: LigaHBaseConnectionConfig) -> HBaseAccess:
    hdfs = connect_hadoop(config, roots=[])
    rootdir = config.hbaseRootDir or (hdfs.discovery.hbase_rootdir if hdfs.discovery else None)
    if not rootdir:
        raise HdfsError("HBase root directory unknown: set it, or the Ambari URL (hbase-site hbase.rootdir)", 400)
    return HBaseAccess(hdfs=hdfs, layout=HBaseLayout(hdfs.client, rootdir))


class LigaHBaseStep(StepName):
    """Test-connection steps of Liga-HBase (testConnections/database/ligaHBase.json)."""

    CheckAccess = "CheckAccess"
    GetNamespaces = "GetNamespaces"
    GetTables = "GetTables"


LIGA_HBASE_ERRORS = ErrorPack(
    when(Matchers.exception(KerberosError)).diagnose(
        "Kerberos login failed", fix="Check the principal, the keytab mounted on the runner and krb5.conf."
    ),
    when(Matchers.contains("permission denied")).diagnose(
        "HBase root not readable",
        fix="Grant the principal read on the HBase root directory (Ranger HDFS policy on hbase.rootdir).",
    ),
    when(Matchers.contains("root directory unknown")).diagnose(
        "HBase root unknown", fix="Set the HBase Root Directory, or the Ambari URL."
    ),
    when(Matchers.exception(AmbariError)).diagnose(
        "Ambari not readable", fix="Check the Ambari URL and user, or set the NameNode URLs and HBase root."
    ),
    when(Matchers.exception(HdfsError)).diagnose(
        "WebHDFS request failed", fix="Check that the NameNodes are reachable from the ingestion runner."
    ),
)


class LigaHBaseChecks:
    def __init__(self, access: Borrowed[HBaseAccess]) -> None:
        self._access = access
        self.errors = LIGA_HBASE_ERRORS

    @check(LigaHBaseStep.CheckAccess)
    def check_access(self) -> Evidence:
        access = self._access.client
        evidence = verify_access(access.layout.namespaces, command=f"list {access.layout.data}")
        return Evidence(
            summary=f"{access.hdfs.ticket.settings.principal}: {access.layout.root}", command=evidence.command
        )

    @check(LigaHBaseStep.GetNamespaces)
    def get_namespaces(self) -> Evidence:
        return fetch_list(self._access.client.layout.namespaces, noun="namespace", command="list the HBase namespaces")

    @check(LigaHBaseStep.GetTables)
    def get_tables(self) -> Evidence:
        layout = self._access.client.layout
        return fetch_list(
            lambda: [t for ns in layout.namespaces() for t in layout.tables(ns)],
            noun="table",
            command="list the HBase tables",
        )


class LigaHBaseConnection(BaseConnection):
    service_connection: LigaHBaseConnectionConfig

    def _get_client(self) -> HBaseAccess:
        return connect(self.service_connection)

    def checks(self) -> ChecksProvider:
        return LigaHBaseChecks(self.borrow())
