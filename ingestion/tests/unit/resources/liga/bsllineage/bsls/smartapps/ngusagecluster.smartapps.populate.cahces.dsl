package base is com.mtn.ngusagecluster

Data Aggregation Package NgUsageClusterCachesPackage as

  # Populate mod_banks
  define schema mod_banks_schema as
        network_type: String 
      , cbn: String  
  end
  
  define fs origin mod_banks_lz as
    json config mod_banks_schema_config as
      "schemaName": "mod_banks_schema"
      "formatInfo": {"fmt":"parquet"}
      "dataFolders" : ["/app/hive/warehouse/uc_caches.db/mod_banks_cache"]
    end
  end

  define schema vp_dim_package_ng_schema as
        package_group: String 
      , package_cd: String  
  end
  
  define fs origin vp_dim_package_ng_lz as
    json config vp_dim_package_ng_schema_config as
      "schemaName": "vp_dim_package_ng_schema"
      "formatInfo": {"fmt":"parquet"}
      "dataFolders" : ["/app/hive/warehouse/uc_caches.db/vp_dim_package_ng_cache"]
    end
  end

  # define schema vas_anti_join1_schema as
  #     #   vas_3ppchargeamount: String
  #     # , ma_da_amount_enrich: Double
  #     # , scapv2_spi1: String
  #       msisdn_key: Long 
  #     , msisdn_vas_3pptxnid_key: String 
  # end
  
  # define fs origin vas_anti_join1_lz as
  #   json config vas_anti_join1_schema_config as
  #     "schemaName": "vas_anti_join1_schema"
  #     "formatInfo": {"fmt":"parquet"}
  #     "dataFolders" : ["/app/hive/warehouse/uc_caches.db/vas_anti_join/tbl_dt={{DATA_DATE}}"]
  #   end
  # end

  define schema vas_anti_join_schema as
      #   vas_chargeamount: String
      # , ma_da_amount_enrich: Double
      # , scapv2_spi1: String
        msisdn_key: Long 
      , msisdn_vas_3pptxnid_key: String 
  end
  
  define fs origin vas_anti_join_lz as
    json config vas_anti_join_schema_config as
      "schemaName": "vas_anti_join_schema"
      "formatInfo": {"fmt":"parquet"}
      "dataFolders" : ["/app/hive/warehouse/uc_caches.db/vas_anti_join/tbl_dt={{DATA_DATE}}"]
    end
  end

  # POPULATE CACHE com.mtn.ngusagecluster.NgUsageClusterCachesPackage.vas_anti_join1 FROM ORIGIN vas_anti_join1_lz where regexMatch(toStr("STV"), scapv2_spi1) and ma_da_amount_enrich = 0.0 and msisdn_key not in (2349162059672,2347075479951) and toDouble(vas_3ppchargeamount) > 0.0
  # POPULATE CACHE com.mtn.ngusagecluster.NgUsageClusterCachesPackage.vas_anti_join2 FROM ORIGIN vas_anti_join2_lz where regexMatch(toStr("STV"), scapv2_spi1) and ma_da_amount_enrich = 0.0 and msisdn_key not in (2349162059672,2347075479951) and toDouble(vas_chargeamount) > 0.0
  # POPULATE CACHE com.mtn.ngusagecluster.NgUsageClusterCachesPackage.vas_anti_join1 FROM ORIGIN vas_anti_join1_lz
  POPULATE CACHE com.mtn.ngusagecluster.NgUsageClusterCachesPackage.vas_anti_join FROM ORIGIN vas_anti_join_lz
  POPULATE CACHE com.mtn.ngusagecluster.NgUsageClusterCachesPackage.vp_dim_package_ng FROM ORIGIN vp_dim_package_ng_lz
  POPULATE CACHE com.mtn.ngusagecluster.NgUsageClusterCachesPackage.mod_banks FROM ORIGIN mod_banks_lz

end
