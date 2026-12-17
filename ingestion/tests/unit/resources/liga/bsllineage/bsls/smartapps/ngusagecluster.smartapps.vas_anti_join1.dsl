package base is com.mtn.ngusagecluster

Data Aggregation Package NgUsageClusterCachesPackage as
  define cache vas_anti_join1 as
    Attributes are
      #   vas_3ppchargeamount: String
      # , ma_da_amount_enrich: Double
      # , scapv2_spi1: String
      , msisdn_key: Long 
      # , vas_3pptxnid: String  
      , msisdn_vas_3pptxnid_key: String  
    cache KEY IS msisdn_vas_3pptxnid_key
  end
end
