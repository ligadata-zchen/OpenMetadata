package base is com.mtn.ngusageclusterextravaluerenewal

Data Aggregation Package UsageClusterExtraValueRenewalBasePackage as
  
  #cs18_renewal_usage_summary_test : cs18RenewalUsageSummary
  define schema cs18RenewalUsageSummary as
    original_timestamp_enrich: String,
    servicetypeenrich: String,
    ratinggroup:	String,
    providermsisdn:	String,
    accountgroupid:	String,
    servedimei:	String,
    offer_id: String,
    service_class_id: String,
    subscriptionidlocation: String,
    chrononumber:	String,
    callreferencenumber:	String,
    chargestarttime:	String,
    uc:	String,
    totalcharge_money:	String,
    product_name:	String,
    bundle_amount:	Double,
    amount:	Double,
    hr:	String,
    partition_no:	String,
    product_id:	String,
    bill_type:	String,
    aggr:	String,
    date_key: Int,
    product_type: String,
    cgi: String,
    msisdn_key: Long
  end

  define hdfs origin cs18RenewalUsageSummaryLz as
    json config cs18RenewalUsageSummaryLzConfig as
    "schemaName": "cs18RenewalUsageSummary"
    "connName": "fs:hdfs:Hdfs_Con"
    "formatInfo": {"fmt":"Parquet"}
    "dataFolders" : ["/app/hive/warehouse/uc_caches.db/cs18_renewal_usage_summary_test/tbl_dt={{DATA_DATE}}"]
    end
  end
  
  update entity com.mtn.ngusageclusterextravaluerenewal.UsageClusterExtraValueRenewalBasePackage.UsageClusterBaseEntity from schema cs18RenewalUsageSummary
    using parameters (
      original_timestamp_enrich,
      da_id = "0",
      wallet_type_in = "MAIN",
      servicetypeenrich,
      event_type_in = "EXTRAVALUE_2_RENEWAL",
      event_count_1 = 1,
      ratinggroup,
      providermsisdn,
      accountgroupid,
      servedimei,
      service_class_id,
      offer_id = offer_id,
      subscriptionidlocation,
      chrononumber,
      callreferencenumber,
      chargestarttime,
      uc,
      totalcharge_money_in = totalcharge_money,
      product_name,
      bundle_amount_in = bundle_amount,
      amount_in = amount,
      hr,
      partition_no,
      product_id,
      bill_type,
      #aggr,
      product_type,
      cgi,
      date_key_in = date_key
    )
  where msisdn_key == msisdn_key and snapshotDate == date_key and aggr_partition = aggr
  HASH PARTITION msisdn_key INTO 128 PARTITIONS


  #ngusageclusterextravaluerenewal
  define hdfs destination NgUsageClusterExtraValueRenewalDest as
    select
      msisdn_key,
      original_timestamp_enrich,
      product_name,
      bundle_amount,
      amount,
      da_id,
      wallet_type,
      servicetypeenrich,
      chrononumber,
      callreferencenumber,
      chargestarttime,
      uc,
      totalcharge_money,
      event_count,
      event_type,
      product_type,
      ratinggroup,
      subscriber_type,
      providermsisdn,
      accountgroupid,
      servedimei,
      offer_id,
      service_class_id,
      subscriptionidlocation,
      cgi,
      hr,
      partition_no,
      product_id,
      bill_type,
      #aggr,
      date_key
    from entity com.mtn.ngusageclusterextravaluerenewal.UsageClusterExtraValueRenewalBasePackage.UsageClusterBaseEntity.aggregatedData
    partition by snapshotDate as tbl_dt, aggr_partition as aggr
     with path toStr("tbl_dt=")+tbl_dt+toStr("/aggr=")+aggr as partPath
      #with path toStr("tbl_dt=")+tbl_dt as partPath
    json config NgUsageClusterCfg as
      saveDataFolder: "/user/hive/siq/cs18_renewal_usage_summary_v2"
      formatInfo: {fmt: Parquet, compression:"GZIP"}
      filePrefix: "NgUsageClusterExtraValueRenewal"
      fileSuffix: ".dat"
    end
  end
end