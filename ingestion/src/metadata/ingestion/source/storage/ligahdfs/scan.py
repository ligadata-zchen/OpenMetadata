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
Finding datasets under the configured HDFS folders.

A folder that holds data files is a dataset; a folder whose sub-folders are all `key=value` is a
partitioned dataset (its partitions are not separate datasets). Any other folder is walked into,
down to the configured depth. Hidden, temporary and marker entries (`.`, `_`, `$`) are skipped.
"""

from __future__ import annotations

import posixpath
from dataclasses import dataclass, field
from typing import TYPE_CHECKING

from metadata.ingestion.source.liga_hadoop import formats
from metadata.ingestion.source.liga_hadoop.webhdfs import HdfsError, normalize
from metadata.utils.logger import ingestion_logger

if TYPE_CHECKING:
    from collections.abc import Callable, Iterator

    from metadata.ingestion.source.liga_hadoop.formats import FileColumn
    from metadata.ingestion.source.liga_hadoop.webhdfs import FileStatus, WebHdfsClient

logger = ingestion_logger()

DEFAULT_ROOT = "/user/ldprod/"
DEFAULT_MAX_DEPTH = 3
MAX_DATASETS_PER_ROOT = 5000


@dataclass
class Dataset:
    path: str
    root: str
    kind: formats.FolderKind
    file_format: str | None = None
    sample_file: FileStatus | None = None
    columns: list[FileColumn] = field(default_factory=list)

    @property
    def folders(self) -> list[str]:
        """Folders between the root and the dataset, root excluded, dataset excluded."""
        relative = posixpath.relpath(self.path, self.root).split("/")
        return [posixpath.join(self.root, *relative[:i]) for i in range(1, len(relative))]


@dataclass
class ScanResult:
    datasets: list[Dataset] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)
    truncated: bool = False

    @property
    def complete(self) -> bool:
        """Whether every folder could be listed: only then may missing containers be deleted."""
        return not self.errors and not self.truncated


def _children(entries: list[FileStatus]) -> list[FileStatus]:
    return [e for e in entries if e.is_dir and not e.hidden and not formats.MARKERS.match(e.name)]


def walk(
    client: WebHdfsClient,
    root: str,
    max_depth: int = DEFAULT_MAX_DEPTH,
    excluded: Callable[[str], bool] = lambda _path: False,
) -> ScanResult:
    """Datasets under `root` (the root itself may be one), breadth-first, at most MAX_DATASETS_PER_ROOT."""
    result = ScanResult()
    base = normalize(root)
    queue = [(base, 0)]
    while queue and not result.truncated:
        path, depth = queue.pop(0)
        try:
            entries = client.list_status(path)
        except HdfsError as exc:
            result.errors.append(f"{path}: {exc}")
            continue
        kind = formats.classify(entries)
        if kind.is_dataset:
            if not excluded(path):
                result.datasets.append(Dataset(path=path, root=base, kind=kind))
            result.truncated = len(result.datasets) >= MAX_DATASETS_PER_ROOT
        elif depth < max_depth:
            queue.extend((child.path, depth + 1) for child in _children(entries))
    return result


def describe(client: WebHdfsClient, dataset: Dataset) -> Dataset:
    """Format and columns of a dataset from its first data file (Parquet / ORC footers only)."""
    sample = formats.first_data_file(client, dataset.path)
    if sample is not None:
        dataset.sample_file = sample
        dataset.file_format = formats.file_format(client, sample)
        dataset.columns = formats.file_schema(client, sample, dataset.file_format)
    return dataset


def iter_datasets(client: WebHdfsClient, roots: list[str], max_depth: int = 1) -> Iterator[Dataset]:
    for root in roots:
        yield from walk(client, root, max_depth).datasets


def first_dataset(client: WebHdfsClient, roots: list[str]) -> Dataset | None:
    """The first dataset near the roots, described (test connection: proves a schema can be read)."""
    dataset = next(iter_datasets(client, roots), None)
    return describe(client, dataset) if dataset else None
