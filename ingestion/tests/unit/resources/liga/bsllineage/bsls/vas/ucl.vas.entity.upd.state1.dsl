package base is com.mtn.ucl.vas

// ===================================================================
// Data Aggregation Job — VAS MA (Main Account) transactions
// DA (extra3 wallet explode) deferred to state2 — see open question A1
// ===================================================================
Data Aggregation Package UsageClusterPackage as

  define schema VasSchema as
    msisdn_key: Long,
    date_key: Int,
    hour_enrich: String,
    service_class_id: String,
    product_id: String,
    vas_productname: String,
    service_name: String,
    partner_name: String,
    partner_id: String,
    service_id: String,
    ratinggroup: String,
    subscriptionidlocation: String,
    hostname: String,
    channel: String,
    cgi: String,
    transactionid: String,
    event_type: String,
    ma_amount_used: Double
  end

  define hdfs origin VasData as
    json config VasCfg as
      "schemaName": "VasSchema"
      "connName": "fs:hdfs:Hdfs_Con"
      "formatInfo": {"fmt":"Parquet"}
      "dataFolders": ["/FlareData/output_8/vas_subscription_summary/tbl_dt={{DATA_DATE}}/"]
    end
  end

  // -------------------- Update Entity --------------------
  update entity com.mtn.ucl.vas.UsageClusterPackage.VasEntity from schema VasSchema
    using parameters (
      date_key              = date_key,
      hour_enrich           = hour_enrich,
      service_class_id      = service_class_id,
      product_id            = product_id,
      vas_productname       = vas_productname,
      service_name          = service_name,
      partner_name          = partner_name,
      partner_id            = partner_id,
      service_id            = service_id,
      ratinggroup           = ratinggroup,
      subscriptionidlocation = subscriptionidlocation,
      product_type          = hostname,
      channel               = channel,
      cgi                   = cgi,
      transactionid         = transactionid,
      da_id                 = "0",
      wallet_type           = "MAIN",
      event_type            = event_type,
      ma_amount_used        = abs(toDouble(ma_amount_used, 0.0)),
      amount                = abs(toDouble(ma_amount_used, 0.0)),
      event_count           = 1,
      duration              = 1.0
    )
  where
    msisdn_key == msisdn_key and snapshotDate == date_key and
    msisdn_key != 0
  HASH PARTITION msisdn_key INTO 128 PARTITIONS

  // -------------------- Destination --------------------
  define hdfs destination vas_ma as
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
      event_type_out,
      product_type,
      partner_name,
      partner_id,
      service_name,
      service_id,
      vas_productname,
      channel,
      network_type,
      ratinggroup,
      service_class_id,
      providermsisdn,
      subscriptionidlocation,
      state,
      region,
      country,
      operator,
      cgi,
      servedimei,
      accountgroupid,
      date_key,
      service_type,
      hour_enrich,
      refresh_time,
      snapshotDate
    from entity com.mtn.ucl.vas.UsageClusterPackage.VasEntity.VasAgg
    partition by snapshotDate as tbl_dt
      with path toStr("date_key=")+tbl_dt+toStr("/service_type=VAS") as partPath
    json config VasByMsisdnCfg as
      saveDataFolder: "/user/hive/siq/stg_tmp_usage_cluster_by_msisdn_vas"
      formatInfo: {fmt: Parquet, compression:"GZIP"}
      filePrefix: "ucl.vas.usage_cluster_by_msisdn"
      fileSuffix: ".dat"
    end
  end
end
