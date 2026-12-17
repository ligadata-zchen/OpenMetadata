package base is com.mtn.ngusageclusterextravaluerenewal

Data Aggregation Package UsageClusterExtraValueRenewalBasePackage as

  # Populate cs18_wallet_types
  define schema cs18_wallet_types_schema as
    Attributes are
      da_id: String
      , wallet_type: String
  end

  define fs origin cs18_wallet_types_lz as
    json config cs18_wallet_types_schema_config as
      "schemaName": "cs18_wallet_types_schema"
      "formatInfo": {"fmt":"parquet"}
      "dataFolders" : ["/app/hive/warehouse/uc_caches.db/cs18_wallet_types"]
    end
  end

  POPULATE CACHE com.mtn.ngusageclusterextravaluerenewal.UsageClusterExtraValueRenewalBasePackage.cs18_wallet_types FROM ORIGIN cs18_wallet_types_lz 
  
end
