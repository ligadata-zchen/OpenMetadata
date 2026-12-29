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
HDFS folders and datasets -> container requests. Pure functions.

Containers mirror the folder tree, but only along the way to a dataset: a root folder container,
the folders between it and each dataset, and the dataset. Names are folder names (a root is named
by its whole path, `/user/ldprod` -> `user_ldprod`); the display name is the path.
"""

from __future__ import annotations

import posixpath
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any

from metadata.generated.schema.api.data.createContainer import CreateContainerRequest
from metadata.generated.schema.entity.data.container import ContainerDataModel, FileFormat
from metadata.generated.schema.entity.data.table import Column, DataType
from metadata.ingestion.source.pipeline.liga_common.om_mapper import LIGA_SOURCE, LOCATION_ID, LOCATION_PATH
from metadata.ingestion.source.pipeline.ligadi.engine.location_identity import fnv1a_64

if TYPE_CHECKING:
    from metadata.generated.schema.type.entityReference import EntityReference
    from metadata.ingestion.source.liga_hadoop.webhdfs import ContentSummary
    from metadata.ingestion.source.storage.ligahdfs.scan import Dataset

FORMATS = {"parquet": FileFormat.parquet, "avro": FileFormat.avro, "gzip": FileFormat.gz}
TEXT_EXTENSIONS = {"csv": FileFormat.csv, "tsv": FileFormat.tsv, "json": FileFormat.json}
PARTITION_KEY_DESCRIPTION = "Partition key (key=value folders)."


@dataclass
class ContainerDetails:
    """One container to create; `container_fqn` lets the storage base attach tags."""

    path: str
    name: str
    display_name: str
    parent: EntityReference | None
    container_fqn: str
    dataset: Dataset | None = None
    summary: ContentSummary | None = None


def root_name(path: str) -> str:
    return path.strip("/").replace("/", "_") or "root"


def location_id(path: str) -> int:
    """The Liga `locationId` of an HDFS folder: FNV-1a 64-bit of `hdfs::<path>`, as Liga-DI keys a path."""
    return fnv1a_64(f"hdfs::{path.rstrip('/')}")


def file_formats(dataset: Dataset) -> list[FileFormat] | None:
    fmt = FORMATS.get(dataset.file_format or "")
    if fmt is None and dataset.file_format == "text" and dataset.sample_file:
        fmt = TEXT_EXTENSIONS.get(posixpath.splitext(dataset.sample_file.name)[1].lstrip(".").lower())
    return [fmt] if fmt else None


def data_model(dataset: Dataset) -> ContainerDataModel | None:
    columns = [Column(name=c.name, dataType=c.data_type, dataTypeDisplay=c.arrow_type) for c in dataset.columns]
    known = {c.name for c in dataset.columns}
    columns += [
        Column(name=key, dataType=DataType.STRING, description=PARTITION_KEY_DESCRIPTION)
        for key in dataset.kind.partition_keys
        if key not in known
    ]
    partitioned = bool(dataset.kind.partition_keys)
    return ContainerDataModel(isPartitioned=partitioned, columns=columns) if columns else None


def container_request(
    details: ContainerDetails, service: str, filesystem: str, namenode_ui: str, liga_source: str
) -> CreateContainerRequest:
    dataset = details.dataset
    extension: dict[str, Any] = {
        LOCATION_ID: location_id(details.path),
        LOCATION_PATH: details.path,
        LIGA_SOURCE: liga_source,
    }
    return CreateContainerRequest(
        name=details.name,
        displayName=details.display_name,
        service=service,
        parent=details.parent,
        prefix=details.path,
        fullPath=f"{filesystem}{details.path}",
        sourceUrl=f"{namenode_ui}/explorer.html#{details.path}",
        dataModel=data_model(dataset) if dataset else None,
        fileFormats=file_formats(dataset) if dataset else None,
        size=float(details.summary.length) if details.summary else None,
        numberOfObjects=float(details.summary.file_count) if details.summary else None,
        extension=extension,
    )
