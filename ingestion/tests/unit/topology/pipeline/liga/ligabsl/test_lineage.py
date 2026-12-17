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
#  Copied from ligameta-poc/tests/bsllineage/test_lineage.py by scripts/liga/sync_from_poc.py; edit the POC and re-sync.
"""Column lineage through stages, caches, segments, entities and the DAG."""
from .conftest import build, sources_of

from metadata.ingestion.source.pipeline.ligabsl.engine.model import (KIND_DESTINATION, KIND_ENTITY, KIND_ORIGIN,
                              KIND_PIPELINE, KIND_SEGMENT, KIND_STAGE, ColumnRef)

PREAMBLE = """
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

  define schema PmSchema as
    product: String
    baseCost: Double
  end

  define cache ProductMaster based on schema PmSchema

  define fs origin ordersLZ as
    json config c1 as
      schemaName: OrdersSchema
      formatInfo: {fmt: CSV, columnDelim: ","}
    end
  end

  define fs destination goodOrders as
    json config c2 as
      saveDataFolder: "/data/out/"
    end
  end
"""

DAG = """
    define dag as
      define flow control as
        pipeline starts @ src and ends @ final
        src: -> work -> saveOut -> final
      end
      define exception handling as
        when @anyException then -> @ignore
      end
    end dag
"""


def pipeline(stage_body, dag=DAG):
    """Wrap stage statements in a complete, valid pipeline."""
    return f"""{PREAMBLE}
  define event pipeline P as
    define stages as
      origins src: read from ordersLZ
      stage work:
{stage_body}
      destination saveOut: send to destination goodOrders
      stage final:
    end stages
{dag}
  end
end
"""


def test_origin_columns_flow_into_the_stage_and_destination():
    catalog = build(pipeline("        x = Sales"))
    assert sources_of(catalog, "src", "Sales") == ["ordersLZ.Sales"]
    assert sources_of(catalog, "work", "x") == ["src.Sales"]
    assert sources_of(catalog, "goodOrders", "x") == ["work.x"]
    # untouched attributes reach the destination straight from the origins stage
    assert sources_of(catalog, "goodOrders", "OrderID") == ["src.OrderID"]


def test_expression_lineage_lists_every_input():
    catalog = build(pipeline("        total = cast(Sales to Double) * Quantity"))
    assert sources_of(catalog, "work", "total") == ["src.Quantity", "src.Sales"]


def test_function_call_reads_arguments_not_the_function_name():
    catalog = build(pipeline('        masked = SimpleFuncs.hash(CustomerName, "salt")'))
    assert sources_of(catalog, "work", "masked") == ["src.CustomerName"]


def test_rename_creates_a_new_column_and_retires_the_old_one():
    catalog = build(pipeline("        rename Profit to profitAmt"))
    assert sources_of(catalog, "work", "profitAmt") == ["src.Profit"]
    dest = catalog.find_table("goodOrders", KIND_DESTINATION)
    assert dest.column("profitAmt") is not None
    assert dest.column("Profit") is None


def test_remove_drops_the_column_from_the_destination():
    catalog = build(pipeline("        remove attributes CustomerName, Quantity"))
    dest = catalog.find_table("goodOrders", KIND_DESTINATION)
    assert dest.column("CustomerName") is None
    assert dest.column("Quantity") is None
    assert dest.column("OrderID") is not None


def test_local_attributes_do_not_reach_the_destination():
    catalog = build(pipeline("        local tmp = Quantity * 2\n        kept = Quantity"))
    dest = catalog.find_table("goodOrders", KIND_DESTINATION)
    assert dest.column("tmp") is None
    assert dest.column("kept") is not None
    stage = catalog.find_table("work", KIND_STAGE)
    assert stage.column("tmp").local


def test_split_derives_every_target_from_the_source():
    catalog = build(pipeline(
        '        split jsonBlob using delimiter " " AND create p0@0:String, p1@1:Int'))
    assert sources_of(catalog, "work", "p0") == ["src.jsonBlob"]
    assert sources_of(catalog, "work", "p1") == ["src.jsonBlob"]
    assert catalog.find_table("work", KIND_STAGE).column("p1").data_type == "Int"


