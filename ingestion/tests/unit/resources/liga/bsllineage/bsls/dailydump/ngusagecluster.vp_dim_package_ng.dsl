package base is com.mtn.ngusagecluster

Data Aggregation Package UsageClusterBasePackage as
  define cache vp_dim_package_ng as
    Attributes are
      package_cd: String 
      , package_group: String 
    cache KEY IS package_cd
  end
end
