package base is com.mtn.ngusageclustercreditcall

Data Aggregation Package UsageClustercreditcallCachesPackage as
  define cache vp_dim_package_ng as
    Attributes are
      package_cd: String 
      , package_group: String 
    cache KEY IS package_cd
  end
end
