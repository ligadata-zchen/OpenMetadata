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
AI Fabric notebook helpers, copied into the JupyterHub singleuser images (/opt/aifabric, loaded in
every kernel by ipython_config.py). Ported from ligameta-poc ligameta/aifabric/notebook; nothing
in the ingestion framework imports this module.

Automatic (no notebook change): every MLflow run started in the server, autolog runs included, is
tagged with
    aifabric.image                    the notebook image (JUPYTER_IMAGE_SPEC): environment -> experiment lineage
    aifabric.user / aifabric.server   JupyterHub user and named server

Data lineage (one call per run):
    import aifabric_lineage as al
    with mlflow.start_run():
        al.log_inputs("hive:flare4.subscribers", "hbase:ns:events")
        al.log_outputs("hive:flare4.churn_scores")
References: hive:<db>.<table> | hbase:<namespace>:<table> | hdfs:/path | om:<openmetadata fqn>
Liga-MLflow turns these tags into lineage edges in OpenMetadata.
"""

from __future__ import annotations

import os
import re
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Iterable

TAG_IN, TAG_OUT, TAG_IMAGE = "aifabric.inputs", "aifabric.outputs", "aifabric.image"
_REF = re.compile(r"^(hive:[\w$]+\.[\w$]+|hbase:[\w$.-]+:[\w$.-]+|hdfs:/\S*|s3:\S+|om:\S+)$", re.I)


def normalize(refs: Iterable[str] | str) -> list[str]:
    """Validate references; 'db.table' is read as hive:db.table. Raises ValueError for anything else."""
    normalized = []
    for ref in [refs] if isinstance(refs, str) else refs:
        for part in str(ref).split(","):
            value = part.strip()
            if not value:
                continue
            if re.match(r"^[\w$]+\.[\w$]+$", value):
                value = f"hive:{value}"
            elif value.startswith("/"):
                value = f"hdfs:{value}"
            if not _REF.match(value):
                raise ValueError(
                    f"aifabric reference {part!r}: use hive:<db>.<table>, hbase:<ns>:<table>, hdfs:/path or om:<fqn>"
                )
            normalized.append(value)
    return normalized


def context_tags() -> dict[str, str]:
    """Tags describing where the run happens (the JupyterHub server environment)."""
    tags = {}
    image = os.environ.get("JUPYTER_IMAGE_SPEC") or os.environ.get("JUPYTER_IMAGE")
    if image:
        tags[TAG_IMAGE] = image
    if os.environ.get("JUPYTERHUB_USER"):
        tags["aifabric.user"] = os.environ["JUPYTERHUB_USER"]
    if os.environ.get("JUPYTERHUB_SERVER_NAME") is not None:
        tags["aifabric.server"] = os.environ.get("JUPYTERHUB_SERVER_NAME") or "(default)"
    return tags


def _append(key: str, refs: list[str]) -> str:
    import mlflow

    run = mlflow.active_run()
    if run is None:
        raise RuntimeError("no active MLflow run: call inside `with mlflow.start_run():`")
    current = mlflow.get_run(run.info.run_id).data.tags.get(key, "")
    value = ",".join(dict.fromkeys([x for x in current.split(",") if x] + refs))
    mlflow.set_tag(key, value)
    return value


def log_inputs(*refs: str) -> str:
    """Declare the data this run reads (appends to tag aifabric.inputs)."""
    return _append(TAG_IN, normalize(refs))


def log_outputs(*refs: str) -> str:
    """Declare the data this run writes (appends to tag aifabric.outputs)."""
    return _append(TAG_OUT, normalize(refs))


def install() -> bool:
    """Register a run-context provider so every MLflow run gets context_tags(). Safe to call twice."""
    try:
        from mlflow.tracking.context.abstract_context import RunContextProvider
        from mlflow.tracking.context.registry import (
            _run_context_provider_registry as registry,
        )
    except Exception:  # mlflow missing or a different version: log_inputs / log_outputs still work
        return False

    class AIFabricContext(RunContextProvider):
        def in_context(self):
            return bool(context_tags())

        def tags(self):
            return context_tags()

    if not any(type(p).__name__ == "AIFabricContext" for p in getattr(registry, "_registry", [])):
        registry.register(AIFabricContext)
    return True
