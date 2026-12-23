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
Read-only client for Flare 4: environments, deployed pipelines, their DSL and the
environment variables the DSL placeholders resolve to.

Ported from ligameta-poc ligameta/meta/flare.py. Flare has two services with their
own auth: the UI portal (login, environments, getDeployedDSL) and one DIEnvService
per environment (deployed pipelines, masterEnv).
"""

from __future__ import annotations

import base64
import json
import re
import time
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any
from urllib.parse import quote

import requests

from metadata.utils.logger import ingestion_logger

if TYPE_CHECKING:
    from metadata.generated.schema.entity.services.connections.pipeline.liga.flareSource import (
        Flare4Api,
    )

logger = ingestion_logger()

LOGIN_PATH = "/authentication/login"
ENVS_PATH = "/environments/getEnvironments"
ENV_PATH = "/environments/getEnvironment/{id}"
LIST_PATH = "/pipeline/getDeployedPipelines"
MASTER_ENV_PATH = "/masterEnv/getMasterEnv"
DSL_PATH = "/pipeline/getDeployedDSL/{id}/{envId}/{version}"
DSL_KEYS = ("pipelineDsl", "dsl", "dslText")
TOKEN_PATHS = ("data.token", "token", "data.jwt", "data.accessToken", "access_token")
ENV_VAR_NAME_KEYS = ("name", "key", "varName", "envVarName", "variableName")
ENV_VAR_VALUE_KEYS = ("value", "val", "varValue", "envVarValue", "defaultValue")
SECRET_KEY = re.compile(r"(?i)pass|secret|token|auth|cred|key")
AUTH_SCHEME = re.compile(r"(?i)^(bearer|basic|token)\s")
# re-login this long before a portal token expires
TOKEN_REFRESH_MARGIN_SECONDS = 300
NO_DEPLOYED_VERSION = "-1"


class FlareError(RuntimeError):
    """Flare could not be reached or answered something unexpected."""


@dataclass(frozen=True)
class FlareEnvironment:
    id: str
    name: str
    description: str = ""
    status: str | None = None
    di_url: str = ""
    namespace: str = ""


@dataclass(frozen=True)
class FlarePipeline:
    id: str
    name: str
    version: str
    status: str | None = None
    description: str = ""
    created_by: str | None = None


def _dig(payload: Any, dotted: str) -> Any:
    for part in dotted.split("."):
        if not isinstance(payload, dict) or part not in payload:
            return None
        payload = payload[part]
    return payload


def _unwrap(payload: Any) -> Any:
    if isinstance(payload, dict) and "data" in payload and len(payload) <= 4:
        return payload["data"]
    return payload


def _first(record: dict, *keys: str) -> Any:
    return next((record[k] for k in keys if record.get(k) not in (None, "")), None)


def _jwt_expiry(token: str) -> int | None:
    try:
        part = token.split(".")[1]
        return int(json.loads(base64.urlsafe_b64decode(part + "=" * (-len(part) % 4)))["exp"])
    except (IndexError, ValueError, KeyError, TypeError):
        return None


def _version_key(version: Any) -> tuple:
    return tuple(int(p) if p.isdigit() else 0 for p in re.split(r"[.\-]", str(version or "0")))


def _di_url(record: dict) -> str:
    """The environment's DIEnvService URL when the portal record names one (never a credential field)."""
    for key, value in record.items():
        if (
            isinstance(value, str)
            and value.startswith("http")
            and not SECRET_KEY.search(key)
            and "dienvservice" in value.lower()
        ):
            return value.rstrip("/")
    for key in ("diUrl", "diServiceUrl", "envServiceUrl", "serviceUrl", "url", "endpoint"):
        value = record.get(key)
        if isinstance(value, str) and value.startswith("http"):
            return value.rstrip("/")
    return ""


def env_segment(env: FlareEnvironment) -> str:
    """Ingress path segment of an environment's DI service: env-<x> for namespace flare4-<x>, else its name."""
    match = re.search(r"\.flare4-([\w-]+)\.svc", env.di_url) or re.search(r"\bflare4-([\w-]+)", env.namespace)
    return quote(f"env-{match.group(1)}" if match else (env.name or env.id), safe="")


def parse_env_variables(master_env: Any) -> tuple[dict[str, str], list[str]]:
    """`${NAME}` -> value from a getMasterEnv payload, plus the names that carry no value.

    `envVariables` is a list of records, a plain mapping, or a list of bare names
    (`"${RFS_FS_Live}"`, no value) depending on the Flare build.
    """
    raw = master_env.get("envVariables") if isinstance(master_env, dict) else None
    entries: list[tuple[str, Any]] = []
    if isinstance(raw, dict):
        entries = list(raw.items())
    elif isinstance(raw, list):
        entries = [
            (str(_first(item, *ENV_VAR_NAME_KEYS) or ""), _first(item, *ENV_VAR_VALUE_KEYS))
            if isinstance(item, dict)
            else (item, None)
            for item in raw
            if isinstance(item, (dict, str))
        ]
    values: dict[str, str] = {}
    missing: list[str] = []
    for name, value in entries:
        if not name:
            continue
        placeholder = name if name.startswith("${") else "${%s}" % name  # noqa: UP031
        if isinstance(value, (str, int, float)) and str(value) != "":
            values[placeholder] = str(value)
        else:
            missing.append(placeholder)
    return values, sorted(missing)


