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
Runs one of the copied lineage engines (DI DSL or BSL) over a DslUnit, the way the
POC's scripts/analyze_dsls.py does: substitute ${VAR}, parse and analyse all files
together, collapse the stage hops, and shape the result for OpenMetadata.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Mapping
    from types import ModuleType

    from metadata.ingestion.source.pipeline.liga_common.fetchers import DslUnit


@dataclass(frozen=True)
class PublishConfig:
    """The engine's emit.ServiceConfig, named for the connector."""

    database_service: str
    storage_service: str
    pipeline_service: str
    database: str = "dsl"
    default_schema: str = "dsl"
    include_stages: bool = False
    include_dsl_objects: bool = False
    column_lineage: bool = True


@dataclass(frozen=True)
class UnitAnalysis:
    unit: DslUnit
    payload: dict
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class LigaEngine:
    """The modules of one copied engine (ligadi.engine or ligabsl.engine)."""

    label: str
    build: ModuleType
    emit: ModuleType
    envvars: ModuleType

    def load_env_vars(self, path: str) -> dict[str, str]:
        return self.envvars.load_env_dir(path)

    def substitute(self, unit: DslUnit, overrides: Mapping[str, str]) -> tuple[list[tuple[str, str]], list[str]]:
        env = {**unit.env_vars, **_placeholders(overrides)}
        sources, warnings = [], []
        for dsl_file in unit.files:
            text, unresolved = self.envvars.substitute(dsl_file.text, env)
            if unresolved:
                warnings.append(f"{dsl_file.name} has unresolved placeholders: {', '.join(unresolved)}")
            sources.append((dsl_file.name, text))
        return sources, warnings

    def analyse(self, unit: DslUnit, config: PublishConfig, overrides: Mapping[str, str]) -> UnitAnalysis:
        sources, warnings = self.substitute(unit, overrides)
        catalog = self.build.build_catalog_from_text(sources)
        om_catalog = catalog if config.include_stages else self.emit.collapse_stage_lineage(catalog)
        payload = self.emit.to_openmetadata(om_catalog, config=self.emit.ServiceConfig(**vars(config)))
        errors = [_diagnostic_text(d) for d in catalog.errors]
        warnings += [_diagnostic_text(d) for d in catalog.diagnostics if d.severity == "warning"]
        return UnitAnalysis(unit, payload, errors, warnings + list(unit.failures))


def _placeholders(overrides: Mapping[str, str]) -> dict[str, str]:
    return {(k if k.startswith("${") else "${%s}" % k): v for k, v in overrides.items()}  # noqa: UP031


def _diagnostic_text(diagnostic) -> str:
    location = diagnostic.location
    where = f" ({location.file}:{location.line})" if location is not None else ""
    return f"{diagnostic.message}{where}"
