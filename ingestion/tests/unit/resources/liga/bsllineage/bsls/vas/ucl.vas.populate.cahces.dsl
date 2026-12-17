package base is com.mtn.ucl.vas

Data Aggregation Package UsageClusterPackage as

  # Populate vp_dim_package_ng
  define schema vp_dim_package_ng_schema as
    package_cd : String,
    package_group : String
  end

  define fs origin vp_dim_package_ng_lz as
    json config vp_dim_package_ng_config as
      "schemaName": "vp_dim_package_ng_schema"
      "formatInfo": {"fmt":"parquet"}
      "dataFolders" : ["/app/hive/warehouse/nigeria.db/vp_dim_package_ng_parq"]
    end
  end

  POPULATE CACHE com.mtn.ucl.vas.UsageClusterPackage.vp_dim_package_ng FROM ORIGIN vp_dim_package_ng_lz

  # Populate cs18_wallet_types
  define schema cs18_wallet_types_schema as
    da_id : String,
    wallet_type : String
  end

  define fs origin cs18_wallet_types_lz as
    json config cs18_wallet_types_config as
      "schemaName": "cs18_wallet_types_schema"
      "formatInfo": {"fmt":"parquet"}
      "dataFolders" : ["/app/hive/warehouse/nigeria.db/cs18_wallet_types_parq"]
    end
  end

  POPULATE CACHE com.mtn.ucl.vas.UsageClusterPackage.cs18_wallet_types FROM ORIGIN cs18_wallet_types_lz

  # Populate vp_dim_cellsite
  define schema vp_dim_cellsite_schema as
    cdr_cgi : String,
    state : String,
    region : String
  end

  define fs origin vp_dim_cellsite_lz as
    json config vp_dim_cellsite_config as
      "schemaName": "vp_dim_cellsite_schema"
      "formatInfo": {"fmt":"parquet"}
      "dataFolders" : ["/app/hive/warehouse/nigeria.db/vp_dim_cellsite_parq"]
    end
  end

  POPULATE CACHE com.mtn.ucl.vas.UsageClusterPackage.vp_dim_cellsite FROM ORIGIN vp_dim_cellsite_lz

  # Populate vp_roaming_lookup
  define schema vp_roaming_lookup_schema as
    mcc_mnc_mgt : String,
    country : String,
    operator : String
  end

  define fs origin vp_roaming_lookup_lz as
    json config vp_roaming_lookup_config as
      "schemaName": "vp_roaming_lookup_schema"
      "formatInfo": {"fmt":"parquet"}
      "dataFolders" : ["/app/hive/warehouse/nigeria.db/roaming_lookup_parq"]
    end
  end

  POPULATE CACHE com.mtn.ucl.vas.UsageClusterPackage.vp_roaming_lookup FROM ORIGIN vp_roaming_lookup_lz

  # Populate vp_mod_banks
  define schema vp_mod_banks_schema as
    cbn : String,
    bank_code : String,
    bank_name : String
  end

  define fs origin vp_mod_banks_lz as
    json config vp_mod_banks_config as
      "schemaName": "vp_mod_banks_schema"
      "formatInfo": {"fmt":"parquet"}
      "dataFolders" : ["/app/hive/warehouse/nigeria.db/mod_banks_parq"]
    end
  end

  POPULATE CACHE com.mtn.ucl.vas.UsageClusterPackage.vp_mod_banks FROM ORIGIN vp_mod_banks_lz

end
