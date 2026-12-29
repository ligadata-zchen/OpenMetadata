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
The Liga-HDFS folder picker: list one HDFS folder (with which sub-folders are datasets) and preview
a dataset (format, columns, first rows). Runs on the ingestion runner with the form's connection and
the runner's Kerberos ticket. Nothing is stored; preview rows go back to the form only.
"""

from __future__ import annotations

import posixpath
from typing import TYPE_CHECKING

from metadata.generated.schema.entity.automations.ligaSourceBrowseRequest import BrowseAction
from metadata.generated.schema.entity.automations.response.ligaSourceBrowseResponse import (
    BrowseItem,
    Kind,
    LigaSourceBrowseResponse,
)
from metadata.ingestion.source.liga_hadoop import formats
from metadata.ingestion.source.liga_hadoop.ambari import AmbariError
from metadata.ingestion.source.liga_hadoop.kerberos import KerberosError
from metadata.ingestion.source.liga_hadoop.webhdfs import HdfsError, normalize
from metadata.ingestion.source.storage.ligahdfs.connection import connect
from metadata.ingestion.source.storage.ligahdfs.scan import DEFAULT_ROOT, Dataset, describe

if TYPE_CHECKING:
    from metadata.generated.schema.entity.automations.ligaSourceBrowseRequest import LigaSourceBrowseRequest
    from metadata.ingestion.source.liga_hadoop.access import HdfsAccess
    from metadata.ingestion.source.liga_hadoop.webhdfs import FileStatus, WebHdfsClient

LIST_LIMIT = 500
CLASSIFY_LIMIT = 100  # sub-folders listed to tell datasets from folders; the rest show as folders
PREVIEW_ROWS = 10
MAX_ROW_GROUP_BYTES = 16 * 1024 * 1024
MAX_CELL = 80
TEXT_PREVIEW_BYTES = 64 * 1024


def _describe_kind(kind: formats.FolderKind) -> str:
    keys = f", partitioned by {', '.join(kind.partition_keys)}" if kind.partition_keys else ""
    return f"dataset{keys}"


def _item(client: WebHdfsClient, entry: FileStatus, classify: bool) -> BrowseItem:
    if not entry.is_dir:
        return BrowseItem(
            id=entry.path, name=entry.name, kind=Kind.file, path=entry.path, description=f"{entry.length} bytes"
        )
    kind = formats.classify(client.list_status(entry.path)) if classify else formats.FolderKind("folder")
    return BrowseItem(
        id=entry.path,
        name=entry.name,
        kind=Kind.dataset if kind.is_dataset else Kind.folder,
        path=entry.path,
        partitionKeys=kind.partition_keys or None,
        description=_describe_kind(kind) if kind.is_dataset else None,
    )


def list_folder(access: HdfsAccess, path: str) -> tuple[list[BrowseItem], bool]:
    folder = normalize(path or (access.roots[0] if access.roots else DEFAULT_ROOT))
    entries = [e for e in access.client.list_status(folder) if not e.hidden and not formats.MARKERS.match(e.name)]
    shown = entries[:LIST_LIMIT]
    directories = 0
    items = []
    for entry in shown:
        directories += entry.is_dir
        items.append(_item(access.client, entry, classify=directories <= CLASSIFY_LIMIT))
    return items, len(entries) > LIST_LIMIT


def _cell(value) -> str:
    text = "" if value is None else str(value)
    return text if len(text) <= MAX_CELL else text[: MAX_CELL - 1] + "…"


def _columnar_rows(client: WebHdfsClient, dataset: Dataset) -> list[str]:
    import pyarrow.parquet as pq
    from pyarrow import orc

    sample = dataset.sample_file
    handle = formats.HdfsFile(client, sample.path, sample.length)
    if dataset.file_format == "parquet":
        parquet = pq.ParquetFile(handle)
        if parquet.num_row_groups == 0:
            return []
        if parquet.metadata.row_group(0).total_byte_size > MAX_ROW_GROUP_BYTES:
            return ["(rows not shown: the first row group is too large to read for a preview)"]
        table = parquet.read_row_group(0).slice(0, PREVIEW_ROWS)
    else:
        table = orc.ORCFile(handle).read_stripe(0).slice(0, PREVIEW_ROWS)
    return ["\t".join(_cell(v) for v in row.values()) for row in table.to_pylist()]


def _text_rows(client: WebHdfsClient, dataset: Dataset) -> list[str]:
    head = client.read(dataset.sample_file.path, 0, min(dataset.sample_file.length, TEXT_PREVIEW_BYTES))
    return head.decode("utf-8", errors="replace").splitlines()[:PREVIEW_ROWS]


def _rows(client: WebHdfsClient, dataset: Dataset) -> list[str]:
    if dataset.file_format in formats.SCHEMA_FORMATS:
        return _columnar_rows(client, dataset)
    return _text_rows(client, dataset) if dataset.file_format == "text" else []


def preview(access: HdfsAccess, path: str) -> str:
    if not path:
        raise HdfsError("Pick a dataset to preview", 400)
    target = normalize(path)
    status = access.client.file_status(target)
    kind = formats.classify(access.client.list_status(target)) if status.is_dir else formats.FolderKind("dataset")
    dataset = Dataset(path=target, root=posixpath.dirname(target), kind=kind)
    if status.is_dir:
        describe(access.client, dataset)
    else:
        dataset.sample_file = status
        dataset.file_format = formats.file_format(access.client, status)
        dataset.columns = formats.file_schema(access.client, status, dataset.file_format)
    if dataset.sample_file is None:
        return f"{target}\n\nNo data file found."
    rows = _rows(access.client, dataset)
    partitions = f", partitioned by {', '.join(kind.partition_keys)}" if kind.partition_keys else ""
    text = [
        f"{target} — {dataset.file_format}{partitions}",
        f"Sample file: {dataset.sample_file.name} ({dataset.sample_file.length} bytes)",
        "",
    ]
    if dataset.columns:
        text += [
            f"Columns ({len(dataset.columns)}):",
            *(f"  {c.name}  {c.data_type.value}" for c in dataset.columns),
            "",
        ]
    if rows:
        text += [f"First rows ({len(rows)}):"]
        text += ["\t".join(c.name for c in dataset.columns)] if dataset.columns else []
        text += rows
    else:
        text.append("(no rows shown)")
    return "\n".join(text)


def browse(request: LigaSourceBrowseRequest) -> LigaSourceBrowseResponse:
    try:
        access = connect(request.connection.config)
        if request.action == BrowseAction.PREVIEW:
            return LigaSourceBrowseResponse(items=[], content=preview(access, request.path or ""))
        if request.action == BrowseAction.LIST_FOLDER:
            items, truncated = list_folder(access, request.path or "")
            return LigaSourceBrowseResponse(items=items, truncated=truncated)
        return LigaSourceBrowseResponse(items=[], error=f"{request.action.value} is not available for Liga-HDFS")
    except (HdfsError, KerberosError, AmbariError) as exc:
        return LigaSourceBrowseResponse(items=[], error=str(exc))
