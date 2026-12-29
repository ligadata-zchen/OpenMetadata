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
Read-only Ambari REST client: the cluster facts the Liga Hadoop connectors need (NameNode HA, HBase
root, Ranger Admin, Kerberos realm, WebHDFS HTTP authentication). Ported from ligameta-poc
ldp/catoldp/ambari.py.

Only allowlisted configuration keys are read back, and any key that looks secret is dropped even
when allowlisted. Ambari logs in with SPNEGO, or with a user and password when Ambari has no
Kerberos authentication of its own.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any

import requests

from metadata.utils.logger import ingestion_logger

logger = ingestion_logger()

API = "/api/v1"
SECRETISH = re.compile(r"(?i)password|secret|keytab|credential|token")
ALLOWED_KEYS = {
    "core-site": (
        r"fs\.defaultFS",
        r"hadoop\.security\.authentication",
        r"hadoop\.http\.authentication\.type",
    ),
    "hdfs-site": (
        r"dfs\.nameservices",
        r"dfs\.ha\.namenodes\..*",
        r"dfs\.namenode\.http-address.*",
        r"dfs\.namenode\.https-address.*",
        r"dfs\.http\.policy",
    ),
    "hbase-site": (r"hbase\.rootdir", r"hbase\.security\.authentication"),
    "admin-properties": (r"policymgr_external_url",),
    "kerberos-env": (r"realm",),
}
STARTED = "STARTED"
KERBEROS = "kerberos"


class AmbariError(RuntimeError):
    def __init__(self, message: str, http_status: int = 502) -> None:
        super().__init__(message)
        self.http_status = http_status


@dataclass
class ClusterDiscovery:
    cluster: str
    stack: str | None = None
    security_type: str | None = None
    services: list[str] = field(default_factory=list)
    nameservice: str | None = None
    namenodes: list[str] = field(default_factory=list)  # WebHDFS bases, started NameNodes first
    hbase_rootdir: str | None = None
    ranger_url: str | None = None
    realm: str | None = None
    hadoop_security: str | None = None
    http_authentication: str | None = None

    @property
    def webhdfs_spnego(self) -> bool:
        """Whether the NameNode HTTP filter does SPNEGO; `simple` takes the user name on trust."""
        return (self.http_authentication or "simple").lower() == KERBEROS

    @property
    def problems(self) -> list[str]:
        found = []
        if (self.hadoop_security or "").lower() == KERBEROS and not self.webhdfs_spnego:
            found.append(
                "core-site hadoop.http.authentication.type is 'simple' on a Kerberos cluster: WebHDFS does not verify "
                "the Kerberos login. Ambari > HDFS > Configs > core-site: set it to 'kerberos'."
            )
        if not self.namenodes:
            found.append("No NameNode HTTP address in hdfs-site.")
        return found


def filter_config(config_type: str, properties: dict[str, str]) -> dict[str, str]:
    patterns = ALLOWED_KEYS.get(config_type, ())
    return {
        key: value
        for key, value in properties.items()
        if any(re.fullmatch(p, key) for p in patterns) and not SECRETISH.search(key)
    }


def namenode_urls(hdfs_site: dict[str, str]) -> tuple[str | None, list[str]]:
    """Nameservice and NameNode HTTP(S) bases from hdfs-site (HA pairs, else the single NameNode)."""
    https = hdfs_site.get("dfs.http.policy", "HTTP_ONLY").upper() == "HTTPS_ONLY"
    scheme = "https" if https else "http"
    nameservice = (hdfs_site.get("dfs.nameservices") or "").split(",")[0].strip() or None
    urls = []
    if nameservice:
        for namenode in (hdfs_site.get(f"dfs.ha.namenodes.{nameservice}") or "").split(","):
            address = hdfs_site.get(f"dfs.namenode.{scheme}-address.{nameservice}.{namenode.strip()}")
            if address:
                urls.append(f"{scheme}://{address}")
    if not urls:
        address = hdfs_site.get(f"dfs.namenode.{scheme}-address")
        if address:
            urls.append(f"{scheme}://{address}")
    return nameservice, urls


