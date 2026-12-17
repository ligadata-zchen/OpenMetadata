package base is com.mtn.fivebyfive

Data Aggregation Package FiveByFiveOOBPkg as
  define schema StagingFiveByFiveOOBSchema as
    msisdn_key: Long
    service_class_id: String
    service_class_category: String,
    service_type: String,
    network_type: String,
    cgi: String,
    amount: Double#,
    #date_key: Int
  end

  define fs origin StagingFiveByFiveOobLz as
    json config StagingFiveByFiveOobConfig as
      "schemaName": "StagingFiveByFiveOOBSchema"
      "connName": "fs:hdfs:Hdfs_Con",
      "formatInfo": {"fmt":"parquet"}
      "dataFolders" : ["/data/data11/BslRun/BslRun/SampleData/Input/FiveByFive/OOB/date_key={{DATA_DATE}}"]
    end
  end

  update entity com.mtn.fivebyfive.FiveByFiveOOBPkg.FiveByFiveOOB from schema StagingFiveByFiveOOBSchema
    using parameters (
      service_class_id = service_class_id,
      service_class_category = service_class_category,
      service_type = service_type,
      network_type = network_type,
      cgi = cgi,
      amount = amount,
      date_key = 20250818
    )
  where msisdn_key == msisdn_key and snapshotDate == 20250818
  128 WAY HASH PARTITION OF msisdn_key

  define fs destination FiveByFiveOOBDest as
    select
    #sum_rows,
    service_class_id, 
    service_class_category, 
    cgi,
    roaming_oob_rows,
    local_oob_rows,
    total_be_oob_amount,
    total_be_roaming_gprs_amount,
    snapshotDate         
    from entity com.mtn.fivebyfive.FiveByFiveOOBPkg.FiveByFiveOOB.OobAgg
    partition by snapshotDate as tbl_dt 
        with path toStr("tbl_dt=") + toStr(tbl_dt) as partPath
    json config FiveByFiveOOBCfg as
      saveDataFolder: "/user/hive/siq/stg_tmp_fivebyfive_oob/tbl_dt={{DATA_DATE}}"
      formatInfo: {fmt: csv, include_header: true, columnDelim:",", null_string:"", compression:"GZIP"}
      filePrefix: "FiveByFiveOOB"
      fileSuffix: ".csv.gz"
    end
  end

end
