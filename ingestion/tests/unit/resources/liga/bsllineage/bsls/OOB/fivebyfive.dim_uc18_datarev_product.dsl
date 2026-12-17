
package base is com.mtn.fivebyfive

# Dimension cache used for joins on non-msisdn keys
Data Aggregation Package CachesPackage as
  define cache DimUc18DataRevProduct as
    Attributes are
      product_id: String
    cache KEY IS product_id
  end
end
