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
Read-only access to the DSL volume mounted on the ingestion runner.

Every path a user supplies (selections, browse paths) is resolved under the root
path; anything that escapes it, through `..` or a symlink, is rejected.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

DEFAULT_LIST_LIMIT = 1000


class VolumePathError(ValueError):
    """A path is outside the volume root or does not exist."""


@dataclass(frozen=True)
class VolumeEntry:
    path: str  # relative to the root, "/" separated
    name: str
    is_dir: bool
    dsl_file_count: int = 0


def volume_root(root_path: str) -> Path:
    root = Path(root_path).expanduser()
    if not root.is_dir():
        raise VolumePathError(f"Root Path [{root_path}] is not a directory on the ingestion runner")
    return root.resolve()


def resolve_under(root: Path, relative: str) -> Path:
    """`root / relative` with symlinks resolved, refused when it leaves `root`."""
    candidate = (root / relative.lstrip("/")).resolve()
    if candidate != root and root not in candidate.parents:
        raise VolumePathError(f"[{relative}] is outside the Root Path")
    if not candidate.exists():
        raise VolumePathError(f"[{relative}] does not exist under the Root Path")
    return candidate


def relative_name(root: Path, path: Path) -> str:
    return path.relative_to(root).as_posix()


def _direct_dsl_files(folder: Path, pattern: str) -> list[Path]:
    return sorted(p for p in folder.glob(pattern) if p.is_file())


def list_folder(
    root: Path, relative: str, pattern: str, limit: int = DEFAULT_LIST_LIMIT
) -> tuple[list[VolumeEntry], bool]:
    """Folders and DSL files directly inside `relative`, folders first; and whether the list was cut."""
    folder = resolve_under(root, relative)
    if not folder.is_dir():
        raise VolumePathError(f"[{relative}] is not a folder")
    dirs = sorted(p for p in folder.iterdir() if p.is_dir() and not p.name.startswith("."))
    entries = [
        VolumeEntry(relative_name(root, d), d.name, True, len(_direct_dsl_files(d, pattern)))
        for d in dirs
        if root == d.resolve() or root in d.resolve().parents
    ]
    entries += [VolumeEntry(relative_name(root, f), f.name, False) for f in _direct_dsl_files(folder, pattern)]
    return entries[:limit], len(entries) > limit


def _selected(root: Path, selections: list[str] | None) -> list[Path]:
    return [resolve_under(root, s) for s in selections] if selections else [root]


def dsl_files(root: Path, selections: list[str] | None, pattern: str) -> list[Path]:
    """Every DSL file selected: a selected file as is, a selected folder recursively."""
    files: set[Path] = set()
    for selected in _selected(root, selections):
        if selected.is_file():
            files.add(selected)
        else:
            files.update(p.resolve() for p in selected.rglob(pattern) if p.is_file())
    return sorted(f for f in files if root in f.parents)


def module_dirs(root: Path, selections: list[str] | None, pattern: str) -> list[Path]:
    """BSL modules: every selected folder, or folder below one, that directly holds DSL files."""
    modules: set[Path] = set()
    for selected in _selected(root, selections):
        folder = selected if selected.is_dir() else selected.parent
        candidates = [folder, *(d for d in folder.rglob("*") if d.is_dir())]
        modules.update(d.resolve() for d in candidates if _direct_dsl_files(d, pattern))
    return sorted(m for m in modules if m == root or root in m.parents)


def module_files(module: Path, pattern: str) -> list[Path]:
    return _direct_dsl_files(module, pattern)
