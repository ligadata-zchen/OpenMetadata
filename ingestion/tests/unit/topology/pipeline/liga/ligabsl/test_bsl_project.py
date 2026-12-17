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
#  Copied from ligameta-poc/tests/bsllineage/test_bsl_project.py by scripts/liga/sync_from_poc.py; edit the POC and re-sync.
"""End-to-end check over a real BSL project in this repo.

Compiler/DLH_DIM_CUST is a complete 9-file BSL project: source feeds, an entity,
a `populate cache` and top-level `update entity ... from schema` statements.  It
is the closest thing to a production smoke test, but its entity file takes ~50s
to parse (ANTLR adaptive prediction over a very large entity), so the whole
suite would triple in length.  It is therefore opt-in:

    BSLLINEAGE_SLOW=1 python -m pytest tests/bsllineage/test_bsl_project.py
"""
import glob
import os

import pytest

from metadata.ingestion.source.pipeline.ligabsl.engine.build import build_catalog
from metadata.ingestion.source.pipeline.ligabsl.engine.model import KIND_ENTITY, KIND_ORIGIN

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "..", "resources", "liga", "bsllineage")
REPO = os.path.dirname(os.path.dirname(ROOT))
PROJECT = os.path.join(REPO, "Compiler", "DLH_DIM_CUST")

pytestmark = pytest.mark.skipif(
    not os.environ.get("BSLLINEAGE_SLOW"),
    reason="slow (~70s); set BSLLINEAGE_SLOW=1 to run")


@pytest.fixture(scope="module")
def project():
    paths = sorted(glob.glob(os.path.join(PROJECT, "**", "*.dsl"), recursive=True))
    assert paths, "no DSLs under " + PROJECT
    return build_catalog(paths)


def test_the_whole_project_analyses_without_errors_or_warnings(project):
    assert [d.as_dict() for d in project.diagnostics] == []


def test_it_finds_the_expected_objects(project):
    assert len(project.tables_of(KIND_ENTITY)) == 1
    assert len(project.tables_of(KIND_ORIGIN)) == 11


def test_the_bsl_only_statements_produce_lineage(project):
    """Guards the two constructs this port had to add for BSL."""
    ops = [e.op for e in project.edges]
    assert ops.count("entityUpdate") > 0, "top-level `update entity` produced nothing"
    assert ops.count("populateCache") > 0, "`populate cache` produced nothing"


def test_lineage_reaches_from_an_origin_through_to_a_destination(project):
    from metadata.ingestion.source.pipeline.ligabsl.engine.model import KIND_DESTINATION
    reached = set()
    for dest in project.tables_of(KIND_DESTINATION):
        for col in dest.columns.values():
            from metadata.ingestion.source.pipeline.ligabsl.engine.model import ColumnRef
            for src in project.upstream(ColumnRef(dest.key, col.name), [KIND_ORIGIN]):
                reached.add(src.table)
    assert reached, "no destination column traces back to an origin"
