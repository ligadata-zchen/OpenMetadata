package base is com.mtn.ngusagecluster

Data Aggregation Package UsageClusterBasePackage as

  define schema Cs6CcnCdrVasSchema as
    date_dt: String,
    dow: String,
    month: String,
    msisdn_key: Long,
    channel: String,
    tpp_charged_amt: Double,
    product_id: String,
    mod_event_type: String,
    product_name: String,
    service_name: String,
    partner_name: String,
    partner_id: String,
    ratinggroup: String,
    service_class_id: String,
    subscriptionidlocation: String,
    transactionid: String,
    tp3_transaction_id: String,
    hr: String,
    scapv2_spi1: String,
    vas_3pptxnid: String,
    tbl_dt_col: Int
  end

  define hdfs origin Cs6CcnCdrVasSchemaLz as
    json config Cs6CcnCdrVasSchemaConfig as
    "schemaName": "Cs6CcnCdrVasSchema"
    "connName": "fs:hdfs:Hdfs_Con"
    "formatInfo": {"fmt":"Parquet"}
    "dataFolders" : ["/app/hive/warehouse/uc_caches.db/cs6_ccn_cdr_vas/tbl_dt={{DATA_DATE}}"]
    end
  end

  update entity com.mtn.ngusagecluster.UsageClusterBasePackage.UsageClusterBaseEntity from schema Cs6CcnCdrVasSchema
    using parameters (
      date_dt_in = date_dt,
      dow_in = dow,
      month_in = month,
      product_type = channel,
      channel = channel,
      da_id_in = toStr("0"),
      event_count_in = 1,
      ammount_per_rec = tpp_charged_amt,
      product_id = product_id,
      event_type = mod_event_type,
      product_name = product_name,
      service_name = upper(service_name),
      partner_name = upper(partner_name),
      partner_id = partner_id,
      ratinggroup = ratinggroup,
      service_class_id,
      subscriptionidlocation = subscriptionidlocation,
      wallet_type_in = toStr("MAIN"),
      hour_enrich = hr,
      msisdn_key_vas_3pptxnid = concat(toStr(msisdn_key), toStr("-"), vas_3pptxnid),
      tp3_transaction_id = sqlsubstr(tp3_transaction_id, 2, 4)
    )
  where msisdn_key == msisdn_key and snapshotDate == tbl_dt_col and bucket_id == msisdn_key%127 and service_type_partition == toStr("SmartApps") and regexMatch(toStr("CIS"), scapv2_spi1) and regexMatch(toStr("DATA|DYA|SMART|RESET|WEB|EVD|QRIOS|FLUTTERWAVE|MODUSSDGW|MTNAPPNXG"), scapv2_spi1) and product_id not in ("603") and tpp_charged_amt > 0.0
  HASH PARTITION msisdn_key INTO 128 PARTITIONS


  # define schema Cs6CcnCdr1Schema as
  #   scapv2_spi1: String,
  #   vas_3ppchargeamount: String,
  #   ma_da_amount_enrich: Double,
  #   msisdn_key: Long,
  #   vas_3pptxnid: String,
  #   date_key: Int
  # end

  # define hdfs origin Cs6CcnCdr1SchemaLz as
  #   json config Cs6CcnCdr1SchemaConfig as
  #   "schemaName": "Cs6CcnCdr1Schema"
  #   "connName": "fs:hdfs:Hdfs_Con"
  #   "formatInfo": {"fmt":"Parquet"}
  #   "dataFolders" : ["/FlareData/output_8/CS6_CCN_CDR/tbl_dt={{DATA_DATE}}/servicetypeenrich=VAS"]
  #   end
  # end

  # update entity com.mtn.ngusagecluster.UsageClusterBasePackage.UsageClusterBaseEntity from schema Cs6CcnCdr1Schema
  #   using parameters (
  #     vas_3pptxnid_c = vas_3pptxnid
  #   )
  # where msisdn_key == msisdn_key and snapshotDate == date_key and bucket_id == msisdn_key%127 and service_type_partition == toStr("SmartApps") and regexMatch(toStr("STV"), scapv2_spi1) and ma_da_amount_enrich = 0.0 and msisdn_key not in (2349162059672,2347075479951) and toDouble(vas_3ppchargeamount) > 0.0
  # HASH PARTITION msisdn_key INTO 128 PARTITIONS

  # define schema Cs6CcnCdr2Schema as
  #   scapv2_spi1: String,
  #   vas_chargeamount: String,
  #   ma_da_amount_enrich: Double,
  #   msisdn_key: Long,
  #   vas_3pptxnid: String,
  #   date_key: Int
  # end

  # define hdfs origin Cs6CcnCdr2SchemaLz as
  #     json config Cs6CcnCdr2SchemaConfig as
  #     "schemaName": "Cs6CcnCdr2Schema"
  #     "connName": "fs:hdfs:Hdfs_Con"
  #     "formatInfo": {"fmt":"Parquet"}
  #     "dataFolders" : ["/FlareData/output_8/CS6_CCN_CDR/tbl_dt={{DATA_DATE}}/servicetypeenrich=VAS"]
  #     end
  # end

  # update entity com.mtn.ngusagecluster.UsageClusterBasePackage.UsageClusterBaseEntity from schema Cs6CcnCdr2Schema
  #   using parameters (
  #     vas_3pptxnid_c = vas_3pptxnid
  #   )
  # where msisdn_key == msisdn_key and snapshotDate == date_key and bucket_id == msisdn_key%127 and service_type_partition == toStr("SmartApps") and regexMatch(toStr("STV"), scapv2_spi1) and ma_da_amount_enrich = 0.0 and msisdn_key not in (2349162059672,2347075479951) and toDouble(vas_chargeamount) > 0.0
  # HASH PARTITION msisdn_key INTO 128 PARTITIONS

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
   from entity com.mtn.ngusagecluster.UsageClusterBasePackage.UsageClusterBaseEntity.AggregateData where is_valid_record
   partition by snapshotDate as date_key , service_type_partition as service_part
    with path toStr("date_key=")+date_key+toStr("/service_type=")+service_part+toStr("/sub_part=0")+toStr("/")+toStr("bucket_id=")+bucket_id as partPath
   json config ngUsageClusterCfg as
      saveDataFolder: "/user/hive/siq/cs18_usage_cluster_by_msisdn_smartapps{{DEST_DOT_SNAPSHOT_ID}}"
      formatInfo: {fmt: Parquet, compression:"GZIP"}
      filePrefix: "NgUsageClusterSmartApps"
      fileSuffix: ".dat"
    end
  end
end
