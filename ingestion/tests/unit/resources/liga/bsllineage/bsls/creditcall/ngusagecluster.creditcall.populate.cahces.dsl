package base is com.mtn.ngusageclustercreditcall

Data Aggregation Package UsageClustercreditcallCachesPackage as

  # Populate vp_dim_package_ng
  define schema vp_dim_package_ng_schema as
      package_cd : String,
      package_group : String  
  end
  
  define fs origin vp_dim_package_ng_lz as
    json config vp_dim_package_ng_schema_config as
      "schemaName": "vp_dim_package_ng_schema"
      "formatInfo": {"fmt":"parquet"}
      "dataFolders" : ["/app/hive/warehouse/uc_caches.db/vp_dim_package_ng_view"]
    end
  end

  # Populate cs18_wallet_types
  define schema cs18_wallet_types_schema as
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


  ## Populate vp_da_classification_grp
  #define schema vp_da_classification_grp_schema as
  #    state : String,
  #    region : String,
  #    cdr_cgi : String
  #end
  #
  #define fs origin vp_da_classification_grp_lz as
  #  json config vp_da_classification_grp_schema_config as
  #    "schemaName": "vp_da_classification_grp_schema"
  #    "formatInfo": {"fmt":"parquet"}
  #    "dataFolders" : ["/app/hive/warehouse/uc_caches.db/vp_da_classification_grp"]
  #  end
  #end

  
  POPULATE CACHE com.mtn.ngusageclustercreditcall.UsageClustercreditcallCachesPackage.cs18_wallet_types FROM ORIGIN cs18_wallet_types_lz
  POPULATE CACHE com.mtn.ngusageclustercreditcall.UsageClustercreditcallCachesPackage.vp_dim_package_ng FROM ORIGIN vp_dim_package_ng_lz
  #POPULATE CACHE com.mtn.ngusageclustercreditcall.UsageClustercreditcallCachesPackage.vp_da_classification_grp FROM ORIGIN vp_da_classification_grp_lz

end