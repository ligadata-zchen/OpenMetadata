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
Read-only Ranger Admin client (public v2 API). Ported from ligameta-poc ldp/catoldp/ranger.py.
Only GET calls are sent; nothing is ever written to Ranger.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

import requests

API = "/service/public/v2/api"
POLICY_TYPES = {0: "access", 1: "masking", 2: "row filter"}
ITEM_KINDS = (
    ("policyItems", "allow"),
    ("denyPolicyItems", "deny"),
    ("dataMaskPolicyItems", "mask"),
    ("rowFilterPolicyItems", "row filter"),
)


class RangerError(RuntimeError):
    def __init__(self, message: str, http_status: int = 502) -> None:
        super().__init__(message)
        self.http_status = http_status


@dataclass(frozen=True)
class RangerService:
    name: str
    type: str
    enabled: bool = True


@dataclass(frozen=True)
class Resource:
    values: tuple[str, ...]
    excludes: bool = False
    recursive: bool = False


@dataclass(frozen=True)
class PolicyItem:
    kind: str  # allow | deny | mask | row filter
    users: tuple[str, ...] = ()
    groups: tuple[str, ...] = ()
    roles: tuple[str, ...] = ()
    accesses: tuple[str, ...] = ()
    mask_type: str | None = None
    row_filter: str | None = None

    @property
    def grantees(self) -> str:
        who = (
            [f"user {u}" for u in self.users] + [f"group {g}" for g in self.groups] + [f"role {r}" for r in self.roles]
        )
        return ", ".join(who) or "-"

    @property
    def effect(self) -> str:
        return self.mask_type or self.row_filter or ", ".join(self.accesses) or "-"


@dataclass(frozen=True)
class RangerPolicy:
    id: int
    name: str
    service: str
    policy_type: str
    enabled: bool
    resources: dict[str, Resource] = field(default_factory=dict)
    items: tuple[PolicyItem, ...] = ()
    zone: str | None = None


def _item(raw: dict, kind: str) -> PolicyItem:
    return PolicyItem(
        kind=kind,
        users=tuple(raw.get("users") or ()),
        groups=tuple(raw.get("groups") or ()),
        roles=tuple(raw.get("roles") or ()),
        accesses=tuple(a.get("type") for a in raw.get("accesses") or () if a.get("isAllowed", True)),
        mask_type=(raw.get("dataMaskInfo") or {}).get("dataMaskType"),
        row_filter=(raw.get("rowFilterInfo") or {}).get("filterExpr"),
    )


def policy_from(raw: dict) -> RangerPolicy:
    resources = {
        key: Resource(tuple(v.get("values") or ()), bool(v.get("isExcludes")), bool(v.get("isRecursive")))
        for key, v in (raw.get("resources") or {}).items()
    }
    items = tuple(_item(item, kind) for key, kind in ITEM_KINDS for item in raw.get(key) or ())
    return RangerPolicy(
        id=int(raw.get("id") or 0),
        name=raw.get("name") or "",
        service=raw.get("service") or "",
        policy_type=POLICY_TYPES.get(raw.get("policyType") or 0, str(raw.get("policyType"))),
        enabled=raw.get("isEnabled", True) is not False,
        resources=resources,
        items=items,
        zone=raw.get("zoneName") or None,
    )


class RangerClient:
    def __init__(
        self,
        url: str,
        auth: Any = None,
        verify: bool | str = True,
        timeout: int = 30,
        session: requests.Session | None = None,
    ) -> None:
        self.base = str(url).rstrip("/")
        self.auth = auth
        self.timeout = timeout
        self.http = session or requests.Session()
        self.http.verify = verify

    def _get(self, path: str, **params: Any) -> Any:
        try:
            response = self.http.get(
                f"{self.base}{API}{path}",
                params=params or None,
                auth=self.auth,
                headers={"Accept": "application/json"},
                timeout=self.timeout,
            )
        except requests.RequestException as exc:
            raise RangerError(f"Ranger {self.base} unreachable: {exc}") from exc
        if response.status_code in (401, 403):
            raise RangerError(
                "Ranger denied access: the principal (or Ranger user) needs the Auditor role, "
                "and Ranger Admin must accept its login",
                401,
            )
        if not response.ok:
            raise RangerError(f"Ranger {path} -> HTTP {response.status_code}", response.status_code)
        return response.json()

    def services(self) -> list[RangerService]:
        return [
            RangerService(s.get("name") or "", s.get("type") or "", s.get("isEnabled", True) is not False)
            for s in self._get("/service") or []
        ]

    def policies(self, service: str) -> list[RangerPolicy]:
        return [policy_from(p) for p in self._get("/policy", serviceName=service) or []]
