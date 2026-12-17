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
The connector publishes what the POC published: the golden plans are the request
plans ligameta-poc's own omclient.build_plan produced for the same DSL
(scripts/liga/sync_from_poc.py writes them).
"""

import functools
import json
from pathlib import Path

import pytest

from metadata.generated.schema.entity.services.connections.pipeline.liga.volumeSource import (
    MountedVolume,
)
from metadata.ingestion.source.pipeline.liga_common.engine import PublishConfig
from metadata.ingestion.source.pipeline.liga_common.fetchers import VolumeFetcher
from metadata.ingestion.source.pipeline.liga_common.om_mapper import (
    CONTAINER,
    TABLE,
    MapperContext,
    build_plan,
)
from metadata.ingestion.source.pipeline.ligabsl.connection import LIGA_BSL_ENGINE
from metadata.ingestion.source.pipeline.ligadi.connection import LIGA_DI_ENGINE

RESOURCES = Path(__file__).resolve().parents[3] / "resources" / "liga"
SERVICE = "liga_pipelines"


def golden(name):
    return json.loads((RESOURCES / "golden" / name).read_text(encoding="utf-8"))["requests"]


def bodies(requests, kind):
    return [r["body"] for r in requests if r["kind"] == kind]


@functools.lru_cache(maxsize=4)
def connector_plan(engine, project, selection, include_dsl_objects):
    volume = MountedVolume(sourceType="Volume", rootPath=str(RESOURCES / project), selections=[selection])
    (unit,) = VolumeFetcher(volume, engine.load_env_vars, per_module=False).units()
    config = PublishConfig("liga_db", "liga_lz", SERVICE, include_dsl_objects=include_dsl_objects)
    analysis = engine.analyse(unit, config, {})
    assert analysis.errors == []
    return build_plan(analysis, MapperContext(engine.label, SERVICE))


def without_empty(value):
    """Pydantic fills empty defaults (tags: []) the POC body leaves out."""
    if isinstance(value, dict):
        return {k: without_empty(v) for k, v in value.items() if v not in ([], None)}
    if isinstance(value, list):
        return [without_empty(v) for v in value]
    return value


def dumped(request, keys):
    data = without_empty(request.model_dump(mode="json", exclude_none=True))
    return {k: data.get(k) for k in keys}


def expected(body, keys):
    body = without_empty(body)
    return {k: body.get(k) for k in keys}


CASES = [
    pytest.param(LIGA_DI_ENGINE, "dsllineage", "dsls", False, "ligadi.plan.json", id="liga-di"),
    pytest.param(LIGA_BSL_ENGINE, "bsllineage", "bsls/vas", True, "ligabsl_vas.plan.json", id="liga-bsl-vas"),
]
TABLE_KEYS = ["name", "displayName", "tableType", "description", "sourceUrl", "columns"]
CONTAINER_KEYS = ["name", "displayName", "description", "sourceUrl", "prefix", "dataModel"]


@pytest.mark.parametrize("engine, project, selection, include_dsl_objects, golden_name", CASES)
class TestGoldenParity:
    def test_tables(self, engine, project, selection, include_dsl_objects, golden_name):
        plan = connector_plan(engine, project, selection, include_dsl_objects)
        mine = [dumped(a.request, TABLE_KEYS) for a in plan.assets if a.kind == TABLE]
        assert mine == [expected(b, TABLE_KEYS) for b in bodies(golden(golden_name), "table")]

    def test_containers(self, engine, project, selection, include_dsl_objects, golden_name):
        plan = connector_plan(engine, project, selection, include_dsl_objects)
        mine = [dumped(a.request, CONTAINER_KEYS) for a in plan.assets if a.kind == CONTAINER]
        assert mine == [expected(b, CONTAINER_KEYS) for b in bodies(golden(golden_name), "container")]

    def test_schemas(self, engine, project, selection, include_dsl_objects, golden_name):
        plan = connector_plan(engine, project, selection, include_dsl_objects)
        assert [s.name.root for s in plan.schemas] == [b["name"] for b in bodies(golden(golden_name), "databaseSchema")]

    def test_location_ids(self, engine, project, selection, include_dsl_objects, golden_name):
        plan = connector_plan(engine, project, selection, include_dsl_objects)
        golden_ids = {
            r["name"]: r["mergeLocation"]["locationId"] for r in golden(golden_name) if r["kind"] == "extensionFix"
        }
        assert {a.fqn: a.location_id for a in plan.assets if a.location_id is not None} == golden_ids

    def test_lineage(self, engine, project, selection, include_dsl_objects, golden_name):
        plan = connector_plan(engine, project, selection, include_dsl_objects)
        mine = [(s.from_fqn, s.from_type, s.to_fqn, s.to_type, list(s.columns_lineage)) for s in plan.lineage]
        golden_edges = [
            (
                b["edge"]["fromEntity"]["fullyQualifiedName"],
                b["edge"]["fromEntity"]["type"],
                b["edge"]["toEntity"]["fullyQualifiedName"],
                b["edge"]["toEntity"]["type"],
                b["edge"]["lineageDetails"].get("columnsLineage", []),
            )
            for b in bodies(golden(golden_name), "lineage")
        ]
        assert mine == golden_edges


def test_di_pipelines_match_the_poc():
    plan = connector_plan(LIGA_DI_ENGINE, "dsllineage", "dsls", False)
    keys = ["name", "displayName", "description", "sourceUrl", "tasks"]
    mine = [dumped(p.request, keys) for p in plan.pipelines]
    assert mine == [expected(b, keys) for b in bodies(golden("ligadi.plan.json"), "pipeline")]


def test_di_lineage_is_attributed_to_the_poc_pipeline():
    plan = connector_plan(LIGA_DI_ENGINE, "dsllineage", "dsls", False)
    golden_pipelines = [
        b["edge"]["lineageDetails"].get("pipeline", {}).get("fullyQualifiedName")
        for b in bodies(golden("ligadi.plan.json"), "lineage")
    ]
    assert [f"{SERVICE}.{s.pipeline}" if s.pipeline else None for s in plan.lineage] == golden_pipelines
