package base is com.mtn.ngusageclusterextravaluerenewal

Data Aggregation Package UsageClusterExtraValueRenewalBasePackage  as
  define cache cs18_wallet_types as
    Attributes are
      da_id: String
      , wallet_type: String
    cache KEY IS da_id
  end
end
