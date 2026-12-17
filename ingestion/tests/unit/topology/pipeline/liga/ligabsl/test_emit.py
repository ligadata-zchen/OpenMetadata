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
#  Copied from ligameta-poc/tests/bsllineage/test_emit.py by scripts/liga/sync_from_poc.py; edit the POC and re-sync.
"""Output shapes: native JSON, the OpenMetadata payload and stage collapsing."""
import json

from .conftest import build

from metadata.ingestion.source.pipeline.ligabsl.engine.emit import (collapse_stage_lineage, om_data_type, to_json_dict,
                             to_openmetadata)
from metadata.ingestion.source.pipeline.ligabsl.engine.model import KIND_STAGE


def test_native_json_is_serialisable_and_has_no_parse_tree_leakage(sample_catalog):
    text = json.dumps(to_json_dict(sample_catalog))
    doc = json.loads(text)
    assert {"packages", "tables", "columnLineage", "tableLineage", "diagnostics"} <= set(doc)
    assert doc["tables"] and doc["columnLineage"]
    for table in doc["tables"]:
        assert "_selectCtx" not in table.get("properties", {})
        assert "_attribExprs" not in table.get("properties", {})


def test_native_json_edges_name_both_ends(sample_catalog):
    doc = to_json_dict(sample_catalog)
    edge = doc["columnLineage"][0]
    assert edge["from"].endswith("." + edge["fromColumn"])
    assert edge["toTable"] and edge["toTableId"].count(":") == 1


def test_openmetadata_payload_shape(sample_catalog):
    doc = to_openmetadata(sample_catalog, service="di", database="dsl")
    assert doc["service"] == "di"
    # the sample's origin and destination both name folders, so both are
    # containers in the storage service
    assert {c["name"] for c in doc["containers"]} == {"ordersLZ", "goodOrders"}
    assert [p["name"] for p in doc["pipelines"]] == ["OrdersPipeline"]
    # the keyword form also publishes the DSL's own objects
    schema = doc["databaseSchemas"][0]
    assert schema["name"] == "com_example_Demo"          # dots are not FQN-safe
    assert schema["displayName"] == "com.example.Demo"
    assert {"ProductMaster", "OrdersSchema"} <= {t["name"] for t in doc["tables"]}

    orders = next(c for c in doc["containers"] if c["name"] == "ordersLZ")
    columns = {c["name"]: c for c in orders["columns"]}
    assert columns["Quantity"]["dataType"] == "INT"
    assert columns["Profit"]["dataType"] == "DOUBLE"
    assert columns["Quantity"]["ordinalPosition"] >= 1
    assert orders["prefix"] == "/data/in/orders/"
    assert orders["sourceUrl"].endswith("#L" + str(
        sample_catalog.find_table("ordersLZ", "origin").location.line))


def test_openmetadata_excludes_stage_tables_by_default(sample_catalog):
    doc = to_openmetadata(sample_catalog)
    assert all(t["dslKind"] != KIND_STAGE for t in doc["tables"])
    with_stages = to_openmetadata(sample_catalog, include_stages=True)
    assert any(t["dslKind"] == KIND_STAGE for t in with_stages["tables"])


def test_openmetadata_fqns_are_unique_even_when_names_clash():
    catalog = build("""
package base is com.example
Data Integration Package Demo as
  define schema Dup as
    a: String
  end
  define cache Dup based on schema Dup
end
""")
    doc = to_openmetadata(catalog)
    fqns = [t["fullyQualifiedName"] for t in doc["tables"]]
    assert len(fqns) == len(set(fqns)), fqns
    assert any(f.endswith("Dup_cache") for f in fqns)
    assert all('"' not in f for f in fqns)               # no quoting needed


def test_openmetadata_lineage_between_containers_keeps_column_mappings(sample_catalog):
    """Containers carry a dataModel, so their columns can be addressed too.

    Column detail used to be dropped for any edge with a container endpoint,
    which silently lost it for exactly the storage -> database hop the catalog
    is most often asked about.
    """
    doc = to_openmetadata(collapse_stage_lineage(sample_catalog))
    edge = next(e for e in doc["lineage"]
                if e["fromEntity"].endswith("ordersLZ")
                and e["toEntity"].endswith("goodOrders"))
    assert edge["fromType"] == edge["toType"] == "container"
    assert edge["columnsLineage"], "container edge lost its column mappings"
    assert edge["pipelines"] == ["OrdersPipeline"]
    for mapping in edge["columnsLineage"]:
        assert mapping["fromColumns"] and mapping["toColumn"]


def test_openmetadata_lineage_between_tables_carries_column_mappings():
    """Both ends in the database service: the column mapping is kept."""
    catalog = build("""
package base is com.example
Data Integration Package Demo as
  define schema S as
    OrderID: String
    Sales: String
    Quantity: Int
  end
  define jdbc origin src as
    json config c1 as
      "schemaName": "S"
      "connName": "db:jdbc:src"
    end
  end
  define hdfs destination warehouse as
    json config c2 as
      "tableName": "wh.orders"
      "hiveConnectionName": "db:hive:Hive_con"
    end
  end
  define event pipeline P as
    define stages as
      origins o: read from src
      stage work:
        total = Sales * Quantity
      destination d: send to destination warehouse
      stage final:
    end stages
    define dag as
      define flow control as
        pipeline starts @ o and ends @ final
        o: -> work -> d -> final
      end
      define exception handling as
        when @anyException then -> @ignore
      end
    end dag
  end
end
""")
    doc = to_openmetadata(collapse_stage_lineage(catalog))
    assert doc["containers"] == []
    edge = next(e for e in doc["lineage"] if e["toEntity"].endswith("orders"))
    assert edge["fromType"] == edge["toType"] == "table"
    mapping = {m["toColumn"].rsplit(".", 1)[1]: sorted(
        c.rsplit(".", 1)[1] for c in m["fromColumns"]) for m in edge["columnsLineage"]}
    assert mapping["OrderID"] == ["OrderID"]
    assert mapping["total"] == ["Quantity", "Sales"]


def test_collapse_stage_lineage_removes_stage_endpoints(sample_catalog):
    collapsed = collapse_stage_lineage(sample_catalog)
    for edge in collapsed.edges:
        for ref in (edge.source, edge.target):
            table = collapsed.table(ref.table)
            assert table is None or table.kind != KIND_STAGE, str(ref)
    dest = collapsed.find_table("goodOrders", "destination")
    sources = {f"{collapsed.table(e.source.table).name}.{e.source.column}"
               for e in collapsed.edges if e.target.table == dest.key
               and e.target.column == "basePrice"}
    assert sources == {"ProductMaster.baseCost", "ProductMaster.product",
                       "ordersLZ.OrderID"}


def test_type_mapping():
    assert om_data_type("String") == "STRING"
    assert om_data_type("Long") == "BIGINT"
    assert om_data_type("LocalDate") == "DATE"
    assert om_data_type("byte[]") == "ARRAY"
    assert om_data_type("com.ligadata.TestC1") == "STRUCT"
    assert om_data_type(None) == "UNKNOWN"
