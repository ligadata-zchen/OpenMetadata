package base is com.mtn.ngusagecluster

Data Aggregation Package NgUsageClusterCachesPackage as

  # Populate vp_dim_package_ng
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

  POPULATE CACHE com.mtn.ngusagecluster.NgUsageClusterCachesPackage.vp_dim_package_ng FROM ORIGIN vp_dim_package_ng_lz

end
