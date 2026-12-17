package base is com.mtn.ngusageclusterpayments

  Data Aggregation Package UsageClusterpaymentsBasePackage as

    #cs18_payments_events_stage
    define schema PaymentsEventStageSchema as
      date_dt: String,
      dow: String,
      month: String,
      msisdn_key: Long,
      network_type: String,
      transactionamount: Double,
      event_type: String,
      product_type: String,
      service_name: String,
      service_class_id: String,
      cgi_enrich: String,
      hh: String,
      tbl_dt: Int,
      service_type: String,
      da_id: Long,
      date_key:Long
    end

    define hdfs origin PaymentsEventStageSchemaLz as
      json config PaymentsEventStageSchemaConfig as
        "schemaName": "PaymentsEventStageSchema"
        "connName": "fs:hdfs:Hdfs_Con"
        "formatInfo": {"fmt":"Parquet"}
        "dataFolders" : ["/app/hive/warehouse/uc_caches.db/cs18_payments_events_stage_view_cs/tbl_dt={{DATA_DATE}}"]
      end
    end

    update entity com.mtn.ngusageclusterpayments.UsageClusterpaymentsBasePackage.UsageClusterBaseEntity from schema PaymentsEventStageSchema
    using parameters (
      date_dt_in = date_dt,
      dow_int = dow,
      month_in = month,
      network_type,
      duration_in = 0,
      da_id = trim(toStr(da_id)),
      wallet_type_in = "MAIN",
      amount_per_rec = transactionamount,
      event_type,
      product_type,
      service_name,
      cgi_in = cgi_enrich,
      hour_enrich = toStr(trim(hh)),
      date_key_in = date_key,
      service_type,
      service_class_id
    )
    where msisdn_key == msisdn_key and snapshotDate == date_key  and service_type_partition == service_type
    HASH PARTITION msisdn_key INTO 128 PARTITIONS

  #define the destination
  define hdfs destination NgUsageClusterPaymentsDest as
   select
    date_dt,
    dow,
    month,
    msisdn_key,
    subscriber_type,
    event_count,
    duration,
    da_id,
    product_id,
    offer_id,
    wallet_type,
    amount,
    event_type,
    product_type,
    partner_name,
    partner_id,
    service_name,
    service_id,
    product_name,
    channel,
    network_type,
    ratinggroup,
    service_class_id,
    providermsisdn,
    hour_enrich,
    subscriptionidlocation,
    state,
    region,
    country,
    operator_1,
    cgi,
    servedimei,
    accountgroupid,
    refresh_time
   from entity com.mtn.ngusageclusterpayments.UsageClusterpaymentsBasePackage.UsageClusterBaseEntity.aggregatedData
   partition by snapshotDate as date_key, service_type_partition as service_part
     with path toStr("date_key=")+date_key+toStr("/service_type=")+service_part+toStr("/sub_part=0") as partPath
   json config ngusageclusterpayments as
      saveDataFolder: "/user/hive/ucl/cs18_usage_cluster_by_msisdn_NEW{{DEST_DOT_SNAPSHOT_ID}}"
      formatInfo: {fmt: Parquet, compression:"GZIP"}
      filePrefix: "NgUsageClusterPayments"
      fileSuffix: ".dat"
  end

  end
end
