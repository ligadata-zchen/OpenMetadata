package base is com.mtn.ucl.voice

Data Aggregation Package UsageClusterPackage as

  # Populate vp_dim_cellsite
  define schema vp_dim_cellsite_schema as
      state : String,
      cdr_cgi : String
  end

  define fs origin vp_dim_cellsite_lz as
    json config vp_dim_cellsite_schema_config as
      "schemaName": "vp_dim_cellsite_schema"
      "formatInfo": {"fmt":"parquet"}
      "dataFolders" : ["/user/hive/warehouse/hive5.db/nigeria/vp_dim_cellsite_parq"]
    end
  end

  POPULATE CACHE com.mtn.ucl.voice.UsageClusterPackage.vp_dim_cellsite FROM ORIGIN vp_dim_cellsite_lz

  # Populate cs18_wallet_types
  define schema cs18_wallet_types_schema as
      da_id : String,
      wallet_type : String
  end

  define fs origin cs18_wallet_types_lz as
    json config cs18_wallet_types_config as
      "schemaName": "cs18_wallet_types_schema"
      "formatInfo": {"fmt":"parquet"}
      "dataFolders" : ["/warehouse/tablespace/managed/hive/dataops_prod.db/cs18_wallet_types_parq"]
    end
  end

  POPULATE CACHE com.mtn.ucl.voice.UsageClusterPackage.cs18_wallet_types FROM ORIGIN cs18_wallet_types_lz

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

  POPULATE CACHE com.mtn.ucl.voice.UsageClusterPackage.vp_dim_package_ng FROM ORIGIN vp_dim_package_ng_lz

end
