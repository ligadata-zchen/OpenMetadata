package base is com.mtn.ngusagecluster

Data Aggregation Package NgUsageClusterCachesPackage as
  define cache mod_banks as
    Attributes are
        network_type: String 
      , cbn: String  
    cache KEY IS cbn
  end
end
