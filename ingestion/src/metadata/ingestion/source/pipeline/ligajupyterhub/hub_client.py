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
Read-only JupyterHub client: hub version, spawn-page profiles, users and their servers.

Ported from ligameta-poc ligameta/aifabric/jupyterhub.py. The profile list (images, limits) lives
in the hub's Helm values secret, which is never read: the spawn page users see when starting a
server is the source of profile names, descriptions and choices. The page needs a hub login
(form login with the `_xsrf` cookie); users and servers come from the REST API with the same
session (JupyterHub 4 wants `X-XSRFToken` on cookie-authenticated API calls), or with an API token.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any
from urllib.parse import urlsplit, urlunsplit

import lxml.html
import requests

from metadata.ingestion.source.liga_aifabric.http import verify_for

if TYPE_CHECKING:
    from metadata.generated.schema.entity.services.connections.pipeline.ligaJupyterHubConnection import (
        LigaJupyterHubConnection,
    )

HUB_PREFIX = "/hub"
LOGIN_PATH = "/hub/login"
XSRF_COOKIE = "_xsrf"
DEFAULT_SERVER = "(default)"
REDIRECTS = (301, 302, 303, 307, 308)


class HubError(RuntimeError):
    def __init__(self, message: str, http_status: int = 502) -> None:
        super().__init__(message)
        self.http_status = http_status


@dataclass
class Profile:
    """A spawn-page profile, in page order (the index KubeSpawner's image puller numbers it by)."""

    index: int
    slug: str
    display_name: str
    description: str = ""
    default: bool = False
    options: dict[str, list[dict]] = field(default_factory=dict)
    cpu: float | None = None
    memory: str | None = None
    gpu: int | None = None


@dataclass
class Server:
    user: str
    name: str
    started: str | None
    last_activity: str | None
    ready: bool
    pending: str | None
    url: str | None
    profile: str | None
    image: str | None


def hub_base(url: str) -> str:
    """The server root of a hub URL given as root, /hub, /hub/spawn or any other hub page."""
    parts = urlsplit(str(url).rstrip("/"))
    path = parts.path
    if path == HUB_PREFIX or path.startswith(f"{HUB_PREFIX}/"):
        path = ""
    elif f"{HUB_PREFIX}/" in path:
        path = path[: path.index(f"{HUB_PREFIX}/")]
    return urlunsplit((parts.scheme, parts.netloc, path, "", "")).rstrip("/")


def _text(element) -> str:
    return re.sub(r"\s+", " ", element.text_content()).strip() if element is not None else ""


def _profile_box(radio):
    """The element holding one profile: the label around the radio, widened until it has the name."""
    labels = radio.xpath("ancestor::label[1]")
    box = labels[0] if labels else radio.getparent()
    while box is not None and not box.xpath(".//h3|.//h4|.//strong|.//p") and box.tag != "form":
        box = box.getparent()
    return box if box is not None else radio.getparent()


def _option_key(select_name: str, slug: str) -> str:
    """`profile-option-<slug>--<key>` (KubeSpawner) -> `<key>`."""
    prefix = f"profile-option-{slug}--"
    return select_name[len(prefix) :] if select_name.startswith(prefix) else select_name


def parse_profiles(html: str) -> list[Profile]:
    """Profiles of a KubeSpawner spawn form (radio inputs name="profile"), in page order."""
    if not (html or "").strip():
        return []
    document = lxml.html.fromstring(html)
    profiles = []
    for index, radio in enumerate(document.xpath('//input[@name="profile"]')):
        box = _profile_box(radio)
        slug = radio.get("value") or f"profile-{index}"
        headings = box.xpath(".//h3|.//h4|.//strong")
        name = _text(headings[0]) if headings else slug
        description = " ".join(t for t in (_text(p) for p in box.xpath(".//p")) if t and t != name)
        options = {
            _option_key(select.get("name") or "", slug): [
                {"value": o.get("value"), "label": _text(o), "selected": o.get("selected") is not None}
                for o in select.xpath(".//option")
            ]
            for select in box.xpath(".//select")
        }
        profiles.append(
            Profile(
                index=index,
                slug=slug,
                display_name=name,
                description=description,
                default=radio.get("checked") is not None,
                options=options,
                **limits_from_text(f"{name} {description}"),
            )
        )
    return profiles


_MEM_X_CPU = re.compile(r"(\d+(?:\.\d+)?)\s*(gi?|g)b?\s*x\s*(\d+(?:\.\d+)?)\b", re.I)  # "16Gx2": 16G RAM, 2 cores
_CPU = re.compile(r"(\d+(?:\.\d+)?)\s*(?:v?cpus?|cores?)\b", re.I)
_MEM = re.compile(r"(\d+(?:\.\d+)?)\s*(gi?b?|g|mi?b?|m)\b\s*(?:of\s*)?(?:ram|mem(?:ory)?)", re.I)
_MEM_AFTER = re.compile(r"(?:ram|mem(?:ory)?)\D{0,12}(\d+(?:\.\d+)?)\s*(gi?b?|g|mi?b?)", re.I)
_GPU = re.compile(r"(\d+)\s*(?:x\s*)?(?:nvidia\s*)?gpus?\b|\bgpu\b", re.I)