class FlareClient:
    """Read-only Flare 4 client. Nothing is ever written to Flare."""

    def __init__(self, config: Flare4Api, session: requests.Session | None = None) -> None:
        self.config = config
        self.portal_url = str(config.portalUrl).rstrip("/")
        self.di_base = str(config.diBaseUrl).rstrip("/") if config.diBaseUrl else ""
        self.timeout = config.timeout or 60
        self.http = session or requests.Session()
        self.http.verify = bool(config.verifySSL)
        self._token = ""

    # -- auth -----------------------------------------------------------
    def _secret(self, value: Any) -> str:
        return value.get_secret_value() if value is not None else ""

    def can_login(self) -> bool:
        return bool(self.config.username and self._secret(self.config.password))

    def auth_header(self, force_login: bool = False) -> str:
        """The configured token first; a login when there is none, it expires or it was rejected."""
        configured = self._secret(self.config.token)
        if configured and not force_login and not self._token:
            return configured if AUTH_SCHEME.match(configured) else f"Bearer {configured}"
        expiry = _jwt_expiry(self._token) if self._token else None
        is_fresh = self._token and (expiry is None or expiry - time.time() > TOKEN_REFRESH_MARGIN_SECONDS)
        if force_login or not is_fresh:
            self._token = self._login()
        return f"Bearer {self._token}"

    def _login(self) -> str:
        if not self.can_login():
            raise FlareError("Flare login needs Username and Password (or a valid Portal Token)")
        user, password = (
            base64.b64encode(x.encode()).decode() for x in (self.config.username, self._secret(self.config.password))
        )
        try:
            response = self.http.post(
                self.portal_url + LOGIN_PATH,
                data=json.dumps({"email": user, "password": password}),
                headers={"Content-Type": "application/json", "Accept": "application/json"},
                timeout=self.timeout,
            )
        except requests.RequestException as exc:
            raise FlareError(f"Flare unreachable ({self.portal_url}): {exc.__class__.__name__}") from exc
        if response.status_code in (401, 403):
            raise FlareError(f"Flare portal rejected the login for {self.config.username}")
        if not response.ok:
            raise FlareError(f"Flare login -> HTTP {response.status_code}")
        return self._token_from(response)

    @staticmethod
    def _token_from(response: requests.Response) -> str:
        try:
            payload = response.json()
        except ValueError as exc:
            text = response.text.strip()
            if text.startswith("eyJ"):
                return text
            raise FlareError("Flare login did not return JSON (is the Portal URL the API, not the /ui/ page?)") from exc
        for path in TOKEN_PATHS:
            value = _dig(payload, path)
            if isinstance(value, str) and value.strip():
                return value.strip().replace("Bearer ", "")
        raise FlareError("no token in the Flare login response")

    def _get(self, base: str, path: str, auth: str, portal_auth: bool = True) -> Any:
        for attempt in (0, 1):
            try:
                response = self.http.get(
                    base + path,
                    headers={"Content-Type": "application/json", "Authorization": auth},
                    timeout=self.timeout,
                )
            except requests.RequestException as exc:
                raise FlareError(f"Flare unreachable ({base}): {exc.__class__.__name__}") from exc
            if response.status_code == 401 and attempt == 0 and portal_auth and self.can_login():
                auth = self.auth_header(force_login=True)
                continue
            if response.status_code in (401, 403):
                raise FlareError(f"Flare denied {path.split('?', maxsplit=1)[0]} ({response.status_code})")
            if not response.ok:
                raise FlareError(f"Flare {path.split('?', maxsplit=1)[0]} -> HTTP {response.status_code}")
            try:
                return response.json()
            except ValueError:
                return response.text
        raise FlareError("Flare: authentication failed after re-login")

    # -- environments ---------------------------------------------------
    def environments(self) -> list[FlareEnvironment]:
        data = _unwrap(self._get(self.portal_url, ENVS_PATH, self.auth_header()))
        if isinstance(data, dict):
            data = next(
                (data[k] for k in ("environments", "items", "envs", "content") if isinstance(data.get(k), list)),
                [data],
            )
        if not isinstance(data, list):
            raise FlareError("unexpected environment listing from Flare (not a list)")
        envs = [self._environment_of(record) for record in data if isinstance(record, dict)]
        return sorted((env for env in envs if env.id), key=lambda env: env.name.lower())

    @staticmethod
    def _environment_of(record: dict) -> FlareEnvironment:
        env_id = str(_first(record, "id", "envId", "environmentId", "uuid") or "")
        return FlareEnvironment(
            id=env_id,
            name=str(_first(record, "name", "envName", "environmentName", "label", "title") or env_id),
            description=str(_first(record, "description", "desc") or ""),
            status=_first(record, "status", "state"),
            di_url=_di_url(record),
            namespace=str(_first(record, "namespace") or ""),
        )

    def environment(self, env_id: str) -> FlareEnvironment:
        for env in self.environments():
            if env_id in (env.id, env.name):
                return env
        raise FlareError(f"Flare environment [{env_id}] not found")

    # -- DIEnvService ---------------------------------------------------
    def di_candidates(self, env: FlareEnvironment) -> list[str]:
        """DIEnvService URLs to try: the configured override, <DI base>/<env>/DIEnvService, the portal's own."""
        overrides = self.config.diUrlMap or {}
        candidates = [overrides.get(env.id) or overrides.get(env.name) or ""]
        if self.di_base:
            candidates.append(f"{self.di_base}/{env_segment(env)}/DIEnvService")
        candidates.append(env.di_url)
        return list(dict.fromkeys(url.strip().rstrip("/") for url in candidates if url and url.strip()))

    def _di_get(self, env: FlareEnvironment, path: str) -> Any:
        di_auth = self._secret(self.config.diAuthHeader)
        urls = self.di_candidates(env)
        if not urls:
            raise FlareError("no DIEnvService URL: set DI Base URL or a DI URL override")
        errors = []
        for url in urls:
            try:
                return _unwrap(self._get(url, path, di_auth or self.auth_header(), portal_auth=not di_auth))
            except FlareError as exc:
                errors.append(f"{url}: {exc}")
                if not ("unreachable" in str(exc) or "HTTP 404" in str(exc)):
                    break
        raise FlareError(f"no reachable DIEnvService for {env.name}: {'; '.join(errors)}")

    def pipelines(self, env: FlareEnvironment) -> list[FlarePipeline]:
        """Latest deployed version of every pipeline of the environment."""
        items = self._di_get(env, LIST_PATH)
        if not isinstance(items, list):
            raise FlareError("unexpected pipeline listing from Flare (not a list)")
        latest: dict[str, dict] = {}
        for item in (i for i in items if isinstance(i, dict)):
            pipeline_id = str(item.get("id") or item.get("pipelineId") or "")
            if pipeline_id and (
                pipeline_id not in latest
                or _version_key(item.get("version")) > _version_key(latest[pipeline_id].get("version"))
            ):
                latest[pipeline_id] = item
        pipelines = [
            FlarePipeline(
                id=pipeline_id,
                name=str(item.get("name") or pipeline_id),
                version=str(item.get("version") if item.get("version") is not None else NO_DEPLOYED_VERSION),
                status=item.get("status"),
                description=str(item.get("description") or ""),
                created_by=item.get("createdBy"),
            )
            for pipeline_id, item in latest.items()
        ]
        return sorted(pipelines, key=lambda pipeline: pipeline.name.lower())

    def env_variables(self, env: FlareEnvironment) -> tuple[dict[str, str], list[str]]:
        """`${NAME}` -> value, and the names Flare gave no value.

        masterEnv names the environment's variables; some Flare builds list names only and
        keep the values as the portal environment's `parameters`, so those fill the gaps.
        """
        values, missing = parse_env_variables(self._di_get(env, MASTER_ENV_PATH))
        try:
            parameters = self._environment_parameters(env)
        except FlareError as exc:
            logger.warning(f"Flare environment [{env.name}] parameters unavailable, using masterEnv only: {exc}")
            parameters = {}
        values = {**parameters, **values}
        return values, [name for name in missing if name not in values]

    def _environment_parameters(self, env: FlareEnvironment) -> dict[str, str]:
        record = _unwrap(self._get(self.portal_url, ENV_PATH.format(id=quote(env.id, safe="")), self.auth_header()))
        parameters = record.get("parameters") if isinstance(record, dict) else None
        values, _ = parse_env_variables({"envVariables": parameters if isinstance(parameters, list) else []})
        return values

    def dsl(self, pipeline: FlarePipeline, env: FlareEnvironment) -> str:
        if pipeline.version.strip() in (NO_DEPLOYED_VERSION, ""):
            raise FlareError(f"{pipeline.name}: no deployed version")
        path = DSL_PATH.format(
            id=quote(pipeline.id, safe=""), envId=quote(env.id, safe=""), version=quote(pipeline.version, safe="")
        )
        payload = _unwrap(self._get(self.portal_url, path, self.auth_header()))
        text = payload if isinstance(payload, str) else None
        if isinstance(payload, dict):
            text = next((payload[k] for k in DSL_KEYS if isinstance(payload.get(k), str)), None)
        if not text or not text.strip():
            raise FlareError(f"no DSL text for pipeline {pipeline.name} v{pipeline.version}")
        return text if text.endswith("\n") else text + "\n"
