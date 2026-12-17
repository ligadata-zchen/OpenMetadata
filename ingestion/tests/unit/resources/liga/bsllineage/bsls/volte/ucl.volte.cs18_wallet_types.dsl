package base is com.mtn.ucl.volte

Data Aggregation Package UsageClusterPackage as
  define cache cs18_wallet_types as
    Attributes are
      wallet_type : String,
      da_id : String
    cache KEY IS da_id
  end
end