def test_json_extract_derives_from_the_source_attribute():
    catalog = build(pipeline("""
        extract json attributes
          fname @ /name/first,
          zip: int @ /addresses[0]/zipCode
        from jsonBlob"""))
    assert sources_of(catalog, "work", "fname") == ["src.jsonBlob"]
    assert sources_of(catalog, "work", "zip") == ["src.jsonBlob"]
    assert catalog.find_table("work", KIND_STAGE).column("zip").data_type == "int"


def test_json_single_attribute_reads_the_named_attribute():
    catalog = build(pipeline(
        "        zipCode = json attribute:int @jsonBlob/addresses[0]/zipCode"))
    assert sources_of(catalog, "work", "zipCode") == ["src.jsonBlob"]


def test_cast_statement_keeps_lineage_and_records_the_type():
    catalog = build(pipeline("        convert Sales to Double"))
    stage = catalog.find_table("work", KIND_STAGE)
    assert stage.column("Sales").data_type == "Double"
    assert sources_of(catalog, "work", "Sales") == ["src.Sales"]


def test_cache_select_reads_projected_and_filter_columns():
    catalog = build(pipeline(
        "        basePrice = select baseCost * 100 from ProductMaster "
        "where product == OrderID"))
    assert sources_of(catalog, "work", "basePrice") == [
        "ProductMaster.baseCost", "ProductMaster.product", "src.OrderID"]


def test_cache_select_mixes_in_pipeline_attributes():
    catalog = build(pipeline(
        "        ratio = select (baseCost/Quantity)*100 from ProductMaster "
        "where product == OrderID"))
    assert sources_of(catalog, "work", "ratio") == [
        "ProductMaster.baseCost", "ProductMaster.product",
        "src.OrderID", "src.Quantity"]


def test_cache_object_then_field_access():
    catalog = build(pipeline("""
        local prod = select cache object from ProductMaster where product == OrderID
        price = prod.baseCost * 100"""))
    assert sources_of(catalog, "work", "price") == ["ProductMaster.baseCost"]


def test_conditional_branches_are_both_analysed():
    catalog = build(pipeline("""
        if Quantity > 10 then
          flag = Sales
        else
          flag = CustomerName
        end"""))
    assert sources_of(catalog, "work", "flag") == ["src.CustomerName", "src.Sales"]


def test_case_statement_collects_all_when_branches():
    catalog = build(pipeline("""
        case
          when Quantity > 10 then msg = Sales
          when Quantity > 5 then msg = CustomerName
          else msg = OrderID
        end"""))
    assert sources_of(catalog, "work", "msg") == [
        "src.CustomerName", "src.OrderID", "src.Sales"]


def test_validate_becomes_a_boolean_column_with_lineage():
    catalog = build(pipeline("        validate qtyCheck as Quantity > 0"))
    stage = catalog.find_table("work", KIND_STAGE)
    assert stage.column("qtyCheck").data_type == "Boolean"
    assert sources_of(catalog, "work", "qtyCheck") == ["src.Quantity"]


def test_accumulating_assignment_includes_the_previous_value():
    catalog = build(pipeline("        running = Quantity\n        running += Profit"))
    assert sources_of(catalog, "work", "running") == ["src.Profit", "src.Quantity"]


def test_send_list_aliases_become_stage_attributes_and_destination_columns():
    catalog = build(pipeline(
        "        x = Sales",
        dag=DAG).replace(
        "destination saveOut: send to destination goodOrders",
        "destination saveOut: send x as salesOut, OrderID to destination goodOrders"))
    assert sources_of(catalog, "saveOut", "salesOut") == ["work.x"]
    assert sources_of(catalog, "goodOrders", "salesOut") == ["saveOut.salesOut"]


def test_destination_schema_limits_the_columns_written():
    catalog = build(f"""{PREAMBLE}
  define schema NarrowSchema as
    OrderID: String
    Sales: String
  end

  define fs destination narrow as
    json config c3 as
      schemaName: NarrowSchema
      saveDataFolder: "/data/narrow/"
    end
  end

  define event pipeline P as
    define stages as
      origins src: read from ordersLZ
      stage work:
        x = Sales
      destination saveOut: send to destination narrow
      stage final:
    end stages
{DAG}
  end
end
""")
    dest = catalog.find_table("narrow", KIND_DESTINATION)
    assert dest.column("OrderID") is not None
    assert dest.column("x") is None
    assert dest.column("Quantity") is None


