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
MLflow objects -> OpenMetadata requests. Pure functions over already-fetched data.

Ported from ligameta-poc ligameta/aifabric/lineage.py (models and experiments blocks).
"""

from __future__ import annotations

import ast
import json
import re
from typing import Any

from metadata.generated.schema.api.data.createMlModel import CreateMlModelRequest
from metadata.generated.schema.api.data.createPipeline import CreatePipelineRequest
from metadata.generated.schema.entity.data.mlmodel import FeatureType, MlFeature, MlHyperParameter, MlStore
from metadata.generated.schema.entity.data.pipeline import (
    DatasetGeneration,
    DatasetUsage,
    ExecutionError,
    PipelineStatus,
    StatusType,
    Task,
)
from metadata.ingestion.source.pipeline.liga_common.om_mapper import LIGA_SOURCE

STATUS = {
    "FINISHED": StatusType.Successful,
    "FAILED": StatusType.Failed,
    "KILLED": StatusType.Failed,
    "RUNNING": StatusType.Pending,
    "SCHEDULED": StatusType.Pending,
}
IMAGE_TAGS = ("aifabric.image", "JUPYTER_IMAGE_SPEC", "jupyter.image", "mlflow.docker.image")
SIGNATURE_STRING_TYPE = "string"
MAX_VERSION_ROWS, MAX_METRICS, MAX_HYPER_PARAMS = 30, 12, 50
MAX_RUN_PARAMS, MAX_RUN_METRICS, MAX_VALUE = 60, 40, 256
UNSAFE_NAME = re.compile(r"[^\w.\-() ]+")


def safe_name(name: str) -> str:
    """An entity name: no FQN separators or characters OpenMetadata rejects."""
    return UNSAFE_NAME.sub("_", name.strip().strip("/").replace(".", "_")) or "unnamed"


def primary_version(versions: list[dict]) -> dict:
    """The version that represents a model: Production, else Staging, else the newest."""
    for stage in ("Production", "Staging"):
        hits = [v for v in versions if v.get("current_stage") == stage]
        if hits:
            return max(hits, key=lambda v: int(v.get("version") or 0))
    return max(versions, key=lambda v: int(v.get("version") or 0)) if versions else {}


def algorithm(run: dict) -> str:
    tags = run.get("tags") or {}
    if tags.get("estimator_class"):
        return str(tags["estimator_class"]).split(".")[-1]
    if run.get("flavors"):
        return run["flavors"][0]
    return str(tags.get("estimator_name") or "unknown")


def _signature_inputs(raw: Any) -> list[dict]:
    """Signatures are JSON, but runs written by older clients hold a Python repr."""
    if isinstance(raw, list):
        return raw
    try:
        return json.loads(raw)
    except (TypeError, ValueError):
        try:
            value = ast.literal_eval(raw)
        except (ValueError, SyntaxError):
            return []
        return value if isinstance(value, list) else []


def features(run: dict, logged_model: dict | None = None) -> list[MlFeature] | None:
    """Signature inputs: from the MLflow 2.x log-model history of the run, else an MLflow 3 LoggedModel."""
    raw = next(
        (
            m.get("signature", {}).get("inputs")
            for m in run.get("models") or []
            if (m.get("signature") or {}).get("inputs")
        ),
        None,
    )
    if raw is None and logged_model:
        raw = ((logged_model.get("info") or {}).get("signature") or {}).get("inputs")
    columns = _signature_inputs(raw) if raw else []
    found = [
        MlFeature(
            name=column["name"],
            dataType=FeatureType.categorical if column.get("type") == SIGNATURE_STRING_TYPE else FeatureType.numerical,
        )
        for column in columns
        if isinstance(column, dict) and column.get("name")
    ]
    return found or None


def hyper_params(run: dict) -> list[MlHyperParameter] | None:
    params = list((run.get("params") or {}).items())[:MAX_HYPER_PARAMS]
    return [MlHyperParameter(name=k, value=str(v)[:MAX_VALUE]) for k, v in params] or None


def ml_store(version: dict) -> MlStore | None:
    return MlStore(storage=version["source"]) if version.get("source") else None


def _metric(value: Any) -> str:
    return f"{value:.4g}" if isinstance(value, (int, float)) else str(value)


def model_request(
    model: dict, versions: list[dict], run: dict, service: str, ui_url: str, liga_source: str, logged_model=None
) -> CreateMlModelRequest:
    newest_first = sorted(versions, key=lambda v: int(v.get("version") or 0), reverse=True)
    representative = primary_version(versions)
    rows = "\n".join(
        f"| {v.get('version')} | {v.get('current_stage') or '-'} | {v.get('status') or '-'} | "
        f"`{(v.get('run_id') or '')[:12]}` | {', '.join(v.get('aliases') or []) or '-'} |"
        for v in newest_first[:MAX_VERSION_ROWS]
    )
    metrics = list((run.get("metrics") or {}).items())[:MAX_METRICS]
    description = "\n\n".join(
        part
        for part in (
            model.get("description") or f"MLflow registered model `{model['name']}`.",
            ("| version | stage | status | source run | aliases |\n|---|---|---|---|---|\n" + rows) if rows else "",
            f"**Representative version:** v{representative.get('version')} ({representative.get('current_stage') or 'no stage'})"
            if representative
            else "",
            ("**Metrics (that version's run):** " + ", ".join(f"{k}={_metric(v)}" for k, v in metrics))
            if metrics
            else "",
        )
        if part
    )
    return CreateMlModelRequest(
        name=safe_name(model["name"]),
        displayName=model["name"],
        description=description,
        algorithm=algorithm(run),
        mlHyperParameters=hyper_params(run),
        mlFeatures=features(run, logged_model),
        mlStore=ml_store(representative),
        service=service,
        sourceUrl=f"{ui_url}/#/models/{model['name']}" if ui_url else None,
        extension={LIGA_SOURCE: liga_source},
    )


def experiment_request(
    experiment: dict, runs: list[dict], service: str, ui_url: str, liga_source: str
) -> CreatePipelineRequest:
    users = sorted({r["user"] for r in runs if r.get("user")})
    finished = sum(1 for r in runs if r.get("status") == "FINISHED")
    description = "\n\n".join(
        part
        for part in (
            f"MLflow experiment `{experiment['name']}` (id {experiment['experiment_id']}).",
            f"**Recent runs:** {len(runs)} ({finished} finished)"
            + (f" · **Users:** {', '.join(users)}" if users else ""),
            f"**Artifact location:** `{experiment['artifact_location']}`"
            if experiment.get("artifact_location")
            else "",
        )
        if part
    )
    return CreatePipelineRequest(
        name=experiment_name(experiment),
        displayName=experiment["name"],
        description=description,
        service=service,
        tasks=[Task(name="run", displayName="MLflow run", taskType="mlflow-run")],
        sourceUrl=f"{ui_url}/#/experiments/{experiment['experiment_id']}" if ui_url else None,
        extension={LIGA_SOURCE: liga_source},
    )


def experiment_name(experiment: dict) -> str:
    return safe_name(experiment["name"] or f"experiment-{experiment['experiment_id']}")


def run_status(run: dict, inputs: list[str], outputs: list[str]) -> PipelineStatus:
    params: dict[str, Any] = {
        k: str(v)[:MAX_VALUE] for k, v in list((run.get("params") or {}).items())[:MAX_RUN_PARAMS]
    }
    params.update({f"metric:{k}": v for k, v in list((run.get("metrics") or {}).items())[:MAX_RUN_METRICS]})
    params.update({k: run.get(k) for k in ("run_name", "user", "source") if run.get(k)})
    error = None
    if run.get("status") in ("FAILED", "KILLED"):
        note = ((run.get("tags") or {}).get("mlflow.note.content") or "")[:500]
        error = ExecutionError(errorType=run["status"], errorMessage=note or None)
    started = int(run.get("start_time") or 0)
    return PipelineStatus(
        timestamp=started,
        startTime=started or None,
        endTime=int(run["end_time"]) if run.get("end_time") else None,
        executionStatus=STATUS.get(run.get("status") or "", StatusType.Pending),
        executionId=run["run_id"],
        parameters=params or None,
        inputs=[DatasetUsage(datasetFQN=fqn) for fqn in inputs] or None,
        outputs=[DatasetGeneration(datasetFQN=fqn) for fqn in outputs] or None,
        error=error,
    )


def run_images(run: dict) -> set[str]:
    tags = run.get("tags") or {}
    return {str(tags[k]) for k in IMAGE_TAGS if tags.get(k)}
