package base is com.mtn.ucl.oob_gprs

// ===================================================================
// Data Aggregation Job
// ===================================================================
Data Aggregation Package OobGprsPackage as

  // ----------------------------------------------------------------
  // Input schema (mirrors dataops_prod.cs18_usage_cluster_by_msisdn)
  // ----------------------------------------------------------------
  define schema UsageByMsisdnSchema as
    date_dt: String,
    dow: String,
    month: String,
    customer_id: Long,
    subscriber_type: String,
    total_events: Long,
    total_duration: Double,
    da_id: String,
    product_id: String,
    offer_id: String,
    wallet_type: String,
    total_amount: Double,
    event_type: String,
    product_type: String,
    partner_name: String,
    partner_id: String,
    service_name: String,
    service_id: String,
    product_name: String,
    channel: String,
    network_type: String,
    r_ratinggroup: String,
    serviceclassid: String,
    providermsisdn: String,
    hour_enrich: String,
    r_subscriptionidlocation: String,
    state: String,
    region: String,
    country: String,
    operator_1: String,
    cgi_enrich: String,
    servedimei: String,
    accountgroupid: String,
    refresh_time: String #,
    #date_key: Int,
    #service_type: String
  end

  // NOTE: adjust dataFolders to the real HDFS location of the Hive table
  define hdfs origin UsageByMsisdnLz as
    json config UsageByMsisdnCfg as
      "schemaName": "UsageByMsisdnSchema"
      "connName": "fs:hdfs:Hdfs_Con"
      "formatInfo": {"fmt":"Parquet"}
      "dataFolders": ["/app/hive/warehouse/siq.db/ucl_gprs_usage_cluster_l0_v2/date_key={{DATA_DATE}}"]
    end
  end

  // ----------------------------------------------------------------
  // Update entity: apply the same filter + transform event_type/service_type
  // ----------------------------------------------------------------
  update entity com.mtn.ucl.oob_gprs.OobGprsPackage.OobGprsEntity from schema UsageByMsisdnSchema
    using parameters (
      date_dt_in=date_dt,
      dow_in=dow,
      month_in=month,
      subscriber_type_in=subscriber_type,
      event_count_in=total_events,
      duration_in=total_duration,
      da_id_in=da_id,
      product_id_in=product_id,
      offer_id_in=offer_id,
      wallet_type_in=wallet_type,
      amount_in=total_amount,

      #event_type_in="OOB GPRS",

      product_type_in=product_type,
      partner_name_in=partner_name,
      partner_id_in=partner_id,
      service_name_in=service_name,
      service_id_in=service_id,
      product_name_in=product_name,
      channel_in=channel,
      network_type_in=network_type,
      ratinggroup_in=r_ratinggroup,
      service_class_id_in=serviceclassid,
      providermsisdn_in=providermsisdn,
      hour_enrich_in=hour_enrich,
      subscriptionidlocation_in=r_subscriptionidlocation,
      state_in=state,
      region_in=region,
      country_in=country,
      operator_in=operator_1,
      cgi_in=cgi_enrich,
      servedimei_in=servedimei,
      accountgroupid_in=accountgroupid,

      #refresh_time_in=" ",

      date_key_in=toInt(concat(sqlsubstr(date_dt, 1, 4), sqlsubstr(date_dt, 6, 7), sqlsubstr(date_dt, 9, 10))),
      src=1
      #service_type_in="OOB"
    )
  where
    msisdn_key == customer_id and snapshotDate == toInt(concat(sqlsubstr(date_dt, 1, 4), sqlsubstr(date_dt, 6, 7), sqlsubstr(date_dt, 9, 10))) and
    #da_id != "" and
    total_amount > 0 and da_id in ("0","00","100","103","109","3435","3436","3437","3438","66","7401","80")
    #wallet_type == "MAIN"
  HASH PARTITION customer_id INTO 128 PARTITIONS

  // ----------------------------------------------------------------
  // Destination (write the “insert result”)
  // ----------------------------------------------------------------
  define hdfs destination oob_gprs_usage_cluster_by_msisdn as
    select
      date_dt,
      dow,
      month,
      msisdn_key,
      subscriber_type,
      event_count,
      duration,
      da_id_in,
      product_id,
      offer_id_in,
      wallet_type,
      amount,
      event_type,
      product_type_in,
      partner_name,
      partner_id,
      service_name,
      service_id,
      product_name,
      channel,
      network_type,
      ratinggroup_in,
      service_class_id_in,
      providermsisdn,
      hour_enrich_in,
      subscriptionidlocation_in,
      state,
      region,
      country,
      operator_out,
      cgi_in,
      servedimei,
      accountgroupid,
      refresh_time,
      snapshotDate,
      service_type,
      is_valid_record
    from entity com.mtn.ucl.oob_gprs.OobGprsPackage.OobGprsEntity.OobRows
    partition by snapshotDate as tbl_dt
      with path toStr("date_key=")+tbl_dt as partPath
    json config OobGprsOutCfg as
      saveDataFolder: "/user/hive/siq/stg_tmp_oob_gprs_usage_cluster_by_msisdn"
      formatInfo: {fmt: Parquet, compression:"GZIP"}
      filePrefix: "ucl.oob_gprs.usage_cluster_by_msisdn"
      fileSuffix: ".dat"
    end
  end
end