def test_branch_to_stage_carries_attributes_to_the_branch_targets():
    catalog = build(f"""{PREAMBLE}
  define event pipeline P as
    define stages as
      origins src: read from ordersLZ
      stage router:
        branch to stage
          when Quantity > 10 then to stage big
          else stage small
        end
      stage big:
        size = Sales
      stage small:
        size = OrderID
      stage merge:
        label = size
      destination saveOut: send to destination goodOrders
      stage final:
    end stages

    define dag as
      define flow control as
        pipeline starts @ src and ends @ final
        src: -> router
        (big, small): -> merge -> saveOut -> final
      end
      define exception handling as
        when @anyException then -> @ignore
      end
    end dag
  end
end
""")
    assert sources_of(catalog, "big", "size") == ["src.Sales"]
    assert sources_of(catalog, "merge", "label") == ["big.size", "small.size"]
    assert catalog.diagnostics == []


def test_pipeline_segment_inputs_and_outputs_are_wired():
    catalog = build(f"""{PREAMBLE}
  define pipeline segment enrich as
    requires ProdID:String, SalesIn:String
    salesX = SalesIn
    tag = ProdID
    select salesX, tag
  end

  define event pipeline P as
    define stages as
      origins src: read from ordersLZ
      stage work:
        process enrich with ProdID = OrderID, SalesIn = Sales
          returns salesX as salesOut, tag as tagOut
      destination saveOut: send to destination goodOrders
      stage final:
    end stages
{DAG}
  end
end
""")
    segment = catalog.find_table("enrich", KIND_SEGMENT)
    assert segment is not None
    assert sources_of(catalog, "enrich", "ProdID") == ["src.OrderID"]
    assert sources_of(catalog, "enrich", "salesX") == ["enrich.SalesIn"]
    assert sources_of(catalog, "work", "salesOut") == ["enrich.salesX"]
    assert sources_of(catalog, "goodOrders", "tagOut") == ["work.tagOut"]


def test_entity_update_binds_pipeline_attributes_to_entity_parameters():
    catalog = build(f"""{PREAMBLE}

  define entity Product as
    primary key is productID:String
    Parameters are city:String, qty:Int
    Attributes are totalQty as sum(qty)
    json config cfg as
      totalPartitions: 1
    end
  end

  define event pipeline P as
    define stages as
      origins src: read from ordersLZ
      stage work:
        prodInst = create or select entity Product where productID == OrderID
        update prodInst using parameters (city = CustomerName, qty = Quantity)
      destination saveOut: send to destination goodOrders
      stage final:
    end stages
{DAG}
  end
end
""")
    assert sources_of(catalog, "Product", "productID") == ["src.OrderID"]
    assert sources_of(catalog, "Product", "city") == ["src.CustomerName"]
    assert sources_of(catalog, "Product", "qty") == ["src.Quantity"]
    # entity attribute -> parameter lineage still holds
    assert sources_of(catalog, "Product", "totalQty") == ["Product.qty"]


def test_table_lineage_rolls_column_edges_up():
    catalog = build(pipeline("        x = Sales"))
    pairs = {(e["from"].split(".")[-1], e["to"].split(".")[-1])
             for e in catalog.table_lineage()}
    assert ("ordersLZ", "src") in pairs
    assert ("work", "goodOrders") in pairs


def test_upstream_walks_back_to_the_origin():
    catalog = build(pipeline("        total = cast(Sales to Double) * Quantity"))
    dest = catalog.find_table("goodOrders", KIND_DESTINATION)
    origins = catalog.upstream(ColumnRef(dest.key, "total"), {KIND_ORIGIN})
    assert sorted(r.column for r in origins) == ["Quantity", "Sales"]


def test_pipeline_records_its_stage_order():
    catalog = build(pipeline("        x = Sales"))
    pl = catalog.find_table("P", KIND_PIPELINE)
    assert pl.properties["order"] == ["src", "work", "saveOut", "final"]
    assert pl.subtype == "event"


def test_unknown_attribute_is_reported_as_a_warning():
    catalog = build(pipeline("        x = NoSuchAttribute"))
    messages = [d.message for d in catalog.diagnostics]
    assert any("NoSuchAttribute" in m for m in messages), messages
    assert catalog.errors == []
