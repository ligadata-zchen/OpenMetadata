package base is com.mtn.ngusagecluster

Data Aggregation Package NgUsageClusterCachesPackage as

  # Populate dim_financial_log_commited
  define schema dim_financial_log_commited_schema as
        instruct_hdr_fid: String
      , hdr_type: String 
      , status_code: String  
  end
  
  define fs origin dim_financial_log_commited_lz as
    json config dim_financial_log_commited_schema_config as
      "schemaName": "dim_financial_log_commited_schema"
      "formatInfo": {"fmt":"parquet"}
      # "dataFolders" : ["/FlareData/output_8/FINANCIAL_LOG/tbl_dt={{DATA_DATE}}"]
      # "dataFolders" : ["/user/hive/siq/FINANCIAL_LOG_tmp/tbl_dt={{DATA_DATE}}"]
      "dataFolders" : ["/app/hive/warehouse/uc_caches.db/dim_financial_log_commited_lz/tbl_dt={{DATA_DATE}}"]
    end
  end

  POPULATE CACHE com.mtn.ngusagecluster.NgUsageClusterCachesPackage.dim_financial_log_commited FROM ORIGIN dim_financial_log_commited_lz  where hdr_type == toStr("TXN") AND status_code == toStr("COMMITTED")

end
