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
#  Copied from ligameta-poc/tests/bsllineage/test_bsl.py by scripts/liga/sync_from_poc.py; edit the POC and re-sync.
"""Lineage for the constructs BSL added on top of the DI DSL it forked from.

Each test names the grammar rule it covers, so a future grammar change that
removes one fails here rather than silently dropping lineage.
"""
from .conftest import build, sources_of


POPULATE = """
package base is com.example
Data Aggregation Package Pop as
  define schema CustSchema as
    ROW_ID: String
    CUST_NAME: String
  end
  define fs origin custLz as
    json config custCfg as
      schemaName: CustSchema
      lzFolders: ["/data/in/cust/"]
    end
  end
  define cache CustCache based on schema CustSchema
  POPULATE CACHE CustCache FROM ORIGIN custLz
end
"""

ENTITY_UPDATE = """
package base is com.example
Data Aggregation Package Upd as
  define schema CustSchema as
    ROW_ID: String
    CUST_NAME: String
    AMOUNT: Double
  end
  define entity CustEntity as
    Parameters are cust_id:String, cust_name:String, amount:Double
    Primary key is cust_id
  end
  update entity CustEntity from schema CustSchema
    using parameters (cust_name = CUST_NAME, amount = AMOUNT)
  where cust_id == ROW_ID
  16 WAY HASH PARTITION OF ROW_ID
end
"""

WINDOW = """
package base is com.example
Data Aggregation Package Win as
  define entity SiteEntity as
    Parameters are cgi:String, events:Long, day_events:Long
    Primary key is cgi
    lazy day_rnk = row_number() over (order by day_events desc)
    lazy ev_tot  = sum(events) over (partition by cgi order by cgi desc)
  end
end
"""

JOINED = """
package base is com.example
Data Aggregation Package Joined as
  define entity SiteEntity as
    Parameters are cgi:String, events:Long
    Primary key is cgi
    table attribute Usage from SiteEntity left join Other on (SiteEntity.cgi == Other.cgi) as
      attribute hits = count of events
    end
  end
end
"""


def test_data_aggregation_package_is_recognised():
    """`Data Aggregation Package` - BSL widened `Data Integration Package`."""
    catalog = build(POPULATE)
    assert "com.example.Pop" in catalog.packages


def test_populate_cache_links_origin_columns_to_the_cache():
    """cachePopulateStmt: `POPULATE CACHE c FROM ORIGIN o`."""
    catalog = build(POPULATE)
    assert sources_of(catalog, "CustCache", "CUST_NAME") == ["custLz.CUST_NAME"]
    assert sources_of(catalog, "CustCache", "ROW_ID") == ["custLz.ROW_ID"]


def test_populate_cache_does_not_copy_origin_system_columns():
    """The `_fs_*` bookkeeping attributes are not part of the feed."""
    catalog = build(POPULATE)
    cache = catalog.find_table("CustCache", "cache")
    assert not [c for c in cache.columns if c.startswith("_fs_")]


def test_top_level_entity_update_maps_schema_columns_onto_parameters():
    """topLvlEntityUpdStmt: `update entity E from schema S using parameters (...)`."""
    catalog = build(ENTITY_UPDATE)
    assert sources_of(catalog, "CustEntity", "cust_name") == ["CustSchema.CUST_NAME"]
    assert sources_of(catalog, "CustEntity", "amount") == ["CustSchema.AMOUNT"]


def test_entity_update_records_its_hash_partitioning():
    catalog = build(ENTITY_UPDATE)
    entity = catalog.find_table("CustEntity", "entity")
    assert "16" in entity.properties["updatePartitioning"]


def test_window_function_reads_its_argument_and_partition_key():
    """windowFuncExpr names columns with bare identifierOrKW, not scopedIdentifier."""
    catalog = build(WINDOW)
    assert sources_of(catalog, "SiteEntity", "ev_tot") == [
        "SiteEntity.cgi", "SiteEntity.events"]


def test_window_function_with_no_arguments_reads_its_order_key():
    catalog = build(WINDOW)
    assert sources_of(catalog, "SiteEntity", "day_rnk") == ["SiteEntity.day_events"]


def test_entity_collection_records_its_join():
    """fromEntityCollectionDef / joinClause: `table attribute X from A left join B on (...)`."""
    catalog = build(JOINED)
    usage = catalog.find_table("SiteEntity.Usage", "entityTable")
    assert usage.properties["join"]["type"] == "left"
    assert usage.properties["join"]["table"] == "Other"


def test_entity_collection_attribute_resolves_against_the_parent_entity():
    catalog = build(JOINED)
    assert sources_of(catalog, "SiteEntity.Usage", "hits") == ["SiteEntity.events"]
