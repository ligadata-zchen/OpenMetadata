package base is com.mtn.ucl.vas

Data Aggregation Package UsageClusterPackage as
  define cache vp_mod_banks as
    Attributes are
      cbn : String,
      bank_code : String,
      bank_name : String
    cache KEY IS cbn
  end
end
