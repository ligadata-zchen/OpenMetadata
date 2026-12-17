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
#  Copied from ligameta-poc/tests/bsllineage/conftest.py by scripts/liga/sync_from_poc.py; edit the POC and re-sync.
import os
import sys

import pytest

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "..", "resources", "liga", "bsllineage")
# The DSL corpus, compiler golden output and upstream grammar live in the Compiler / DIService
# checkout, not in this repo. DSL_COMPILER_REPO points at it (default: two levels above the package,
# the original monorepo layout). Tests that need it are skipped when it is missing.
REPO = os.environ.get("DSL_COMPILER_REPO") or os.path.dirname(os.path.dirname(ROOT))
CORPUS = os.path.join(REPO, "Compiler", "src", "test", "dsl")
GOLDEN = os.path.join(REPO, "DIService", "src", "main", "resources", "meta")

if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

# DSL files that are valid against the current grammar.  The remaining files
# under Compiler/src/test/dsl (demo.dims, demo.types, demo.ccn.enrichments,
# demo.eventsl, demo.ui, demo.entitity.subscriber, demo.query.tmpl, demo.cmds,
# demo.funcs, demo.entity.cell, ug.test, mtn/ng/UsageCluster,
# test.rides.adls2.entity) are design sketches using syntax the grammar does
# not define - the Scala compiler rejects them too.
#
# Not listed, and not a bug in this tool:
#   orders.pipelines.dsl - uses `partitions:` as a json config key.  BSL made
#     PARTITIONS a keyword (for `... into N partitions`) without adding it to
#     commonKeyWords/anyValidToken, so the word can no longer be an identifier.
#     Every consumer of DIDSL.g4 rejects the file, the Scala compiler included.
VALID_CORPUS = [
    "orders.base.dsl",
    "orders.entity.def.dsl",
    "orders.entity.ss.pl01.dsl",
    "orders.entity.upd.pl02.dsl",
    "hdfsTest.dsl",
    "test.cacheobj.dsl",
    "test.rejects.dsl",
    "test.rides.adls2.entity.p1.dsl",
    "test.rides.adls2.entity.p2.dsl",
    "mtn/gprs_ma/gprs_ma.dsl",
    "mtn/ng/UC-VasPipeline.dsl",
    "mtn/ng/cache.dimCellCgi.dsl",
    "mtn/ng/cache.dimPrefix.dsl",
    "mtn/ng/cache.dimWallet.dsl",
    "mtn/ng/cache.hsdp.dsl",
]

SAMPLE_DSL = """
package base is com.example
Data Integration Package Demo as

  define schema OrdersSchema as
    OrderID: String
    Sales: String
    Quantity: Int
    Profit: Double
    CustomerName: String
    jsonBlob: String
  end

  define schema ProductMasterSchema as
    product: String constraint primary key
    baseCost: Double
    category: String
  end

  define cache ProductMaster based on schema ProductMasterSchema

  define fs origin ordersLZ as
    json config ordersCfg as
      schemaName: OrdersSchema
      formatInfo: {fmt: CSV, columnDelim: ","}
      lzFolders: ["/data/in/orders/"]
    end
  end

  define fs destination goodOrders as
    json config goodCfg as
      saveDataFolder: "/data/out/orders/"
      formatInfo: {fmt: CSV, columnDelim: "|"}
    end
  end

  define event pipeline OrdersPipeline as
    define stages as
      origins src: read from ordersLZ
      stage enrich:
        salesD = cast(Sales to Double)
        total = salesD * Quantity
        local tmpOnly = Quantity * 2
        rename Profit to profitAmt
        remove CustomerName
        split jsonBlob using delimiter " " AND create part0@0:String, part1@1:Int
        extract json attributes
          fname @ /name/first,
          lname @ /name/last
        from jsonBlob
        basePrice = select baseCost * 100 from ProductMaster where product == OrderID
      destination saveOut: send to destination goodOrders
      stage final:
    end stages

    define dag as
      define flow control as
        pipeline starts @ src and ends @ final
        src: -> enrich -> saveOut -> final
      end
      define exception handling as
        when @anyException then -> @ignore
      end
    end dag
  end
end
"""


@pytest.fixture(scope="session")
def sample_catalog():
    from metadata.ingestion.source.pipeline.ligabsl.engine.build import build_catalog_from_text
    return build_catalog_from_text([("sample.dsl", SAMPLE_DSL)])


def build(text, name="inline.dsl"):
    """Build a catalog from one inline DSL string."""
    from metadata.ingestion.source.pipeline.ligabsl.engine.build import build_catalog_from_text
    return build_catalog_from_text([(name, text)])


def sources_of(catalog, table_name, column):
    """Names of the columns feeding `table.column`, as `table.column` strings."""
    out = []
    for edge in catalog.edges:
        target = catalog.table(edge.target.table)
        if target is None or target.name != table_name:
            continue
        if edge.target.column.lower() != column.lower():
            continue
        source = catalog.table(edge.source.table)
        source_name = source.name if source else edge.source.table
        out.append(f"{source_name}.{edge.source.column}")
    return sorted(out)


def column_names(catalog, kind, name):
    table = catalog.find_table(name, kind)
    assert table is not None, f"no {kind} named {name}"
    return sorted(c.name for c in table.columns.values())


HAVE_COMPILER = os.path.isdir(CORPUS)
_NEEDS_COMPILER = {
    "test_corpus.py": None,                       # whole module
    "test_parse.py": {"test_valid_corpus_parses_without_errors", "test_aspirational_files_are_rejected",
                      "test_input_the_parser_stops_early_on_is_reported", "test_generated_grammar_matches_upstream"},
}


def pytest_collection_modifyitems(config, items):
    if HAVE_COMPILER:
        return
    here = os.path.dirname(os.path.abspath(__file__))
    skip = pytest.mark.skip(reason=f"needs the Compiler checkout ({CORPUS} not found; set DSL_COMPILER_REPO)")
    for item in items:
        path = str(item.path)
        if os.path.dirname(path) != here:         # this hook sees every collected item
            continue
        names = _NEEDS_COMPILER.get(os.path.basename(path), ())
        if names is None or item.originalname in names:
            item.add_marker(skip)
