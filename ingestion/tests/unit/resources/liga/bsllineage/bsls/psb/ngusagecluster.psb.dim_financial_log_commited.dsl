package base is com.mtn.ngusagecluster

Data Aggregation Package NgUsageClusterCachesPackage as
  define cache dim_financial_log_commited as
    Attributes are
        instruct_hdr_fid: String 
      , hdr_type: String 
      , status_code: String 
    cache KEY IS instruct_hdr_fid
  end
end
