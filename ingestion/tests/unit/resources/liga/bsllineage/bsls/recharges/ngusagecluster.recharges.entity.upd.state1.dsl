package base is com.mtn.ngusagecluster

Data Aggregation Package UsageClusterBasePackage as

  define schema bundlexratimeMaDebitAdjSchema as
    date_dt: String,
    dow: String,
    month: String,
    msisdn_key: Long,
    event_count: Int,
    event_type: String,
    product_type: String,
    transactionamount: Double,
    service_class_id: String,
    transactiontype: String,
    hh: Long,
    network_type: String,
    cgi_enrich: String,
    tbl_dt_col: Int
  end

  define hdfs origin bundlexratimeMaDebitAdjSchemaLz as
    json config bundlexratimeMaDebitAdjSchemaConfig as
    "schemaName": "bundlexratimeMaDebitAdjSchema"
    "connName": "fs:hdfs:Hdfs_Con"
    "formatInfo": {"fmt":"Parquet"}
    "dataFolders" : ["/app/hive/warehouse/uc_caches.db/bundlexratime_ma_debit_adj_view/tbl_dt={{DATA_DATE}}"]
    end
  end

  update entity com.mtn.ngusagecluster.UsageClusterBasePackage.UsageClusterBaseEntity from schema bundlexratimeMaDebitAdjSchema
    using parameters (
      date_dt_in = date_dt,
      dow_in = dow,
      month_in = month,
      # msisdn_key,
      event_count_in = event_count,          # SUM(event_count)
      duration_in = 0.0,
      da_id_in = "0",
      wallet_type_in = "MAIN",
      amount_in = transactionamount,          #SUM(p.transactionamount)
      event_type,
      product_type_in = product_type,
      service_name = transactiontype,
      network_type,
      service_class_id,
      hour_enrich_in = hh,
      cgi_in = cgi_enrich,
      refresh_time_in = timestampToLocalTsString(getCurrentTimestamp(0), "%d%m%Y %H%i%s"),
      service_type_in = "bundleXratime_MA_debit_adj"
    )
  where msisdn_key == msisdn_key and snapshotDate == tbl_dt_col and bucket_id == msisdn_key%127 and service_type_partition == toStr("bundleXratime_MA_debit_adj") 
  HASH PARTITION msisdn_key INTO 128 PARTITIONS


  define schema credit_adjustment_ojmadapi01Schema as
    date_dt: String,
    dow: String,
    month: String,
    msisdn_key: Long,
    event_count: Int,
    event_type: String,
    product_type: String,
    transactionamount: Double,
    service_class_id: String,
    transactiontype: String,
    hh: Long,
    network_type: String,
    cgi_enrich: String,
    service_type: String,
    tbl_dt_col: Int
  end

  define hdfs origin credit_adjustment_ojmadapi01SchemaLz as
    json config credit_adjustment_ojmadapi01SchemaConfig as
    "schemaName": "credit_adjustment_ojmadapi01Schema"
    "connName": "fs:hdfs:Hdfs_Con"
    "formatInfo": {"fmt":"Parquet"}
    "dataFolders" : ["/app/hive/warehouse/uc_caches.db/credit_adjustment_ojmadapi01_view/tbl_dt={{DATA_DATE}}"]
    end
  end

  update entity com.mtn.ngusagecluster.UsageClusterBasePackage.UsageClusterBaseEntity from schema credit_adjustment_ojmadapi01Schema
    using parameters (
      date_dt_in = date_dt,
      dow_in = dow,
      month_in = month,
      # msisdn_key,
      event_count_in = event_count,          # SUM(event_count)
      duration_in = 0.0,
      da_id_in = "0",
      wallet_type_in = "MAIN",
      amount_in = transactionamount,          #SUM(p.transactionamount)
      event_type,
      product_type_in = product_type,
      service_name = transactiontype,
      network_type,
      service_class_id,
      hour_enrich_in = hh,
      cgi_in = cgi_enrich,
      refresh_time_in = timestampToLocalTsString(getCurrentTimestamp(0), "%d%m%Y %H%i%s"),
      service_type_in = service_type
    )
  where msisdn_key == msisdn_key and snapshotDate == tbl_dt_col and bucket_id == msisdn_key%127 and service_type_partition == service_type 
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
   from entity com.mtn.ngusagecluster.UsageClusterBasePackage.UsageClusterBaseEntity.AggregateData
   partition by snapshotDate as date_key , service_type_partition as service_part
    #  with path toStr("date_key=")+date_key+toStr("/bucket_id=")+bucket_id+toStr("/sub_part=0") as partPath
    #  with path toStr("date_key=")+date_key+toStr("/bucket_id=")+bucket_id+toStr("/service_type=")+service_part+toStr("/sub_part=0") as partPath
    # with path toStr("date_key=")+date_key+toStr("/service_type=")+service_type+toStr("/sub_part=0")+toStr("/bucket_id=")+bucket_id as partPath
    with path toStr("date_key=")+date_key+toStr("/service_type=")+service_part+toStr("/sub_part=0")+toStr("/")+toStr("bucket_id=")+bucket_id as partPath

    #  with path toStr("date_key=")+date_key as partPath
   json config ngUsageClusterCfg as
      saveDataFolder: "/user/hive/siq/cs18_usage_cluster_by_msisdn_recharges{{DEST_DOT_SNAPSHOT_ID}}"
      formatInfo: {fmt: Parquet, compression:"GZIP"}
      filePrefix: "NgUsageCluster"
      fileSuffix: ".dat"
    end
  end
end
