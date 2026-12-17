package base is com.mtn.ucl.oob_gprs

Data Aggregation Package UsageClusterPackage as


  # Populate vp_da_classification_grp
  define schema vp_da_classification_grp_schema as
      da_id : String,
      billing_traffic : String
  end

  define fs origin vp_da_classification_grp_lz as
    json config vp_da_classification_grp_config as
      "schemaName": "vp_da_classification_grp_schema"
      "formatInfo": {"fmt":"parquet"}
      "dataFolders" : ["/app/hive/warehouse/nigeria.db/vp_da_classification_grp_parq"]
    end
  end

  POPULATE CACHE com.mtn.ucl.oob_gprs.UsageClusterPackage.vp_da_classification_grp FROM ORIGIN vp_da_classification_grp_lz

end
