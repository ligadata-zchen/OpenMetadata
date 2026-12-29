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
Liga-HDFS connection: the cluster access (liga_hadoop.access) for the configured HDFS folders, and the
test-connection steps.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from metadata.core.connections.test_connection import ErrorPack, Evidence, Matchers, check, when
from metadata.core.connections.test_connection.check import StepName
from metadata.core.connections.test_connection.checks.rest import call_endpoint, fetch_list, verify_access
from metadata.ingestion.connections.connection import BaseConnection
from metadata.ingestion.source.liga_hadoop.access import HdfsAccess, connect_hadoop
from metadata.ingestion.source.liga_hadoop.ambari import AmbariError
from metadata.ingestion.source.liga_hadoop.kerberos import KerberosError
from metadata.ingestion.source.liga_hadoop.webhdfs import HdfsError, normalize
from metadata.ingestion.source.storage.ligahdfs.scan import DEFAULT_ROOT, first_dataset

if TYPE_CHECKING:
    from metadata.core.connections.test_connection import ChecksProvider
    from metadata.generated.schema.entity.services.connections.storage.ligaHDFSConnection import (
        LigaHDFSConnection as LigaHDFSConnectionConfig,
    )
    from metadata.ingestion.connections.connection import Borrowed


def configured_roots(config: LigaHDFSConnectionConfig) -> list[str]:
    roots = [normalize(r) for r in (config.hdfsRoots or []) if r and r.strip()]
    return list(dict.fromkeys(roots)) or [normalize(DEFAULT_ROOT)]


def connect(config: LigaHDFSConnectionConfig) -> HdfsAccess:
    return connect_hadoop(config, configured_roots(config))


class LigaHdfsStep(StepName):
    """Test-connection steps of Liga-HDFS (testConnections/storage/ligaHDFS.json)."""

    CheckAccess = "CheckAccess"
    ListFolders = "ListFolders"
    ReadSchema = "ReadSchema"


LIGA_HDFS_ERRORS = ErrorPack(
    when(Matchers.exception(KerberosError)).diagnose(
        "Kerberos login failed", fix="Check the principal, the keytab mounted on the runner and krb5.conf."
    ),
    when(Matchers.contains("permission denied")).diagnose(
        "HDFS permission denied", fix="Grant the principal read on the folder (Ranger HDFS policy or POSIX ACL)."
    ),
    when(Matchers.contains("not found")).diagnose("HDFS folder not found", fix="Check the HDFS folder path."),
    when(Matchers.exception(AmbariError)).diagnose(
        "Ambari not readable", fix="Check the Ambari URL and user, or set the NameNode URLs instead."
    ),
    when(Matchers.exception(HdfsError)).diagnose(
        "WebHDFS request failed", fix="Check that the NameNodes are reachable from the ingestion runner."
    ),
)


class LigaHdfsChecks:
    def __init__(self, access: Borrowed[HdfsAccess]) -> None:
        self._access = access
        self.errors = LIGA_HDFS_ERRORS

    @check(LigaHdfsStep.CheckAccess)
    def check_access(self) -> Evidence:
        access = self._access.client
        evidence = verify_access(
            lambda: access.client.list_status(access.roots[0]), command="list the first HDFS folder"
        )
        cluster = f" on {access.discovery.cluster}" if access.discovery else ""
        return Evidence(summary=f"{access.ticket.settings.principal}{cluster}", command=evidence.command)

    @check(LigaHdfsStep.ListFolders)
    def list_folders(self) -> Evidence:
        access = self._access.client
        return fetch_list(
            lambda: [entry for root in access.roots for entry in access.client.list_status(root)],
            noun="entry",
            command=f"list {', '.join(access.roots)}",
        )

    @check(LigaHdfsStep.ReadSchema)
    def read_schema(self) -> Evidence:
        access = self._access.client
        found = call_endpoint(lambda: first_dataset(access.client, access.roots), command="read one dataset schema")
        summary = (
            f"{found.path}: {found.file_format}, {len(found.columns)} column(s)" if found else "no dataset found yet"
        )
        return Evidence(summary=summary, command="read one dataset schema")


class LigaHDFSConnection(BaseConnection):
    service_connection: LigaHDFSConnectionConfig

    def _get_client(self) -> HdfsAccess:
        return connect(self.service_connection)

    def checks(self) -> ChecksProvider:
        return LigaHdfsChecks(self.borrow())
