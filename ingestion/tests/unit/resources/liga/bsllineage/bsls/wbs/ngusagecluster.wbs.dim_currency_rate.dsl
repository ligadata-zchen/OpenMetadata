package base is com.mtn.ngusagecluster

Data Aggregation Package NgUsageClusterCachesPackage as
  define cache dim_currency_rate as
    Attributes are
        rate_key: String 
      , rate: Double 
    cache KEY IS rate_key
  end
end
