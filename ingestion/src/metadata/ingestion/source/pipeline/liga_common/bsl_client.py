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
Read-only client for the BSL Designer: the top-level BSLs and the DSL files of one.

A BSL's DSL comes back as a tree - the BSL's own files plus its sub-BSLs' - which is
the online form of a BSL module folder. Only login and GET calls are made; nothing is
ever written to the Designer.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Any
from urllib.parse import quote

import requests

from metadata.generated.schema.security.ssl.verifySSLConfig import VerifySSL
from metadata.utils.ssl_registry import get_verify_ssl_fn

if TYPE_CHECKING:
    from collections.abc import Iterator

    from metadata.generated.schema.entity.services.connections.pipeline.liga.bslApiSource import (
        BslDesigner,
    )

LOGIN_PATH = "/auth/login"
LATEST_PATH = "/bsl/all/latest"
DSL_PATH = "/bsl/{id}/{version}/dsl"
# Named like the files of a BSL module folder on the volume
FILE_SUFFIXES = {
    "ENTITY": "entity",
    "UPDATER_AND_SNAPSHOT": "entity.upd.state1",
    "CACHE": "caches",
    "POPULATE_CACHE": "populate.caches",
}


class BslDesignerError(RuntimeError):
    """The BSL Designer could not be reached or answered something unexpected."""


@dataclass(frozen=True)
class BslFile:
    name: str
    text: str
    module: str  # the BSL or sub-BSL the file belongs to


@dataclass(frozen=True)
class BslRef:
    """The latest version of one top-level BSL."""

    id: str
    name: str
    version: int
    created_by: str | None = None
    description: str | None = None


def _file_name(bsl_name: str, dsl_file: dict, seen: set[str]) -> str:
    kind = str(dsl_file.get("type") or "dsl")
    name = dsl_file.get("fileNameOverride") or f"{bsl_name}.{FILE_SUFFIXES.get(kind, kind.lower())}.dsl"
    unique, index = name, 1
    while unique in seen:
        index += 1
        unique = name.removesuffix(".dsl") + f".{index}.dsl"
    seen.add(unique)
    return unique


def _walk(node: dict, seen: set[str]) -> Iterator[BslFile]:
    name = str(node.get("bslName") or node.get("bslId") or "bsl")
    for dsl_file in node.get("files") or []:
        yield BslFile(_file_name(name, dsl_file, seen), str(dsl_file.get("content") or ""), name)
    for sub in node.get("subBsls") or []:
        yield from _walk(sub, seen)


class BslDesignerClient:
    def __init__(self, config: BslDesigner, session: requests.Session | None = None) -> None:
        self.config = config
        host = str(config.hostPort).rstrip("/")
        self.api_url = host if host.endswith("/api") else f"{host}/api"
        self.timeout = config.timeout or 60
        self.http = session or requests.Session()
        verify = get_verify_ssl_fn(config.verifySSL or VerifySSL.no_ssl)(config.sslConfig)
        self.http.verify = True if verify is None else verify
        self._token = ""

    def _login(self) -> str:
        try:
            response = self.http.post(
                self.api_url + LOGIN_PATH,
                json={"email": self.config.username, "password": self.config.password.get_secret_value()},
                timeout=self.timeout,
            )
        except requests.RequestException as exc:
            raise BslDesignerError(f"BSL Designer {self.api_url} unreachable: {exc}") from exc
        if response.status_code in (401, 403):
            raise BslDesignerError("BSL Designer rejected the login; check the Username and Password")
        if not response.ok:
            raise BslDesignerError(f"BSL Designer login -> HTTP {response.status_code}")
        token = ((response.json() or {}).get("data") or {}).get("token")
        if not token:
            raise BslDesignerError("BSL Designer login returned no token")
        return token

    def _get(self, path: str) -> Any:
        for attempt in (0, 1):
            if not self._token:
                self._token = self._login()
            try:
                response = self.http.get(
                    self.api_url + path, headers={"Authorization": f"Bearer {self._token}"}, timeout=self.timeout
                )
            except requests.RequestException as exc:
                raise BslDesignerError(f"BSL Designer {path} unreachable: {exc}") from exc
            if response.status_code == 401 and attempt == 0:
                self._token = ""
                continue
            if not response.ok:
                raise BslDesignerError(f"BSL Designer {path} -> HTTP {response.status_code}")
            return (response.json() or {}).get("data")
        raise BslDesignerError(f"BSL Designer {path} -> HTTP 401 after a fresh login")

    def bsls(self) -> list[BslRef]:
        """Latest version of every top-level BSL; sub-BSLs come with their parent."""
        listing = self._get(LATEST_PATH)
        if not isinstance(listing, list):
            raise BslDesignerError("unexpected BSL listing from the BSL Designer (not a list)")
        refs = [
            BslRef(
                id=str(item["id"]),
                name=str(item.get("name") or item["id"]),
                version=int(item.get("version") or 1),
                created_by=item.get("createdBy"),
                description=item.get("description") or None,
            )
            for item in listing
            if isinstance(item, dict) and item.get("id") and not item.get("parentId")
        ]
        return sorted(refs, key=lambda ref: ref.name.lower())

    def files(self, bsl: BslRef) -> list[BslFile]:
        """The DSL files of `bsl` and its sub-BSLs, in tree order."""
        tree = self._get(DSL_PATH.format(id=quote(bsl.id, safe=""), version=bsl.version))
        if not isinstance(tree, dict):
            raise BslDesignerError(f"no DSL for BSL {bsl.name} v{bsl.version}")
        return list(_walk(tree, set()))
