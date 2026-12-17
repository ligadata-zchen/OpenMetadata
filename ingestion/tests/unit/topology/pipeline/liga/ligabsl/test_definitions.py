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
#  Copied from ligameta-poc/tests/bsllineage/test_definitions.py by scripts/liga/sync_from_poc.py; edit the POC and re-sync.
"""Package / table / column extraction."""
from .conftest import build, column_names

from metadata.ingestion.source.pipeline.ligabsl.engine.model import (KIND_CACHE, KIND_DESTINATION, KIND_ENTITY,
                              KIND_ENTITY_TABLE, KIND_ORIGIN, KIND_SCHEMA)


def test_package_fqn_combines_base_and_package_name(sample_catalog):
    fqns = set(sample_catalog.packages)
    assert "com.example.Demo" in fqns


def test_schema_columns_types_and_primary_key(sample_catalog):
    schema = sample_catalog.find_table("ProductMasterSchema", KIND_SCHEMA)
    assert [c.name for c in schema.columns.values()] == ["product", "baseCost", "category"]
    assert schema.column("baseCost").data_type == "Double"
    assert schema.column("product").primary_key


def test_sparse_schema_keeps_ordinals():
    catalog = build("""
define schema Sparse as
  OrderID@1: String
  OrderDate@5: LocalDate with format "yyyy-MM-dd"
  Sales@11: String
end
""")
    schema = catalog.find_table("Sparse", KIND_SCHEMA)
    assert schema.column("OrderID").ordinal == 1
    assert schema.column("OrderDate").ordinal == 5
    assert schema.column("Sales").ordinal == 11
    assert "yyyy-MM-dd" in schema.column("OrderDate").description


def test_schema_level_primary_key_marks_columns():
    catalog = build("""
define schema S as
  a: String
  b: Int
  schema constraint primary key is a
end
""")
    schema = catalog.find_table("S", KIND_SCHEMA)
    assert schema.column("a").primary_key
    assert not schema.column("b").primary_key


def test_origin_gets_schema_columns_plus_fs_system_columns(sample_catalog):
    names = column_names(sample_catalog, KIND_ORIGIN, "ordersLZ")
    assert "OrderID" in names and "Quantity" in names
    for implicit in ("_fs_fileName", "_fs_filePos", "_rec_msgSrcName"):
        assert implicit in names, f"{implicit} missing from origin columns"


def test_origin_config_is_captured(sample_catalog):
    origin = sample_catalog.find_table("ordersLZ", KIND_ORIGIN)
    config = origin.properties["config"]
    assert config["schemaName"] == "OrdersSchema"
    assert config["formatInfo"]["columnDelim"] == ","
    assert config["lzFolders"] == ["/data/in/orders/"]
    assert origin.subtype == "fs"


def test_destination_select_list_defines_columns():
    catalog = build("""
Data Integration Package Demo as
  define fs destination rejects as
    use this destination for rejected data
    select _sys_origName as origName, _sys_errorInfo as errorInfo
    json config c as
      saveDataFolder: "/tmp/rejects/"
    end
  end
end
""")
    dest = catalog.find_table("rejects", KIND_DESTINATION)
    assert sorted(dest.columns) == ["errorinfo", "origname"]
    assert dest.properties["rejectDestination"] is True


def test_reserved_word_as_a_name_is_reported_not_crashed():
    """`PM` is the am/pm lexer token, so it cannot name a schema."""
    catalog = build("""
define schema PM as
  a: String
end
""")
    assert catalog.errors


def test_cache_from_schema_and_inline_attributes():
    catalog = build("""
Data Integration Package Demo as
  define schema ProdMaster as
    product: String
    baseCost: Double
  end
  define cache FromSchema based on schema ProdMaster
  define cache Inline as
    Attributes are category:String, name:String, product:String
    cache key is product
  end
end
""")
    assert column_names(catalog, KIND_CACHE, "FromSchema") == ["baseCost", "product"]
    inline = catalog.find_table("Inline", KIND_CACHE)
    assert inline.column("product").primary_key
    assert inline.properties["cacheKey"] == ["product"]


def test_schema_and_cache_with_the_same_name_stay_separate(sample_catalog):
    """lineage.simple.01.dsl relies on this; identity is kind + fqn."""
    catalog = build("""
Data Integration Package Demo as
  define schema Dup as
    a: String
  end
  define cache Dup based on schema Dup
end
""")
    schema = catalog.find_table("Dup", KIND_SCHEMA)
    cache = catalog.find_table("Dup", KIND_CACHE)
    assert schema is not None and cache is not None
    assert schema.key != cache.key
    assert schema.fqn == cache.fqn


def test_entity_parameters_keys_partitions_and_table_attributes():
    catalog = build("""
package base is com.example
entity package ed as
  define entity Product as
    partitioned by date using snapshotDate:LocalDate
    primary key is productID:String
    Parameters are city:String, profit:Float, quantity:Int
    Attributes are distCities as distinct city where profit > 1.0,
                  sumProfit as sum(profit)
    table attribute byCity with primary key (city) as
      Attributes are cnt as count(*), qty as sum(quantity)
    end
    json config cfg as
      totalPartitions: 12
    end
  end
end
""")
    entity = catalog.find_table("Product", KIND_ENTITY)
    assert entity.column("city").description == "parameter"
    assert entity.column("productID").primary_key
    assert entity.properties["partitionBy"] == ["snapshotDate"]
    assert "distCities" in [c.name for c in entity.columns.values()]

    sub = catalog.find_table("Product.byCity", KIND_ENTITY_TABLE)
    assert sub is not None
    assert sub.parent == entity.key
    assert sub.column("city").primary_key
    assert sorted(c.name for c in sub.columns.values()) == ["city", "cnt", "qty"]


def test_entity_attribute_lineage_points_at_parameters():
    catalog = build("""
package base is com.example
entity package ed as
  define entity Product as
    primary key is productID:String
    Parameters are city:String, profit:Float
    Attributes are distCities as distinct city where profit > 1.0
    json config cfg as
      totalPartitions: 1
    end
  end
end
""")
    entity = catalog.find_table("Product", KIND_ENTITY)
    sources = {e.source.column for e in catalog.edges
               if e.target.column == "distCities" and e.target.table == entity.key}
    assert sources == {"city", "profit"}
