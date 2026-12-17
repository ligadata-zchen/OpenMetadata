package base is com.mtn.ngusageclustercreditcall

Data Aggregation Package UsageClustercreditcallCachesPackage as
  define cache vp_da_classification_grp as
    Attributes are
        da_id: String 
     -- , package_group: String 
    cache KEY IS da_id
  end
end
