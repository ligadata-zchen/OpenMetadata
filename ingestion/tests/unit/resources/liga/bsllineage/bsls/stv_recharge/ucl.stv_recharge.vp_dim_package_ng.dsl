package base is com.mtn.ucl.stv_recharge

Data Aggregation Package UsageClusterPackage as
  define cache vp_dim_package_ng as
    Attributes are
      package_group : String,
      package_cd : String
    cache KEY IS package_cd
  end
end
