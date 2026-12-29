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
The form's "Discover from Ambari" button: read the cluster settings a Liga Hadoop connection needs
(NameNodes, HBase root, Ranger Admin URL, realm) from the Ambari of its `ambari` section. Runs on
the ingestion runner. Ambari is logged in to with its user when one is set, else with SPNEGO,
which needs the Kerberos ticket. Nothing but allowlisted, non-secret configuration is returned.
"""

from __future__ import annotations

from typing import Any

from metadata.generated.schema.entity.automations.response.ligaSourceBrowseResponse import (
    AmbariDiscovery,
    LigaSourceBrowseResponse,
)
from metadata.ingestion.source.liga_aifabric.http import verify_for
from metadata.ingestion.source.liga_hadoop.ambari import AmbariClient, AmbariError, ClusterDiscovery
from metadata.ingestion.source.liga_hadoop.kerberos import KerberosError, KerberosSettings, ticket_for


def ambari_client(config: Any) -> AmbariClient:
    ambari = config.ambari
    if ambari is None or not ambari.ambariUrl:
        raise AmbariError("Set the Ambari URL first", 400)
    if ambari.username:
        auth = (ambari.username, ambari.password.get_secret_value() if ambari.password else "")
    else:
        auth = ticket_for(KerberosSettings.from_config(config.kerberos)).http_auth()
    return AmbariClient(
        str(ambari.ambariUrl),
        ambari.clusterName,
        auth,
        verify_for(config.verifySSL, config.sslConfig),
        config.timeout or 30,
    )


def to_response(found: ClusterDiscovery) -> AmbariDiscovery:
    return AmbariDiscovery(
        cluster=found.cluster,
        stack=found.stack,
        nameservice=found.nameservice,
        namenodeUrls=found.namenodes or None,
        hbaseRootDir=found.hbase_rootdir,
        rangerUrl=found.ranger_url,
        realm=found.realm,
        webhdfsAuthentication=found.http_authentication,
        problems=found.problems or None,
    )


def discover(config: Any) -> LigaSourceBrowseResponse:
    try:
        return LigaSourceBrowseResponse(items=[], discovery=to_response(ambari_client(config).discover()))
    except (AmbariError, KerberosError) as exc:
        return LigaSourceBrowseResponse(items=[], error=str(exc))
