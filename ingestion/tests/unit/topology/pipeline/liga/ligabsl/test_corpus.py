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
#  Copied from ligameta-poc/tests/bsllineage/test_corpus.py by scripts/liga/sync_from_poc.py; edit the POC and re-sync.
"""Checks against the real DSL corpus and the Scala compiler's own output.

The compiler emits a Lineage.json per pipeline package (GenLineage.scala); two
of those are checked into DIService/src/main/resources/meta.  They are the
reference answer for the same input, so we diff against them.

They were generated in 2023 and the DSL files have moved on since, so the
comparison is over the columns present in both, and two families of known
deviations are excluded (see KNOWN_DEVIATIONS below).
"""
import json
import os

import pytest

from .conftest import CORPUS, GOLDEN, VALID_CORPUS

from metadata.ingestion.source.pipeline.ligabsl.engine.build import build_catalog
from metadata.ingestion.source.pipeline.ligabsl.engine.model import KIND_DESTINATION


def corpus(*names):
    return [os.path.join(CORPUS, *n.split("/")) for n in names]


def golden_destination_lineage(filename):
    """{(destination, column): [source names]} from a compiler Lineage.json."""
    doc = json.load(open(os.path.join(GOLDEN, filename), encoding="utf-8"))["lineage"]
    out = {}
    for block in doc["destinations"]:
        for dest, columns in block.items():
            for col in columns:
                out[(dest, col["name"])] = sorted(col["lineage"]["names"])
    return out


def our_destination_lineage(catalog):
    out = {}
    for edge in catalog.edges:
        target = catalog.table(edge.target.table)
        if target is None or target.kind != KIND_DESTINATION:
            continue
        source = catalog.table(edge.source.table)
        name = source.name.split(".")[-1] if source else edge.source.table
        out.setdefault((target.name, edge.target.column), set()).add(
            f"{name}.{edge.source.column}")
    return {k: sorted(v) for k, v in out.items()}


# Columns where we knowingly differ from the 2023 reference output:
#  * _rec_* are record bookkeeping attributes.  The golden file attributes them
#    to the compiler's built-in LCUndef class; today's compiler registers them
#    per origin type (RecAttrRegistrar in DiDslObjsOrigins.scala), which is what
#    we follow.
#  * profitFlag is assigned in all four branch stages of orders.pipelines.dsl and
#    we report all four; the golden keeps only the last writer.
#  * adrIdx2 comes from a line that is commented out in today's
#    lineage.simple.01.dsl.
KNOWN_DEVIATIONS = ("_rec_", "profitFlag", "adrIdx2")


def comparable(items):
    return {k: v for k, v in items.items()
            if not any(dev in k[1] for dev in KNOWN_DEVIATIONS)}


@pytest.mark.parametrize("name", VALID_CORPUS)
def test_corpus_file_analyses_without_errors(name):
    catalog = build_catalog(corpus(name))
    assert catalog.errors == [], [d.message for d in catalog.errors]
    assert catalog.tables


def test_lineage_simple_matches_the_compiler_output():
    catalog = build_catalog(corpus("lineage/lineage.simple.01.dsl"))
    golden = comparable(golden_destination_lineage("LineageSimple01.json"))
    ours = our_destination_lineage(catalog)

    mismatched = {k: (v, ours.get(k)) for k, v in golden.items() if ours.get(k) != v}
    assert not mismatched, "\n".join(
        f"{k}: compiler={v[0]} ours={v[1]}" for k, v in mismatched.items())
    assert len(golden) >= 25


def test_demo_orders_matches_the_compiler_output():
    catalog = build_catalog(corpus(
        "orders.base.dsl", "orders.entity.def.dsl", "orders.pipelines.dsl"))
    golden = comparable(golden_destination_lineage("DemoOrders.Lineage.json"))
    ours = our_destination_lineage(catalog)

    mismatched = {k: (v, ours.get(k)) for k, v in golden.items() if ours.get(k) != v}
    assert not mismatched, "\n".join(
        f"{k}: compiler={v[0]} ours={v[1]}" for k, v in sorted(mismatched.items()))
    assert len(golden) >= 150


def test_demo_orders_spot_checks():
    """A few lineage facts read straight off orders.pipelines.dsl."""
    catalog = build_catalog(corpus(
        "orders.base.dsl", "orders.entity.def.dsl", "orders.pipelines.dsl"))
    ours = our_destination_lineage(catalog)
    # `CustomerNameHash = hash(CustomerName)` in stage mask
    assert ours[("maskedOrders", "CustomerNameHash")] == ["mask.CustomerNameHash"]
    # cast in preSaveOrders, then sent on
    assert ours[("goodOrders", "orderDtStr")] == ["preSaveOrders.orderDtStr"]
    # partition expression `cast(OrderDate ...) as tbl_dt` on the hdfs destination
    assert ours[("goodOrdersHdfs", "tbl_dt")] == ["goodOrdersHDFS.tbl_dt"]


def test_large_real_pipeline_is_analysed():
    """UC-VasPipeline.dsl is the biggest real pipeline in the corpus."""
    catalog = build_catalog(corpus("mtn/ng/UC-VasPipeline.dsl"))
    assert catalog.errors == []
    assert len(catalog.edges) > 400
    destinations = catalog.tables_of(KIND_DESTINATION)
    assert destinations and all(d.columns for d in destinations)
