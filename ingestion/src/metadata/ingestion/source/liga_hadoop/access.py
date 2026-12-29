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
Connecting the Liga Hadoop connectors to a cluster: the Kerberos ticket (always first), the NameNodes
(configured, else discovered from Ambari) and the WebHDFS client. Shared by Liga-HDFS and Liga-HBase,
whose connections carry the same `ambari`, `namenodeUrls`, `kerberos`, SSL and timeout settings.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any
from urllib.parse import urlsplit

from metadata.ingestion.source.liga_aifabric.http import verify_for
from metadata.ingestion.source.liga_hadoop.ambari import AmbariClient, ClusterDiscovery
from metadata.ingestion.source.liga_hadoop.kerberos import KerberosSettings, KerberosTicket, ticket_for
from metadata.ingestion.source.liga_hadoop.webhdfs import HdfsError, WebHdfsClient
from metadata.utils.logger import ingestion_logger

logger = ingestion_logger()


@dataclass
class HdfsAccess:
    """Everything a Liga Hadoop run or browse needs, built once per connection."""

    client: WebHdfsClient
    ticket: KerberosTicket
    discovery: ClusterDiscovery | None
    roots: list[str]

    @property
    def filesystem(self) -> str:
        """`hdfs://<nameservice>` (HA) or `hdfs://<namenode host>`, the prefix of container full paths."""
        nameservice = self.discovery.nameservice if self.discovery else None
        host = nameservice or urlsplit(self.client.bases[0]).hostname or "hdfs"
        return f"hdfs://{host}"

    @property
    def namenode_ui(self) -> str:
        """The NameNode web UI of the active (or first) NameNode, for links to a folder."""
        base = self.client.active_base or self.client.bases[0]
        return base.removesuffix("/webhdfs/v1")


def _discover(config: Any, ticket: KerberosTicket, verify: bool | str) -> ClusterDiscovery:
    ambari = config.ambari
    if ambari.username:
        password = ambari.password.get_secret_value() if ambari.password else ""
        auth = (ambari.username, password)
    else:
        auth = ticket.http_auth()
    client = AmbariClient(str(ambari.ambariUrl), ambari.clusterName, auth, verify, config.timeout or 30)
    discovery = client.discover()
    for problem in discovery.problems:
        logger.warning(f"Liga Hadoop (Ambari {discovery.cluster}): {problem}")
    return discovery


def connect_hadoop(config: Any, roots: list[str]) -> HdfsAccess:
    """Ticket first (Kerberos is always on), then the NameNodes, then the WebHDFS client."""
    ticket = ticket_for(KerberosSettings.from_config(config.kerberos))
    ticket.ensure()
    verify = verify_for(config.verifySSL, config.sslConfig)
    discovery = _discover(config, ticket, verify) if config.ambari and config.ambari.ambariUrl else None
    urls = [u for u in (config.namenodeUrls or []) if u and u.strip()] or (discovery.namenodes if discovery else [])
    if not urls:
        raise HdfsError("No NameNode: set the Ambari URL or the NameNode URLs", 400)
    # A NameNode HTTP filter running `simple` never asks for SPNEGO: the principal's user name is sent instead.
    spnego = discovery.webhdfs_spnego if discovery else True
    client = WebHdfsClient(
        urls,
        auth=ticket.http_auth() if spnego else None,
        verify=verify,
        timeout=config.timeout or 30,
        pseudo_user=None if spnego else ticket.settings.short_name,
    )
    return HdfsAccess(client=client, ticket=ticket, discovery=discovery, roots=roots)
