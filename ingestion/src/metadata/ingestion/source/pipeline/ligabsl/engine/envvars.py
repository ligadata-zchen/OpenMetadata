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
#  Copied from ligameta-poc/bsllineage/bsllineage/envvars.py by scripts/liga/sync_from_poc.py; edit the POC and re-sync.
"""`${VAR}` substitution, applied to DSL text before parsing.

Deployed DSLs keep environment-specific paths as placeholders:

    "lzFolders" : ["${RFS_FS_Live}/CCN_CDR"]
    "saveDataFolder": "${HDFS_OUTPUT}/CCN_CDR"

and the values live in an envVars.json:

    {"EnvKV": {"${HDFS_OUTPUT}": "/user/ldprod/QA/Flare4/Dev/", ...}}

Substituting them before parsing means the catalog holds real paths, which is
what a metadata consumer needs to match a table to its storage location.
"""
from __future__ import annotations

import json
import os
import re
from typing import Dict, List, Optional, Tuple

PLACEHOLDER = re.compile(r"\$\{[A-Za-z_][A-Za-z_0-9]*\}")


def load_dotenv(path: str, override: bool = False) -> Dict[str, str]:
    """Read a `.env` file into a dict and into os.environ.

    Plain `KEY=value` lines; `#` comments and blank lines are skipped, a leading
    `export ` is ignored and surrounding quotes are stripped.  Existing
    environment variables win unless `override` is set, so a shell export still
    beats the file.
    """
    values: Dict[str, str] = {}
    if not os.path.isfile(path):
        return values
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            if line.startswith("export "):
                line = line[len("export "):]
            key, value = line.split("=", 1)
            key, value = key.strip(), value.strip()
            if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
                value = value[1:-1]
            values[key] = value
            if override or key not in os.environ:
                os.environ[key] = value
    return values


def env_value(*names: str, default: Optional[str] = None) -> Optional[str]:
    """First set environment variable among `names`.

    The OpenMetadata settings are referred to both as OPENMETADATA_* and
    OMETADATA_*, so callers pass every spelling they accept.
    """
    for name in names:
        value = os.environ.get(name)
        if value:
            return value
    return default


def load_env_vars(path: str) -> Dict[str, str]:
    """Read an envVars.json into {'${NAME}': 'value'}.

    Accepts both the `{"EnvKV": {...}}` wrapper and a plain mapping, and keys
    written either as `${NAME}` or `NAME`.
    """
    with open(path, encoding="utf-8") as fh:
        doc = json.load(fh)
    raw = doc.get("EnvKV", doc) if isinstance(doc, dict) else {}
    out: Dict[str, str] = {}
    for key, value in raw.items():
        if not isinstance(value, str):
            continue
        name = key if key.startswith("${") else "${%s}" % key
        out[name] = value
    return out


def load_env_dir(path: str) -> Dict[str, str]:
    """Merge every *.json in a directory (or read a single file)."""
    if os.path.isfile(path):
        return load_env_vars(path)
    merged: Dict[str, str] = {}
    for name in sorted(os.listdir(path)):
        if name.lower().endswith(".json"):
            merged.update(load_env_vars(os.path.join(path, name)))
    return merged


def normalize_path(value):
    """Collapse the duplicate separators substitution leaves behind.

    `${HDFS_OUTPUT}` ends with a slash and DSLs write `${HDFS_OUTPUT}/CCN_CDR`,
    which resolves to `/user/.../Dev//CCN_CDR`.  A scheme's `://` is preserved,
    as is a leading UNC `\\\\server`.  Lists are normalised element-wise.
    """
    if isinstance(value, list):
        return [normalize_path(v) for v in value]
    if not isinstance(value, str) or not value:
        return value
    match = re.match(r"^([A-Za-z][A-Za-z0-9+.\-]*://)(.*)$", value)
    prefix, rest = (match.group(1), match.group(2)) if match else ("", value)
    rest = re.sub(r"/{2,}", "/", rest)
    lead = ""
    if not prefix and rest.startswith("\\\\"):          # UNC path
        lead, rest = "\\\\", rest[2:]
    rest = re.sub(r"\\{2,}", "\\\\", rest)
    return prefix + lead + rest


def substitute(text: str, env: Dict[str, str]) -> Tuple[str, List[str]]:
    """Replace known placeholders; return the text and any left unresolved.

    Substitution never changes line numbers (values cannot contain newlines),
    so locations reported against the substituted text still match the file.
    """
    def replace(match):
        return env.get(match.group(0), match.group(0))

    result = PLACEHOLDER.sub(replace, text)
    unresolved = sorted({m.group(0) for m in PLACEHOLDER.finditer(result)})
    return result, unresolved
