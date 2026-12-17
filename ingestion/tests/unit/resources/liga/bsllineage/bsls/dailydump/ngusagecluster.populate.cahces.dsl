package base is com.mtn.ngusagecluster

Data Aggregation Package UsageClusterBasePackage as

  # Populate vp_dim_package_ng
  define schema vp_dim_package_ng_schema as
    Attributes are
      package_cd: String 
      , package_group: String
  end

  define fs origin vp_dim_package_ng_lz as
    json config vp_dim_package_ng_schema_config as
      "schemaName": "vp_dim_package_ng_schema"
      "formatInfo": {"fmt":"parquet"}
      "dataFolders" : ["/app/hive/warehouse/uc_caches.db/vp_dim_package_ng_view"]
    end
  end

  POPULATE CACHE com.mtn.ngusagecluster.UsageClusterBasePackage.vp_dim_package_ng FROM ORIGIN vp_dim_package_ng_lz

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

  POPULATE CACHE com.mtn.ngusagecluster.UsageClusterBasePackage.cs18_wallet_types FROM ORIGIN cs18_wallet_types_lz 


end
