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
Data references of MLflow runs -> OpenMetadata tables and containers.

Ported from ligameta-poc ligameta/aifabric/datasets.py. Sources, most reliable first:
  1. MLflow dataset inputs (mlflow.log_input): source_type + source JSON (table_name / uri / path)
  2. run tags aifabric.inputs / aifabric.outputs = "hive:db.table, hbase:ns:table, hdfs:/path, om:<fqn>"
Resolution is exact: om:<fqn> by name; hive / hbase names accepted only when exactly one entity's
FQN ends with them. Nothing is guessed; unresolved references are returned as such.
"""

from __future__ import annotations

import json
import re
import traceback
from collections import OrderedDict
from dataclasses import dataclass
from typing import TYPE_CHECKING

from metadata.generated.schema.entity.data.container import Container
from metadata.generated.schema.entity.data.table import Table
from metadata.ingestion.ometa.utils import model_str
from metadata.utils.logger import ingestion_logger

if TYPE_CHECKING:
    from metadata.ingestion.ometa.ometa_api import OpenMetadata

logger = ingestion_logger()

TAG_IN, TAG_OUT = "aifabric.inputs", "aifabric.outputs"
# MLflow dataset sources that describe data built in the notebook, not stored data
IN_MEMORY = {"code", "numpy", "pandas"}
TABLE_SOURCE_TYPES = {"delta_table", "spark_table", "hive"}
RESOLVER_CACHE_SIZE = 512


@dataclass(frozen=True)
class DataRef:
    kind: str  # hive | hbase | hdfs | om | unknown
    name: str
    raw: str
    via: str = ""


@dataclass(frozen=True)
class Resolved:
    entity_type: str  # table | container
    fqn: str


def parse_ref(text: str, via: str = "") -> DataRef | None:
    value = (text or "").strip()
    if not value:
        return None
    match = re.match(r"^(hive|hbase|hdfs|om|table|path|s3|file):(.+)$", value, re.I)
    if match:
        kind = match.group(1).lower()
        kind = {"table": "hive", "path": "hdfs", "file": "hdfs", "s3": "hdfs"}.get(kind, kind)
        return DataRef(kind, match.group(2).strip(), value, via)
    if value.startswith("/") or "://" in value:
        return DataRef("hdfs", value, value, via)
    if re.match(r"^[\w$]+\.[\w$]+$", value):
        return DataRef("hive", value, value, via)
    return DataRef("unknown", value, value, via)


def refs_from_run(run: dict) -> tuple[list[DataRef], list[DataRef]]:
    """Inputs and outputs of a flattened run (`client.flat_run`)."""
    inputs: list[DataRef] = []
    outputs: list[DataRef] = []
    for dataset in run.get("datasets") or []:
        source_type = (dataset.get("source_type") or "").lower()
        if source_type in IN_MEMORY:
            continue
        source = dataset.get("source") or ""
        try:
            spec = json.loads(source) if source.strip().startswith("{") else {"uri": source}
        except ValueError:
            spec = {"uri": source}
        name = spec.get("table_name") or spec.get("table") or spec.get("uri") or spec.get("path") or dataset.get("name")
        ref = parse_ref(
            f"hive:{name}" if source_type in TABLE_SOURCE_TYPES else name,
            f"dataset input ({dataset.get('source_type')}, context {dataset.get('context') or '-'})",
        )
        if ref:
            inputs.append(ref)
    for key, bucket in ((TAG_IN, inputs), (TAG_OUT, outputs)):
        for part in ((run.get("tags") or {}).get(key) or "").split(","):
            ref = parse_ref(part, f"tag {key}")
            if ref:
                bucket.append(ref)
    return inputs, outputs


class Resolver:
    """DataRef -> table / container in OpenMetadata (read-only, bounded cache of hits and misses)."""

    def __init__(self, metadata: OpenMetadata) -> None:
        self.metadata = metadata
        self._cache: OrderedDict[str, Resolved | None] = OrderedDict()

    def _unique_suffix(self, name: str) -> str | None:
        found = self.metadata.search_in_any_service(
            entity_type=Table, fqn_search_string=name, fetch_multiple_entities=True
        )
        fqns = {model_str(entity.fullyQualifiedName) for entity in found or []}
        exact = [f for f in fqns if f.lower().endswith("." + name.lower())]
        return exact[0] if len(exact) == 1 else None

    def _resolve(self, ref: DataRef) -> Resolved | None:
        if ref.kind == "om":
            for entity_class, entity_type in ((Table, "table"), (Container, "container")):
                if self.metadata.get_by_name(entity=entity_class, fqn=ref.name):
                    return Resolved(entity_type, ref.name)
            return None
        if ref.kind == "hive":
            fqn = self._unique_suffix(ref.name)
            return Resolved("table", fqn) if fqn else None
        if ref.kind == "hbase":
            fqn = self._unique_suffix(ref.name.rpartition(":")[2])
            return Resolved("table", fqn) if fqn else None
        return None  # hdfs paths and unknown names are never guessed

    def resolve(self, ref: DataRef) -> Resolved | None:
        if ref.raw in self._cache:
            self._cache.move_to_end(ref.raw)
            return self._cache[ref.raw]
        try:
            resolved = self._resolve(ref)
        except Exception as exc:
            logger.debug(traceback.format_exc())
            logger.debug(f"Could not resolve {ref.raw}: {exc}")
            resolved = None
        self._cache[ref.raw] = resolved
        if len(self._cache) > RESOLVER_CACHE_SIZE:
            self._cache.popitem(last=False)
        return resolved
