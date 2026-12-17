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
#  Copied from ligameta-poc/dsllineage/dsllineage/location_identity.py by scripts/liga/sync_from_poc.py; edit the POC and re-sync.
"""
Deterministic, cross-stage location identity for an origin/destination's
physical storage -- the landing zone / HDFS / cloud-storage folder it reads
from or writes to, or (for a pure-SQL object) the database table it is.

Why: a DSL pipeline, the Spark job it compiles to, and a downstream BSL stage
are three independent processes, often in three different languages/runtimes,
with no shared entity-id space of their own. But they frequently touch the
exact same physical location (e.g. `${HDFS_OUTPUT}/CCN_CDR` written by the DSL,
read back by a later Spark/BSL stage). A stable, independently-re-derivable
int64 id for "this physical location" -- not an OpenMetadata-assigned id,
which none of those processes can predict before the entity exists -- lets
each stage compute the *same* id on its own and use it as a join key to link
or build lineage across stages, without a shared registry.

Two location kinds, matching the two json-config shapes seen across this
repo's DI DSL (dsllineage/dsls/) and BSL (bsllineage/bsls/) corpora:

  - file storage (kind = the origin/destination's own subtype: "fs", "hdfs",
    "adls2", ...): identity is `connName` + the resolved folder path(s)
    (`lzFolders`/`dataFolders` for an origin, `saveDataFolder` for a
    destination). `corruptFiles.moveTo` / `archiveFiles.moveTo` are NOT part
    of the identity -- they are failure/retention side-paths of the *same*
    origin, not a different location -- but are recorded in `locationKey`'s
    companion facts for traceability.
  - pure SQL (kind = "dbsql"): identity is the connection + `db_schema_table`
    triple, built the same way the user asked for it: `tableName`
    ("flare4_k8.CCN_CDR") is split into schema/table; the "DB name" component
    is the connection's own short name (the last `:`-segment of `connName`,
    e.g. "db:hive:Hive_con" -> "Hive_con"), since nothing in these DSLs names
    an actual database separately from the connection.

Scope: one id per *physical location*, not per DSL object -- two origins in
different pipelines that both read `${HDFS_OUTPUT}/CCN_CDR` get the same
locationId, which is the whole point (that's the thing to join on across
stages). Two different connections pointing at the same path string are
treated as different locations (the connection is part of the key), since a
bare path alone is ambiguous across clusters/clouds.

Algorithm (must be reproducible outside Python -- in a Spark/Scala stage that
never imports this module): FNV-1a, 64-bit, over the UTF-8 bytes of the exact
`locationKey` string this module builds, masked into the positive signed
64-bit range (`& 0x7FFFFFFFFFFFFFFF`) so Python (arbitrary precision), a JVM
`Long` (signed 64-bit) and JSON (no native int64 type, but OpenMetadata's
`integer` custom property round-trips a full 64-bit value exactly -- verified
empirically against the live server) all agree on the same number. FNV-1a was
picked over a cryptographic hash because its a few lines of integer
arithmetic any language can reimplement byte-for-byte from the constants
alone; nothing here needs collision-resistance against an adversary, only a
stable fingerprint.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Optional

from .model import Table

# FNV-1a 64-bit constants (the standard ones -- not invented here).
_FNV_OFFSET_BASIS = 0xCBF29CE484222325
_FNV_PRIME = 0x100000001B3
_MASK_64 = (1 << 64) - 1
_MASK_63 = (1 << 63) - 1  # keeps the id in the positive signed-int64 range everywhere


def fnv1a_64(s: str) -> int:
    h = _FNV_OFFSET_BASIS
    for b in s.encode("utf-8"):
        h ^= b
        h = (h * _FNV_PRIME) & _MASK_64
    return h & _MASK_63


# Subtypes this repo's DSLs use that are file-storage locations, as opposed to
# a database connection. Mirrors ORIGIN_SYSTEM_COLUMNS in definitions.py, split
# into the two groups this module treats differently.
_FILE_STORAGE_SUBTYPES = {"fs", "hdfs", "adls2"}
_DB_SUBTYPES = {"jdbc", "postgresql", "oracle", "mysql", "teradata"}
# Streaming/API sources (kafka, api, eh, ps) are neither a stable file location
# nor a SQL table in the sense this module models -- deliberately out of
# scope; classify_location() returns None for them rather than guessing.

_DUP_SEP = re.compile(r"/{2,}")


def _norm_path(p: str) -> str:
    """Collapse duplicate separators (the ${VAR} substitution in this repo's
    tooling routinely leaves them behind) and drop a trailing slash."""
    return _DUP_SEP.sub("/", p.strip()).rstrip("/")


def _norm_conn(conn_name: Optional[str]) -> str:
    return (conn_name or "").strip().lower()


def _conn_short_name(conn_name: Optional[str]) -> str:
    """The connection's own short name -- the last `:`-segment -- used as the
    "DB name" component for a dbsql key (e.g. "db:hive:Hive_con" -> "hive_con")."""
    if not conn_name:
        return "unknown"
    return conn_name.strip().split(":")[-1].lower() or "unknown"


def _sanitize(part: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", part.strip().lower()).strip("_") or "unknown"


def _folder_list(value) -> list[str]:
    if not value:
        return []
    if isinstance(value, str):
        return [value]
    return [str(v) for v in value]


def classify_location(table: Table) -> Optional[str]:
    """`"fs"`/`"hdfs"`/`"adls2"`/`"dbsql"`, or None if this object has no
    locatable physical home (DSL bookkeeping, a stage, a streaming source)."""
    props = table.properties
    has_folders = bool(props.get("lzFolders") or props.get("dataFolders") or props.get("saveDataFolder"))
    if has_folders:
        if table.subtype in _FILE_STORAGE_SUBTYPES:
            return table.subtype
        return "fs"  # a folder is configured but the subtype wasn't one of the known three
    if table.subtype in _DB_SUBTYPES:
        return "dbsql"
    if props.get("tableName") and props.get("connName"):
        # a Hive/warehouse destination: tableName + connName with no folder is
        # the "pure SQL" shape even though its own subtype is e.g. "hdfs" at
        # the storage layer -- createHiveTable/hiveConnectionName is what
        # actually makes it a queryable SQL table, not just a file sink
        if props.get("hiveConnectionName") or props.get("createHiveTable") is not None:
            return "dbsql"
    return None


@dataclass(frozen=True)
class LocationIdentity:
    kind: str            # "fs" | "hdfs" | "adls2" | "dbsql"
    key: str             # the exact string that was hashed -- kept for audit/debugging
    id: int              # FNV-1a 64-bit of `key`, masked to positive int64
    facts: dict           # side info (corruptFiles/archiveFiles moveTo, format) -- not part of the key


def compute_location(table: Table) -> Optional[LocationIdentity]:
    kind = classify_location(table)
    if kind is None:
        return None

    props = table.properties
    facts: dict = {}
    if props.get("formatInfo"):
        facts["format"] = props["formatInfo"]
    if props.get("corruptFiles"):
        facts["corruptFilesMoveTo"] = (props["corruptFiles"] or {}).get("moveTo")
    if props.get("archiveFiles"):
        facts["archiveFilesMoveTo"] = (props["archiveFiles"] or {}).get("moveTo")

    if kind == "dbsql":
        table_name = props.get("tableName")
        if isinstance(table_name, str) and "." in table_name:
            schema, tbl = table_name.rsplit(".", 1)
        elif isinstance(table_name, str) and table_name:
            schema, tbl = props.get("schemaName") or "default", table_name
        else:
            schema, tbl = props.get("schemaName") or "default", table.name
        conn = props.get("connName") or props.get("hiveConnectionName")
        db = _conn_short_name(conn)
        key = f"dbsql:{db}_{_sanitize(schema)}_{_sanitize(tbl)}"
        facts["connName"] = conn
        facts["tableName"] = table_name
    else:
        folders = _folder_list(props.get("lzFolders") or props.get("dataFolders") or props.get("saveDataFolder"))
        paths = sorted(_norm_path(f) for f in folders if f)
        conn = _norm_conn(props.get("connName"))
        key = f"{kind}:{conn}:{'|'.join(paths)}" if conn else f"{kind}::{'|'.join(paths)}"
        facts["connName"] = props.get("connName")
        facts["paths"] = paths

    return LocationIdentity(kind=kind, key=key, id=fnv1a_64(key), facts=facts)
