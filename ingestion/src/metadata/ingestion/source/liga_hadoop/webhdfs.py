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
Read-only WebHDFS client with NameNode HA failover. Ported from ligameta-poc ldp/catoldp/hdfs_browser.py
on plain `requests` (no `hdfs` package); only LISTSTATUS, GETFILESTATUS, GETCONTENTSUMMARY and OPEN
are ever sent.

Authentication is the caller's SPNEGO auth object. A cluster whose NameNode HTTP filter still runs
`simple` authentication never challenges for SPNEGO; for it the caller passes `pseudo_user` (the
principal's short name), sent as `user.name`, and the cluster admin should enable SPNEGO.
"""

from __future__ import annotations

import posixpath
from dataclasses import dataclass
from typing import Any

import requests

from metadata.utils.logger import ingestion_logger

logger = ingestion_logger()

API_PREFIX = "/webhdfs/v1"
STANDBY_MARKERS = ("StandbyException", "Operation category READ is not supported")
HIDDEN_PREFIXES = (".", "_", "$")
DIRECTORY = "DIRECTORY"


class HdfsError(RuntimeError):
    def __init__(self, message: str, http_status: int = 502) -> None:
        super().__init__(message)
        self.http_status = http_status


@dataclass(frozen=True)
class FileStatus:
    name: str
    path: str
    type: str
    length: int = 0
    modification_time: int | None = None
    owner: str | None = None
    group: str | None = None
    permission: str | None = None

    @property
    def is_dir(self) -> bool:
        return self.type == DIRECTORY

    @property
    def hidden(self) -> bool:
        return self.name.startswith(HIDDEN_PREFIXES)


@dataclass(frozen=True)
class ContentSummary:
    length: int
    file_count: int
    directory_count: int


def normalize(path: str) -> str:
    """An absolute HDFS path without `..`, `.` or a trailing slash."""
    value = posixpath.normpath("/" + (path or "/").strip().lstrip("/"))
    value = "/" + value.lstrip("/")
    return "/" if value == "/" else value.rstrip("/")


def api_base(url: str) -> str:
    """NameNode `http(s)://host:port` or a Knox / HttpFS URL already ending in /webhdfs/v1."""
    value = str(url).rstrip("/")
    return value if value.endswith(API_PREFIX) else f"{value}{API_PREFIX}"


def _remote_exception(response: requests.Response) -> tuple[str, str]:
    try:
        remote = response.json().get("RemoteException") or {}
    except ValueError:
        return "", response.text[:300]
    return remote.get("exception") or "", remote.get("message") or ""


def _is_standby(response: requests.Response) -> bool:
    if response.status_code not in (403, 500):
        return False
    exception, message = _remote_exception(response)
    return any(marker in f"{exception} {message}" for marker in STANDBY_MARKERS)


class WebHdfsClient:
    def __init__(
        self,
        urls: list[str],
        auth: Any = None,
        verify: bool | str = True,
        timeout: int = 30,
        pseudo_user: str | None = None,
        session: requests.Session | None = None,
    ) -> None:
        if not urls:
            raise HdfsError("No NameNode URL: discover it from Ambari or set it in the connection", 400)
        self.bases = [api_base(u) for u in urls]
        self.auth = auth
        self.timeout = timeout
        self.pseudo_user = pseudo_user
        self.http = session or requests.Session()
        self.http.verify = verify
        self._active: str | None = None

    @property
    def active_base(self) -> str | None:
        return self._active

    def _order(self) -> list[str]:
        return ([self._active] if self._active else []) + [b for b in self.bases if b != self._active]

    def _send(self, base: str, op: str, path: str, params: dict) -> requests.Response:
        query = {"op": op, **params, **({"user.name": self.pseudo_user} if self.pseudo_user else {})}
        return self.http.get(f"{base}{path}", params=query, auth=self.auth, timeout=self.timeout)

    def _request(self, op: str, path: str, **params: Any) -> requests.Response:
        target = normalize(path)
        failures = []
        for base in self._order():
            try:
                response = self._send(base, op, target, params)
            except (requests.ConnectionError, requests.Timeout) as exc:
                failures.append(f"{base}: {type(exc).__name__}")
                continue
            if _is_standby(response):
                failures.append(f"{base}: standby")
                continue
            self._active = base
            return self._checked(response, op, target)
        raise HdfsError(f"No active NameNode reachable ({'; '.join(failures)})")

    @staticmethod
    def _checked(response: requests.Response, op: str, path: str) -> requests.Response:
        if response.ok:
            return response
        exception, message = _remote_exception(response)
        if "not authenticated by filter" in message or "Authentication required" in message:
            raise HdfsError(
                "The NameNode HTTP filter did not accept the login: enable SPNEGO in core-site "
                "(hadoop.http.authentication.type=kerberos), or check the pseudo user of a simple-auth cluster",
                401,
            )
        if response.status_code == 401:
            raise HdfsError("WebHDFS rejected the Kerberos login (SPNEGO): check the principal's ticket", 401)
        if exception == "AccessControlException" or response.status_code == 403:
            raise HdfsError(f"HDFS permission denied on {path}: grant read in Ranger HDFS or POSIX ACLs", 403)
        if exception == "FileNotFoundException" or response.status_code == 404:
            raise HdfsError(f"HDFS path not found: {path}", 404)
        raise HdfsError(f"WebHDFS {op} {path} -> HTTP {response.status_code} {exception}: {message[:200]}")

    def list_status(self, path: str) -> list[FileStatus]:
        target = normalize(path)
        statuses = self._request("LISTSTATUS", target).json()["FileStatuses"]["FileStatus"]
        return sorted(
            (self._status(target, s) for s in statuses),
            key=lambda s: (not s.is_dir, s.name),
        )

    def file_status(self, path: str) -> FileStatus:
        target = normalize(path)
        status = self._request("GETFILESTATUS", target).json()["FileStatus"]
        return self._status(posixpath.dirname(target) or "/", {**status, "pathSuffix": posixpath.basename(target)})

    def content_summary(self, path: str) -> ContentSummary:
        summary = self._request("GETCONTENTSUMMARY", path).json()["ContentSummary"]
        return ContentSummary(
            length=int(summary.get("length") or 0),
            file_count=int(summary.get("fileCount") or 0),
            directory_count=int(summary.get("directoryCount") or 0),
        )

    def read(self, path: str, offset: int = 0, length: int | None = None) -> bytes:
        """Bytes of a file; OPEN redirects to a DataNode with a delegation token, which requests follows."""
        params: dict[str, Any] = {"offset": offset}
        if length is not None:
            params["length"] = length
        return self._request("OPEN", path, **params).content

    @staticmethod
    def _status(parent: str, status: dict) -> FileStatus:
        name = status.get("pathSuffix") or posixpath.basename(parent)
        return FileStatus(
            name=name,
            path=normalize(posixpath.join(parent, name)),
            type=status.get("type") or "",
            length=int(status.get("length") or 0),
            modification_time=status.get("modificationTime"),
            owner=status.get("owner"),
            group=status.get("group"),
            permission=status.get("permission"),
        )
