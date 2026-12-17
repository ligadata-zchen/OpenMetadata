package base is com.mtn.ngusagecluster

Data Aggregation Package UsageClusterBasePackage as

  define schema FinancialLogPSBSchema as
    msisdn_key: Long,
    hdr_type: String, 
    instruct_hdr_type: String, 
    instruct_hdr_fid: Long, 
    instruct_amount: Double, 
    instruct_from_accnt_hldr_usr_prf: String, 
    instruct_to_accnt_hldr_usr_name: String, 
    status_code: String, 
    date_key: Int
  end

  define hdfs origin FinancialLogPSBSchemaLz as
    json config FinancialLogPSBSchemaConfig as
    "schemaName": "FinancialLogPSBSchema"
    "connName": "fs:hdfs:Hdfs_Con"
    "formatInfo": {"fmt":"Parquet"}
    "dataFolders" : ["/FlareData/output_8/FINANCIAL_LOG/tbl_dt={{DATA_DATE}}"]
    # "dataFolders" : ["/user/hive/siq/FINANCIAL_LOG_tmp/tbl_dt={{DATA_DATE}}"]
    end
  end

  update entity com.mtn.ngusagecluster.UsageClusterBasePackage.UsageClusterBaseEntity from schema FinancialLogPSBSchema
    using parameters (
      date_key,
      date_dt_in = concat(sqlsubstr(toStr(date_key), 1, 4), "-", sqlsubstr(toStr(date_key), 5, 6), "-", sqlsubstr(toStr(date_key), 7, 8)),
      dow_int = dayOfWeekFromYYYYMMDD(date_key),
      month_in = concat(sqlsubstr(toStr(date_key), 1, 4), "-", sqlsubstr(toStr(date_key), 5, 6)),
      # product_type_id = if stringContains(instruct_from_accnt_hldr_usr_prf, toStr("PSB Customer")) then 1 else 0,
      product_type = if regexMatch(toStr(".*PSB Customer$"), instruct_from_accnt_hldr_usr_prf) then toStr("WALLET") else toStr("Agent"),
      amount_per_rec = instruct_amount,
      # event_type_id = if instruct_to_accnt_hldr_usr_name == "airuser.sp" then 1 else 0,
      event_type = if instruct_to_accnt_hldr_usr_name == "airuser.sp" then toStr("Airtime") else toStr("Data"),
      instruct_hdr_fid = toStr(instruct_hdr_fid)
      # service_type_in = "PSB"
    )
  where msisdn_key == msisdn_key and snapshotDate == date_key and bucket_id == msisdn_key%127 and service_type_partition == toStr("PSB")  and status_code == toStr("EXECUTED") and hdr_type == toStr("RESERVATION") and msisdn_key != 0 and instruct_to_accnt_hldr_usr_name == toStr("cisuser.sp") # instruct_to_accnt_hldr_usr_name in (toStr("airuser.sp"), toStr("cisuser.sp"))
  HASH PARTITION msisdn_key INTO 128 PARTITIONS

  define hdfs destination NgUsageClusterDest as
   select
     date_dt
    ,dow
    ,month
    ,msisdn_key
    ,subscriber_type
    ,event_count
    ,duration
    ,da_id
    ,product_id
    ,offer_id
    ,wallet_type
    ,amount
    ,event_type
    ,product_type
    ,partner_name
    ,partner_id
    ,service_name
    ,service_id
    ,product_name
    ,channel
    ,network_type
    ,ratinggroup
    ,service_class_id
    ,providermsisdn
    ,hour_enrich
    ,subscriptionidlocation
    ,state
    ,region
    ,country
    ,operator_1
    ,cgi
    ,servedimei
    ,accountgroupid
    ,refresh_time
   from entity com.mtn.ngusagecluster.UsageClusterBasePackage.UsageClusterBaseEntity.AggregateDataEventType where is_valid_record # event_type = "Data" and is_valid_record
   partition by snapshotDate as date_key , service_type_partition as service_part
     with path toStr("date_key=")+date_key+toStr("/service_type=")+service_part+toStr("/sub_part=0")+toStr("/")+toStr("bucket_id=")+bucket_id as partPath
    # with path toStr("date_key=")+date_key+toStr("/bucket_id=")+bucket_id+toStr("/sub_part=0") as partPath
   json config ngUsageClusterCfg as
      saveDataFolder: "/user/hive/siq/cs18_usage_cluster_by_msisdn_psb{{DEST_DOT_SNAPSHOT_ID}}"
      formatInfo: {fmt: Parquet, compression:"GZIP"}
      filePrefix: "NgUsageClusterPSB"
      fileSuffix: ".dat"
    end
  end
end
