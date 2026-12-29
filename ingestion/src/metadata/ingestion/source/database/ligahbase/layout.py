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
HBase tables from their storage layout on HDFS. Ported from ligameta-poc ldp/catoldp/hbase_browser.py.

    <hbase.rootdir>/data/<namespace>/<table>/<region>/<column family>/

No HBase REST or Thrift server is needed. Column families come from the first region's folders;
qualifiers are not stored in the layout and are never guessed.
"""

from __future__ import annotations

import posixpath
from dataclasses import dataclass, field
from typing import TYPE_CHECKING
from urllib.parse import urlsplit

from metadata.ingestion.source.liga_hadoop.webhdfs import HdfsError, normalize

if TYPE_CHECKING:
    from metadata.ingestion.source.liga_hadoop.webhdfs import ContentSummary, FileStatus, WebHdfsClient

SYSTEM_NAMESPACE = "hbase"
REGION_SKIP = {"recovered.edits", "recovered.wals"}


@dataclass
class HBaseTable:
    namespace: str
    name: str
    path: str
    regions: int = 0
    families: list[str] = field(default_factory=list)
    summary: ContentSummary | None = None

    @property
    def qualified_name(self) -> str:
        return f"{self.namespace}:{self.name}"


def rootdir_path(rootdir: str) -> str:
    """`hdfs://ldpns/apps/hbase/data` -> `/apps/hbase/data`."""
    value = rootdir.strip()
    return normalize(urlsplit(value).path if "://" in value else value)


def _folders(client: WebHdfsClient, path: str) -> list[FileStatus]:
    return [e for e in client.list_status(path) if e.is_dir and not e.hidden and e.name not in REGION_SKIP]


class HBaseLayout:
    def __init__(self, client: WebHdfsClient, rootdir: str) -> None:
        self.client = client
        self.root = rootdir_path(rootdir)

    @property
    def data(self) -> str:
        return posixpath.join(self.root, "data")

    def namespaces(self) -> list[str]:
        return [e.name for e in _folders(self.client, self.data)]

    def tables(self, namespace: str) -> list[str]:
        return [e.name for e in _folders(self.client, posixpath.join(self.data, namespace))]

    def table(self, namespace: str, name: str) -> HBaseTable:
        path = posixpath.join(self.data, namespace, name)
        regions = _folders(self.client, path)
        families = sorted(e.name for e in _folders(self.client, regions[0].path)) if regions else []
        try:
            summary = self.client.content_summary(path)
        except HdfsError:
            summary = None
        return HBaseTable(namespace, name, path, len(regions), families, summary)
