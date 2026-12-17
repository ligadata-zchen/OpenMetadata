package base is com.mtn.ucl.oob_gprs

Data Aggregation Package UsageClusterPackage as
  define cache vp_da_classification_grp as
    Attributes are
      da_id : String,
      billing_traffic : String
    cache KEY IS da_id
  end
end
