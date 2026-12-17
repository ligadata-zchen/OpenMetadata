package base is com.mtn.ucl.vas

Data Aggregation Package UsageClusterPackage as
  define cache vp_roaming_lookup as
    Attributes are
      mcc_mnc_mgt : String,
      country : String,
      operator : String
    cache KEY IS mcc_mnc_mgt
  end
end