def _memory_unit(unit: str) -> str:
    return unit.upper().rstrip("B").replace("GI", "Gi").replace("MI", "Mi")


def limits_from_text(text: str) -> dict[str, Any]:
    """CPU / memory / GPU written in a profile name or description ('4 CPU, 16G RAM, 1 GPU', '16Gx2')."""
    value = text or ""
    limits: dict[str, Any] = {}
    if match := _MEM_X_CPU.search(value):
        limits["memory"], limits["cpu"] = f"{match.group(1)}G", float(match.group(3))
    if "cpu" not in limits and (match := _CPU.search(value)):
        limits["cpu"] = float(match.group(1))
    if "memory" not in limits and (match := _MEM.search(value) or _MEM_AFTER.search(value)):
        limits["memory"] = f"{match.group(1)}{_memory_unit(match.group(2))}"
    if match := _GPU.search(value):
        limits["gpu"] = int(match.group(1)) if match.group(1) else 1
    return limits


def servers_of(users: list[dict]) -> list[Server]:
    """Servers of hub API users (`GET /hub/api/users`), the default server named `(default)`."""
    return [
        Server(
            user=user.get("name") or "",
            name=name or DEFAULT_SERVER,
            started=server.get("started"),
            last_activity=server.get("last_activity"),
            ready=bool(server.get("ready")),
            pending=server.get("pending"),
            url=server.get("url"),
            profile=(server.get("user_options") or {}).get("profile")
            or (server.get("state") or {}).get("profile_slug"),
            image=(server.get("user_options") or {}).get("image"),
        )
        for user in users
        for name, server in (user.get("servers") or {}).items()
    ]


class LigaJupyterHubClient:
    def __init__(self, config: LigaJupyterHubConnection, session: requests.Session | None = None) -> None:
        self.base = hub_base(config.hubUrl)
        self.timeout = config.timeout or 30
        self.http = session or requests.Session()
        self.http.verify = verify_for(config.verifySSL, config.sslConfig)
        self.username = config.username
        self.password = config.password.get_secret_value() if config.password else ""
        self.token = config.apiToken.get_secret_value() if config.apiToken else None
        self._logged_in = False

    @property
    def spawn_url(self) -> str:
        return f"{self.base}/hub/spawn"

    def _request(self, method: str, path: str, **kwargs) -> requests.Response:
        try:
            return self.http.request(method, f"{self.base}{path}", timeout=self.timeout, **kwargs)
        except requests.RequestException as exc:
            raise HubError(f"JupyterHub {self.base} unreachable: {exc}") from exc

    def version(self) -> str:
        response = self._request("GET", "/hub/api/")
        if response.status_code == 404:
            raise HubError(f"JupyterHub API not found at {self.base}/hub/api/", 404)
        if not response.ok:
            raise HubError(f"JupyterHub API -> HTTP {response.status_code}", response.status_code)
        return str(response.json().get("version") or "")

    def login(self, force: bool = False) -> None:
        if self._logged_in and not force:
            return
        if not (self.username and self.password):
            raise HubError("No Username and Password: the spawn page needs a hub login", 401)
        page = self._request("GET", LOGIN_PATH)
        xsrf = (
            self.http.cookies.get(XSRF_COOKIE)
            or (re.search(r'name="_xsrf" value="([^"]+)"', page.text) or [None, ""])[1]
        )
        response = self._request(
            "POST",
            LOGIN_PATH,
            data={"username": self.username, "password": self.password, "_xsrf": xsrf or ""},
            allow_redirects=False,
        )
        if response.status_code not in REDIRECTS or LOGIN_PATH in (response.headers.get("location") or ""):
            raise HubError("JupyterHub rejected the login; check the Username and Password", 401)
        self._logged_in = True

    def _page(self, path: str) -> requests.Response:
        """A hub page with the login session, logging in again once when the session expired."""
        self.login()
        response = self._request("GET", path)
        if response.status_code == 403 or LOGIN_PATH in response.url:
            self.login(force=True)
            response = self._request("GET", path)
        return response

    def profiles(self) -> list[Profile]:
        response = self._page("/hub/spawn")
        if not response.ok:
            raise HubError(f"JupyterHub spawn page -> HTTP {response.status_code}", response.status_code)
        return parse_profiles(response.text)

    def _api_users(self) -> requests.Response:
        params = {"state": "active"}
        if self.token:
            return self._request(
                "GET", "/hub/api/users", params=params, headers={"Authorization": f"token {self.token}"}
            )
        self.login()
        return self._request(
            "GET", "/hub/api/users", params=params, headers={"X-XSRFToken": self.http.cookies.get(XSRF_COOKIE) or ""}
        )

    def servers(self) -> list[Server]:
        """Active user servers; needs a hub admin login, or a token with read:users and read:servers."""
        response = self._api_users()
        if response.status_code in (401, 403):
            raise HubError(
                "JupyterHub denied the user list; use an admin account, or an API Token with read:users and read:servers",
                403,
            )
        if not response.ok:
            raise HubError(f"JupyterHub users -> HTTP {response.status_code}", response.status_code)
        return servers_of(response.json())
