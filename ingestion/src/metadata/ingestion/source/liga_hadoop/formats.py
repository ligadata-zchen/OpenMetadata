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
HDFS data files: format from magic bytes, schema from the Parquet / ORC footer, partition values from
`key=value` folders, and what a folder holds. Ported from ligameta-poc ldp/catoldp/preview.py.

The format is never taken from the file name: LDP writes Parquet as `.dat`. Footers are read with
random access over WebHDFS, so a schema costs a few small reads however large the file is.
"""

from __future__ import annotations

import io
import posixpath
import re
from dataclasses import dataclass, field
from typing import TYPE_CHECKING

from metadata.generated.schema.entity.data.table import DataType

if TYPE_CHECKING:
    from metadata.ingestion.source.liga_hadoop.webhdfs import FileStatus, WebHdfsClient

HEAD_BYTES = 4096
PARTITION = re.compile(r"^([^=/]+)=(.*)$")
MARKERS = re.compile(r"^(_SUCCESS|_temporary|_committed_.*|_started_.*|_metadata|_common_metadata)$")
TEXT_RATIO = 0.95
TAR_MAGIC, TAR_MAGIC_OFFSET = b"ustar", 257
SCHEMA_FORMATS = ("parquet", "orc")


@dataclass(frozen=True)
class FileColumn:
    name: str
    data_type: DataType
    arrow_type: str


@dataclass
class FolderKind:
    """`dataset` (data files), `partitioned` (only key=value folders), or `folder`."""

    kind: str
    partition_keys: list[str] = field(default_factory=list)

    @property
    def is_dataset(self) -> bool:
        return self.kind in ("dataset", "partitioned")


def detect_format(head: bytes) -> str:
    """parquet | orc | avro | sequence | gzip | tar | text | binary, from a file's first bytes."""
    signatures = (
        (b"PAR1", "parquet"),
        (b"ORC", "orc"),
        (b"Obj\x01", "avro"),
        (b"SEQ", "sequence"),
        (b"\x1f\x8b", "gzip"),
    )
    detected = next((fmt for magic, fmt in signatures if head.startswith(magic)), None)
    if detected is None and head[TAR_MAGIC_OFFSET : TAR_MAGIC_OFFSET + len(TAR_MAGIC)] == TAR_MAGIC:
        detected = "tar"
    if detected is None:
        sample = head[:2048]
        printable = sum(1 for byte in sample if byte in (9, 10, 13) or byte >= 32)
        detected = "text" if sample and b"\x00" not in sample and printable >= TEXT_RATIO * len(sample) else "binary"
    return detected


def classify(entries: list[FileStatus]) -> FolderKind:
    visible = [e for e in entries if not e.hidden and not MARKERS.match(e.name)]
    files = [e for e in visible if not e.is_dir and e.length > 0]
    partitions = [PARTITION.match(e.name) for e in visible if e.is_dir]
    if files:
        return FolderKind("dataset")
    if partitions and all(partitions) and len(partitions) == len([e for e in visible if e.is_dir]):
        return FolderKind("partitioned", sorted({m.group(1) for m in partitions if m}))
    return FolderKind("folder")


def partition_values(path: str) -> dict[str, str]:
    """`/data/cdr/date_key=20261229/hour=01/part-0` -> {"date_key": "20261229", "hour": "01"}."""
    values = {}
    for segment in path.split("/"):
        match = PARTITION.match(segment)
        if match:
            values[match.group(1)] = match.group(2)
    return values


class HdfsFile(io.RawIOBase):
    """A seekable read-only file over WebHDFS offset / length reads, for pyarrow."""

    def __init__(self, client: WebHdfsClient, path: str, size: int) -> None:
        super().__init__()
        self.client, self.path, self.size, self.position = client, path, size, 0

    def readable(self) -> bool:
        return True

    def seekable(self) -> bool:
        return True

    def tell(self) -> int:
        return self.position

    def seek(self, offset: int, whence: int = io.SEEK_SET) -> int:
        origin = {io.SEEK_SET: 0, io.SEEK_CUR: self.position, io.SEEK_END: self.size}[whence]
        self.position = max(0, origin + offset)
        return self.position

    def read(self, size: int | None = -1) -> bytes:
        remaining = self.size - self.position
        count = remaining if size is None or size < 0 else min(size, remaining)
        data = self.client.read(self.path, offset=self.position, length=count) if count > 0 else b""
        self.position += len(data)
        return data

    def readinto(self, buffer) -> int:
        data = self.read(len(buffer))
        buffer[: len(data)] = data
        return len(data)


def om_type(arrow_type) -> DataType:
    import pyarrow as pa

    checks = (
        (pa.types.is_boolean, DataType.BOOLEAN),
        (pa.types.is_int8, DataType.TINYINT),
        (pa.types.is_int16, DataType.SMALLINT),
        (pa.types.is_int32, DataType.INT),
        (pa.types.is_integer, DataType.BIGINT),
        (pa.types.is_float32, DataType.FLOAT),
        (pa.types.is_floating, DataType.DOUBLE),
        (pa.types.is_decimal, DataType.DECIMAL),
        (pa.types.is_timestamp, DataType.TIMESTAMP),
        (pa.types.is_date, DataType.DATE),
        (pa.types.is_string, DataType.STRING),
        (pa.types.is_large_string, DataType.STRING),
        (pa.types.is_binary, DataType.BINARY),
        (pa.types.is_large_binary, DataType.BINARY),
        (pa.types.is_list, DataType.ARRAY),
        (pa.types.is_struct, DataType.STRUCT),
        (pa.types.is_map, DataType.MAP),
    )
    return next((om for check, om in checks if check(arrow_type)), DataType.UNKNOWN)


def file_format(client: WebHdfsClient, status: FileStatus) -> str:
    return detect_format(client.read(status.path, 0, min(status.length, HEAD_BYTES)))


def file_schema(client: WebHdfsClient, status: FileStatus, fmt: str) -> list[FileColumn]:
    """Columns of a Parquet or ORC file from its footer; [] for other formats."""
    if fmt not in SCHEMA_FORMATS:
        return []
    handle = HdfsFile(client, status.path, status.length)
    if fmt == "parquet":
        import pyarrow.parquet as pq

        schema = pq.ParquetFile(handle).schema_arrow
    else:
        from pyarrow import orc

        schema = orc.ORCFile(handle).schema
    return [FileColumn(f.name, om_type(f.type), str(f.type)) for f in schema]


def first_data_file(client: WebHdfsClient, path: str, max_depth: int = 6) -> FileStatus | None:
    """The first non-empty data file under a dataset folder, walking key=value partitions."""
    found = None
    entries = [e for e in client.list_status(path) if not e.hidden and not MARKERS.match(e.name)]
    files = [e for e in entries if not e.is_dir and e.length > 0]
    if files:
        found = files[0]
    elif max_depth > 0:
        for entry in (e for e in entries if e.is_dir and PARTITION.match(e.name)):
            found = first_data_file(client, posixpath.join(path, entry.name), max_depth - 1)
            if found:
                break
    return found
