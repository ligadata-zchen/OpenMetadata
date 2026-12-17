package base is com.mtn.ngusageclusterextravaluerenewal

#extravaluerenewal
Data Aggregation Package UsageClusterExtraValueRenewalBasePackage as
  define cache vp_dim_package_ng as
    Attributes are
      package_cd: String 
      , package_group: String 
    cache KEY IS package_cd
  end
end
