package base is com.mtn.ngusageclusterextravaluerenewal

Data Aggregation Package UsageClusterExtraValueRenewalBasePackage as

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

  POPULATE CACHE com.mtn.ngusageclusterextravaluerenewal.UsageClusterExtraValueRenewalBasePackage.vp_dim_package_ng FROM ORIGIN vp_dim_package_ng_lz

end
