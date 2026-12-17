package base is com.mtn.ngusageclusterpayments

Data Aggregation Package UsageClusterpaymentsCachesPackage as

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

  # Populate vp_dim_cellsite
  define schema vp_dim_cellsite_schema as
      state : String,
      region : String,
      cdr_cgi : String
  end
  
  define fs origin vp_dim_cellsite_lz as
    json config vp_dim_cellsite_schema_config as
      "schemaName": "vp_dim_cellsite_schema"
      "formatInfo": {"fmt":"parquet"}
      "dataFolders" : ["/app/hive/warehouse/uc_caches.db/vp_dim_cellsite_view"]
    end
  end

  POPULATE CACHE com.mtn.ngusageclusterpayments.UsageClusterpaymentsCachesPackage.vp_dim_cellsite FROM ORIGIN vp_dim_cellsite_lz
  POPULATE CACHE com.mtn.ngusageclusterpayments.UsageClusterpaymentsCachesPackage.vp_dim_package_ng FROM ORIGIN vp_dim_package_ng_lz

end