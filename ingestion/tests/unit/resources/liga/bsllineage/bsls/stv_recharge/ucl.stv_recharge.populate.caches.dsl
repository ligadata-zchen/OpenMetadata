package base is com.mtn.ucl.stv_recharge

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

  POPULATE CACHE com.mtn.ucl.stv_recharge.UsageClusterPackage.vp_dim_package_ng FROM ORIGIN vp_dim_package_ng_lz

end
