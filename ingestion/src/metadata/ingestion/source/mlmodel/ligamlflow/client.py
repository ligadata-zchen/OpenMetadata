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
Read-only MLflow REST client for MLflow 2.x and 3.x servers (no `mlflow` package).

Ported from ligameta-poc ligameta/aifabric/mlflow_client.py. The REST API (/api/2.0/mlflow) is
the same on both majors; MLflow 3 additions are used only where the server has them (404 means
absent). Registered models are searched without the prompt filter the mlflow 3.x library adds,
which an MLflow 2.x server matches no model for; MLflow 3 prompts are skipped here instead.
Under --static-prefix only the UI's ajax-api/2.0 exists: a route 404 falls back to it once.
"""

from __future__ import annotations

import json
from typing import TYPE_CHECKING, Any

import requests

from metadata.ingestion.source.liga_aifabric.http import verify_for

if TYPE_CHECKING:
    from collections.abc import Iterator

    from metadata.generated.schema.entity.services.connections.mlmodel.ligaMLflowConnection import (
        LigaMLflowConnection,
    )

API_PATHS = ("api/2.0", "ajax-api/2.0")
API_SUFFIX = "/api/2.0/mlflow"
PROMPT_TAG = "mlflow.prompt.is_prompt"
LOG_MODEL_HISTORY_TAG = "mlflow.log-model.history"
PAGE_SIZE = 1000
NOT_FOUND = "RESOURCE_DOES_NOT_EXIST"


class MlflowError(RuntimeError):
    def __init__(self, message: str, http_status: int = 502) -> None:
        super().__init__(message)
        self.http_status = http_status


def kv(items: list[dict] | None) -> dict[str, Any]:
    return {item["key"]: item.get("value") for item in items or []}


def logged_models(tags: dict[str, Any]) -> list[dict]:
    """Models a run logged, from the MLflow 2.x `mlflow.log-model.history` tag."""
    try:
        history = json.loads(tags.get(LOG_MODEL_HISTORY_TAG) or "[]")
    except ValueError:
        return []
    return history if isinstance(history, list) else []


def flat_run(run: dict) -> dict:
    """A run as one dict: info, params, metrics, tags, logged models, flavors, dataset inputs."""
    info, data, inputs = run.get("info") or {}, run.get("data") or {}, run.get("inputs") or {}
    tags = kv(data.get("tags"))
    models = logged_models(tags)
    datasets = [
        {
            "name": (d.get("dataset") or {}).get("name"),
            "source_type": (d.get("dataset") or {}).get("source_type"),
            "source": (d.get("dataset") or {}).get("source"),
            "digest": (d.get("dataset") or {}).get("digest"),
            "context": kv(d.get("tags")).get("mlflow.data.context"),
        }
        for d in inputs.get("dataset_inputs") or []
    ]
    return {
        "run_id": info.get("run_id"),
        "run_name": info.get("run_name") or tags.get("mlflow.runName"),
        "experiment_id": info.get("experiment_id"),
        "status": info.get("status"),
        "user": info.get("user_id") or tags.get("mlflow.user"),
        "start_time": info.get("start_time"),
        "end_time": info.get("end_time"),
        "artifact_uri": info.get("artifact_uri"),
        "params": kv(data.get("params")),
        "metrics": {m["key"]: m.get("value") for m in data.get("metrics") or []},
        "tags": {k: v for k, v in tags.items() if not k.startswith("mlflow.log-model")},
        "source": tags.get("mlflow.source.name"),
        "models": models,
        "flavors": sorted({f for m in models for f in (m.get("flavors") or {}) if f != "python_function"}),
        "datasets": datasets,
    }


class LigaMlflowClient:
    def __init__(self, config: LigaMLflowConnection, session: requests.Session | None = None) -> None:
        base = str(config.apiUrl).rstrip("/")
        self.base = base[: -len(API_SUFFIX)] if base.endswith(API_SUFFIX) else base
        self.timeout = config.timeout or 30
        self.http = session or requests.Session()
        self.http.verify = verify_for(config.verifySSL, config.sslConfig)
        self.headers: dict[str, str] = {}
        self.auth = None
        if config.token:
            self.headers["Authorization"] = f"Bearer {config.token.get_secret_value()}"
        elif config.username:
            self.auth = (config.username, config.password.get_secret_value() if config.password else "")
        self.api_path = API_PATHS[0]

    def _send(self, method: str, api_path: str, path: str, params: dict | None, body: dict | None):
        return self.http.request(
            method,
            f"{self.base}/{api_path}/mlflow/{path}",
            params=params,
            json=body,
            auth=self.auth,
            headers=self.headers,
            timeout=self.timeout,
        )

    def _call(self, method: str, path: str, params: dict | None = None, body: dict | None = None) -> dict:
        try:
            response = self._send(method, self.api_path, path, params, body)
            if response.status_code == 404 and NOT_FOUND not in response.text and self.api_path == API_PATHS[0]:
                fallback = self._send(method, API_PATHS[1], path, params, body)
                if fallback.status_code != 404 or NOT_FOUND in fallback.text:
                    self.api_path, response = API_PATHS[1], fallback
        except requests.RequestException as exc:
            raise MlflowError(f"MLflow {self.base} unreachable: {exc}") from exc
        if response.status_code == 401:
            raise MlflowError("MLflow rejected the login; check the Username and Password, or the Token", 401)
        if response.status_code == 404 and NOT_FOUND not in response.text:
            raise MlflowError(f"MLflow API not found at {self.base}/{self.api_path}/mlflow/{path}", 404)
        if not response.ok:
            raise MlflowError(f"MLflow {path} -> HTTP {response.status_code}", response.status_code)
        return response.json() if response.text else {}

    def _pages(self, method: str, path: str, key: str, payload: dict, limit: int) -> Iterator[dict]:
        token, count = None, 0
        while True:
            page = {**payload, **({"page_token": token} if token else {})}
            data = self._call(
                method, path, params=page if method == "GET" else None, body=page if method != "GET" else None
            )
            for item in data.get(key) or []:
                yield item
                count += 1
                if count >= limit:
                    return
            token = data.get("next_page_token")
            if not token:
                return

    def version(self) -> str:
        try:
            response = self.http.get(f"{self.base}/version", auth=self.auth, headers=self.headers, timeout=self.timeout)
        except requests.RequestException as exc:
            raise MlflowError(f"MLflow {self.base} unreachable: {exc}") from exc
        return response.text.strip() if response.ok else ""

    def experiments(self, limit: int = 10000) -> list[dict]:
        payload = {"max_results": min(limit, PAGE_SIZE), "view_type": "ACTIVE_ONLY"}
        return list(self._pages("POST", "experiments/search", "experiments", payload, limit))

    def runs(self, experiment_id: str, limit: int) -> list[dict]:
        payload = {
            "experiment_ids": [experiment_id],
            "max_results": min(limit, PAGE_SIZE),
            "order_by": ["attributes.start_time DESC"],
            "run_view_type": "ACTIVE_ONLY",
        }
        return [flat_run(run) for run in self._pages("POST", "runs/search", "runs", payload, limit)]

    def run(self, run_id: str) -> dict:
        return flat_run(self._call("GET", "runs/get", params={"run_id": run_id}).get("run") or {})

    def registered_models(self, limit: int = 10000) -> list[dict]:
        models = self._pages("GET", "registered-models/search", "registered_models", {"max_results": PAGE_SIZE}, limit)
        return [m for m in models if str(kv(m.get("tags")).get(PROMPT_TAG, "")).lower() != "true"]

    def model_versions(self, name: str, limit: int = 10000) -> list[dict]:
        escaped = name.replace("'", "\\'")
        payload = {"filter": f"name='{escaped}'", "max_results": PAGE_SIZE}
        return list(self._pages("GET", "model-versions/search", "model_versions", payload, limit))

    def logged_model(self, model_id: str) -> dict | None:
        """An MLflow 3 LoggedModel; None on an MLflow 2.x server."""
        try:
            return self._call("GET", f"logged-models/{model_id}").get("model")
        except MlflowError as exc:
            if exc.http_status == 404:
                return None
            raise
