package base is com.mtn.ngusageclusterextravaluerenewal

Data Aggregation Package UsageClusterExtraValueRenewalBasePackage as
  
  #cs18_renewal_usage_summary : cs18RenewalUsageSummary
  define schema cs18RenewalUsageSummary as
    msisdn_key: Long,
    subscriber_type: String,
    event_count: Int,
    bundle_amount: Double,
    da_id: String,
    product_id: String,
    offer_id: String,
    event_type: String,
    product_type: String,
    ratinggroup: String,
    service_class_id: String,
    providermsisdn: String,
    subscriptionidlocation: String,
    servedimei: String,
    accountgroupid: String,
    hr: String,
    date_key: Int
  end

  define hdfs origin cs18RenewalUsageSummaryLz as
    json config cs18RenewalUsageSummaryLzConfig as
    "schemaName": "cs18RenewalUsageSummary"
    "connName": "fs:hdfs:Hdfs_Con"
    "formatInfo": {"fmt":"Parquet"}
    "dataFolders" : ["/user/hive/siq/cs18_renewal_usage_summary_v2/tbl_dt={{DATA_DATE}}"]
    end
  end
  
  update entity com.mtn.ngusageclusterextravaluerenewal.UsageClusterExtraValueRenewalBasePackage.UsageClusterBaseEntity from schema cs18RenewalUsageSummary
    using parameters (
      subscriber_type,
      date_dt_in = concat(sqlsubstr(toStr(date_key), 1, 4), "-", sqlsubstr(toStr(date_key), 5, 6), "-", sqlsubstr(toStr(date_key), 7, 8)),
      dow_int = dayOfWeekFromYYYYMMDD(toInt(date_key)),
      month_in = concat(sqlsubstr(toStr(date_key), 1, 4), "-", sqlsubstr(toStr(date_key), 5, 6)),
      event_count_in = event_count,
      bundle_amount_in = bundle_amount,
      da_id,
      product_id = upper(product_id),
      network_type = upper(product_id),
      offer_id,
      event_type,
      channel = product_id,
      product_type_tmp = upper(product_type),
      ratinggroup,
      service_class_id,
      providermsisdn,
      subscriptionidlocation,
      servedimei,
      accountgroupid,
      hr,
      service_type = "EXTRAVALUE_2_RENEWAL"
    )
  where msisdn_key == msisdn_key and snapshotDate == date_key  and service_type_partition == toStr("EXTRAVALUE_2_RENEWAL") 
  HASH PARTITION msisdn_key INTO 128 PARTITIONS


  #ngusageclusterextravaluerenewal
  define hdfs destination NgUsageClusterExtraValueRenewalDest as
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
      hr,
      subscriptionidlocation,
      state,
      region,
      country,
      operator_1,
      cgi,
      servedimei,
      accountgroupid,
      refresh_time
      #date_key,
      #service_type,
      #sub_part
    from entity com.mtn.ngusageclusterextravaluerenewal.UsageClusterExtraValueRenewalBasePackage.UsageClusterBaseEntity.aggregatedDAs
    partition by snapshotDate as date_key , service_type_partition as service_part
     with path toStr("date_key=")+date_key+toStr("/service_type=")+service_part+toStr("/sub_part=0") as partPath
    json config NgUsageClusterCfg as
      saveDataFolder: "/user/hive/ucl/cs18_usage_cluster_by_msisdn_NEW{{DEST_DOT_SNAPSHOT_ID}}"
      formatInfo: {fmt: Parquet, compression:"GZIP"}
      filePrefix: "NgUsageClusterExtraValueRenewal"
      fileSuffix: ".dat"
    end
  end
end
