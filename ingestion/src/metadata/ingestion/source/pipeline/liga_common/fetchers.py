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
Where the DSL text comes from: the Flare 4 API, a mounted volume, or (later) the
BSL API. A fetcher yields DslUnits - the files the engine analyses together.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Callable, Iterator, Mapping
from dataclasses import dataclass, field
from pathlib import Path

from metadata.generated.schema.entity.services.connections.pipeline.liga.bslApiSource import (
    BslApi,
)
from metadata.generated.schema.entity.services.connections.pipeline.liga.flareSource import (
    Flare4Api,
)
from metadata.generated.schema.entity.services.connections.pipeline.liga.volumeSource import (
    MountedVolume,
)
from metadata.ingestion.source.pipeline.liga_common.flare_client import (
    FlareClient,
    FlareEnvironment,
    FlareError,
    FlarePipeline,
)
from metadata.ingestion.source.pipeline.liga_common.volume import (
    dsl_files,
    module_dirs,
    module_files,
    relative_name,
    resolve_under,
    volume_root,
)
from metadata.utils.filters import filter_by_pipeline
from metadata.utils.logger import ingestion_logger

logger = ingestion_logger()

EnvVarLoader = Callable[[str], dict[str, str]]
BSL_API_UNAVAILABLE = "The BSL API is not available yet; use a Mounted Volume source"


@dataclass(frozen=True)
class DslFile:
    name: str
    text: str


@dataclass(frozen=True)
class PipelineFacts:
    """What the source system knows about a deployed pipeline."""

    flare_id: str
    version: str
    status: str | None = None
    created_by: str | None = None


@dataclass(frozen=True)
class DslUnit:
    """Files analysed together. A BSL module unit also becomes one pipeline."""

    name: str
    files: tuple[DslFile, ...]
    env_vars: Mapping[str, str] = field(default_factory=dict)
    facts: Mapping[str, PipelineFacts] = field(default_factory=dict)
    is_module: bool = False
    failures: tuple[str, ...] = ()


class DslFetcher(ABC):
    @abstractmethod
    def units(self) -> Iterator[DslUnit]:
        """Every unit of DSL to analyse."""

    @abstractmethod
    def check_access(self) -> str:
        """Prove the source is reachable; returns a short summary."""

    @abstractmethod
    def list_sources(self) -> list[str]:
        """Names of the pipelines / files / modules the source offers."""


class FlareDIFetcher(DslFetcher):
    """Deployed DI DSL of one Flare environment; one unit for the whole environment."""

    def __init__(self, config: Flare4Api, pipeline_filter=None, client: FlareClient | None = None) -> None:
        self.config = config
        self.pipeline_filter = pipeline_filter
        self.client = client or FlareClient(config)

    def _environment(self) -> FlareEnvironment:
        return self.client.environment(self.config.environment)

    def _selected(self, env: FlareEnvironment) -> list[FlarePipeline]:
        wanted = set(self.config.pipelines or [])
        return [
            p
            for p in self.client.pipelines(env)
            if (not wanted or p.name in wanted) and not filter_by_pipeline(self.pipeline_filter, p.name)
        ]

    def units(self) -> Iterator[DslUnit]:
        env = self._environment()
        env_vars, missing = self.client.env_variables(env)
        if missing:
            logger.warning(f"Flare environment [{env.name}] has no value for: {', '.join(missing)}")
        files, facts, failures = [], {}, []
        for pipeline in self._selected(env):
            try:
                files.append(DslFile(f"{pipeline.name}.dsl", self.client.dsl(pipeline, env)))
                facts[pipeline.name] = PipelineFacts(
                    pipeline.id, pipeline.version, pipeline.status, pipeline.created_by
                )
            except FlareError as exc:
                failures.append(f"{pipeline.name}: {exc}")
        yield DslUnit(env.name, tuple(files), env_vars, facts, failures=tuple(failures))

    def check_access(self) -> str:
        return f"environment {self._environment().name}"

    def list_sources(self) -> list[str]:
        return [p.name for p in self._selected(self._environment())]


class VolumeFetcher(DslFetcher):
    """DSL files of a mounted volume: one unit (DI, BSL singleUnit) or one unit per BSL module."""

    def __init__(self, config: MountedVolume, load_env_vars: EnvVarLoader, per_module: bool) -> None:
        self.config = config
        self.load_env_vars = load_env_vars
        self.per_module = per_module

    @property
    def root(self) -> Path:
        return volume_root(self.config.rootPath)

    @property
    def pattern(self) -> str:
        return self.config.filePattern or "*.dsl"

    def _env_vars(self, root: Path) -> dict[str, str]:
        env_file = self.config.envVarsFile
        env_path = Path(env_file) if env_file and Path(env_file).is_absolute() else root / (env_file or "")
        if not env_file or not env_path.exists():
            return {}
        if not env_path.is_absolute():
            env_path = resolve_under(root, env_file)
        return self.load_env_vars(str(env_path))

    def _read(self, root: Path, paths: list[Path]) -> tuple[DslFile, ...]:
        return tuple(DslFile(relative_name(root, p), p.read_text(encoding="utf-8")) for p in paths)

    def units(self) -> Iterator[DslUnit]:
        root = self.root
        env_vars = self._env_vars(root)
        if not self.per_module:
            files = dsl_files(root, self.config.selections, self.pattern)
            yield DslUnit(root.name, self._read(root, files), env_vars)
            return
        for module in module_dirs(root, self.config.selections, self.pattern):
            name = relative_name(root, module) if module != root else root.name
            yield DslUnit(name, self._read(root, module_files(module, self.pattern)), env_vars, is_module=True)

    def check_access(self) -> str:
        return f"Root Path {self.root}"

    def list_sources(self) -> list[str]:
        root = self.root
        if self.per_module:
            return [
                relative_name(root, m) or root.name for m in module_dirs(root, self.config.selections, self.pattern)
            ]
        return [relative_name(root, f) for f in dsl_files(root, self.config.selections, self.pattern)]


class BslApiFetcher(DslFetcher):
    """Reserved for the BSL online API: list modules, return each module's files as one unit."""

    def __init__(self, config: BslApi) -> None:
        self.config = config

    def units(self) -> Iterator[DslUnit]:
        raise NotImplementedError(BSL_API_UNAVAILABLE)

    def check_access(self) -> str:
        raise NotImplementedError(BSL_API_UNAVAILABLE)

    def list_sources(self) -> list[str]:
        raise NotImplementedError(BSL_API_UNAVAILABLE)


def build_fetcher(dsl_source, load_env_vars: EnvVarLoader, per_module: bool, pipeline_filter=None) -> DslFetcher:
    """The fetcher for a connection's `dslSource`."""
    if isinstance(dsl_source, Flare4Api):
        return FlareDIFetcher(dsl_source, pipeline_filter)
    if isinstance(dsl_source, MountedVolume):
        return VolumeFetcher(dsl_source, load_env_vars, per_module)
    if isinstance(dsl_source, BslApi):
        return BslApiFetcher(dsl_source)
    raise ValueError(f"Unsupported DSL source [{type(dsl_source).__name__}]")