def _host(url: str) -> str:
    return re.sub(r"^https?://|:\d+$", "", url)


class AmbariClient:
    def __init__(
        self,
        url: str,
        cluster: str | None = None,
        auth: Any = None,
        verify: bool | str = True,
        timeout: int = 30,
        session: requests.Session | None = None,
    ) -> None:
        self.base = str(url).rstrip("/")
        self.cluster = cluster or None
        self.auth = auth
        self.timeout = timeout
        self.http = session or requests.Session()
        self.http.verify = verify

    def _get(self, path: str, **params: Any) -> dict:
        try:
            response = self.http.get(
                f"{self.base}{API}{path}",
                params=params or None,
                auth=self.auth,
                headers={"X-Requested-By": "openmetadata"},
                timeout=self.timeout,
            )
        except requests.RequestException as exc:
            raise AmbariError(f"Ambari {self.base} unreachable: {exc}") from exc
        if response.status_code in (401, 403):
            raise AmbariError(
                "Ambari denied access: check the Ambari user, or that Ambari accepts the Kerberos login", 401
            )
        if response.status_code == 404:
            raise AmbariError(f"Ambari: {path} not found", 404)
        if not response.ok:
            raise AmbariError(f"Ambari {path} -> HTTP {response.status_code}", response.status_code)
        return response.json()

    def cluster_name(self) -> str:
        if not self.cluster:
            items = self._get("/clusters").get("items") or []
            if not items:
                raise AmbariError("Ambari manages no cluster", 404)
            self.cluster = items[0]["Clusters"]["cluster_name"]
        return self.cluster

    def configs(self) -> dict[str, dict[str, str]]:
        """Allowlisted keys of the desired configurations."""
        name = self.cluster_name()
        desired = (
            self._get(f"/clusters/{name}", fields="Clusters/desired_configs")["Clusters"].get("desired_configs") or {}
        )
        configs = {}
        for config_type in ALLOWED_KEYS:
            if config_type in desired:
                items = (
                    self._get(
                        f"/clusters/{name}/configurations", type=config_type, tag=desired[config_type]["tag"]
                    ).get("items")
                    or []
                )
                configs[config_type] = filter_config(config_type, (items[0].get("properties") if items else None) or {})
        return configs

    def _started_hosts(self, service: str, component: str) -> set[str]:
        try:
            data = self._get(
                f"/clusters/{self.cluster_name()}/services/{service}/components/{component}",
                fields="host_components/HostRoles/host_name,host_components/HostRoles/state",
            )
        except AmbariError:
            return set()
        return {
            h["HostRoles"]["host_name"]
            for h in data.get("host_components") or []
            if h["HostRoles"].get("state") == STARTED
        }

    def discover(self) -> ClusterDiscovery:
        name = self.cluster_name()
        info = self._get(f"/clusters/{name}", fields="Clusters/version,Clusters/security_type")["Clusters"]
        services = [
            s["ServiceInfo"]["service_name"] for s in self._get(f"/clusters/{name}/services").get("items") or []
        ]
        configs = self.configs()
        nameservice, urls = namenode_urls(configs.get("hdfs-site", {}))
        started = self._started_hosts("HDFS", "NAMENODE")
        core = configs.get("core-site", {})
        return ClusterDiscovery(
            cluster=name,
            stack=info.get("version"),
            security_type=info.get("security_type"),
            services=services,
            nameservice=nameservice,
            namenodes=sorted(urls, key=lambda u: _host(u) not in started),
            hbase_rootdir=configs.get("hbase-site", {}).get("hbase.rootdir"),
            ranger_url=configs.get("admin-properties", {}).get("policymgr_external_url"),
            realm=configs.get("kerberos-env", {}).get("realm"),
            hadoop_security=core.get("hadoop.security.authentication"),
            http_authentication=core.get("hadoop.http.authentication.type"),
        )
