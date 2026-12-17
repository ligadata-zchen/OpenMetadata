package base is com.mtn.ngusagecluster

Data Aggregation Package UsageClusterBasePackage as
  
  #sdp_dump_da sdpDumpDa: sdpDumpDa
  define schema sdpDumpDa as
    date_key: Long,
    account_balance: Double,
    msisdn_key: Long,
    #service_type: String,
    da_id: String,
    sdpid: String
  end

  define hdfs origin sdpDumpDaLz as
    json config sdpDumpDaLzConfig as
    "schemaName": "sdpDumpDa"
    "connName": "fs:hdfs:Hdfs_Con"
    "formatInfo": {"fmt":"Parquet"}
    "dataFolders" : ["/app/hive/warehouse/uc_caches.db/sdp_dmp_da_dedup_view/tbl_dt={{DATA_DATE}}"]
    end
  end
  
  update entity com.mtn.ngusagecluster.UsageClusterBasePackage.UsageClusterBaseEntity from schema sdpDumpDa
    using parameters (
      amount_in = account_balance,
      service_type ="CLOSING_BAL_DA",
      da_id,
      date_dt_in = concat(sqlsubstr(toStr(date_key), 1, 4), "-", sqlsubstr(toStr(date_key), 5, 6), "-", sqlsubstr(toStr(date_key), 7, 8)),
      dow_int = dayOfWeekFromYYYYMMDD(toInt(date_key)),
      month_in = concat(sqlsubstr(toStr(date_key), 1, 4), "-", sqlsubstr(toStr(date_key), 5, 6)),
      date_key_in = date_key
    )
  where msisdn_key == msisdn_key and snapshotDate == date_key and sdpid not in ("OJSDPP","LGSDPO") and service_type_partition == toStr("CLOSING_BAL_DA") 
  HASH PARTITION msisdn_key INTO 128 PARTITIONS



  #dedup_sdp_dump_da: sdpDumpDaPrev
  define schema sdpDumpDaPrev as
    date_key: Long,
    account_balance: Double,
    msisdn_key: Long,
    #service_type: String,
    da_id: String,
    sdpid: String
  end

  define hdfs origin sdpDumpDaPrevLz as
    json config sdpDumpDaPrevLzConfig as
    "schemaName": "sdpDumpDaPrev"
    "connName": "fs:hdfs:Hdfs_Con"
    "formatInfo": {"fmt":"Parquet"}
    "dataFolders" : ["/app/hive/warehouse/uc_caches.db/sdp_dmp_da_dedup_view/tbl_dt={{DATA_DATE_PREV}}"]
    end
  end
  
  update entity com.mtn.ngusagecluster.UsageClusterBasePackage.UsageClusterBaseEntity from schema sdpDumpDaPrev
    using parameters (
      amount_in = account_balance,
      service_type ="OPENING_BAL_DA",
      da_id,
      date_dt_in = concat(sqlsubstr(toStr(add_days_yyyymmdd(toInt(date_key),1)), 1, 4), "-", sqlsubstr(toStr(add_days_yyyymmdd(toInt(date_key),1)), 5, 6), "-", sqlsubstr(toStr(add_days_yyyymmdd(toInt(date_key),1)), 7, 8)),
      dow_int = dayOfWeekFromYYYYMMDD(toInt(add_days_yyyymmdd(toInt(date_key),1))),
      month_in = concat(sqlsubstr(toStr(add_days_yyyymmdd(toInt(date_key),1)), 1, 4), "-", sqlsubstr(toStr(add_days_yyyymmdd(toInt(date_key),1)), 5, 6)),
      date_key_in = date_key
    )
  where msisdn_key == msisdn_key and snapshotDate ==  add_days_yyyymmdd(toInt(date_key),1)  and sdpid not in ("OJSDPP","LGSDPO") and service_type_partition == toStr("OPENING_BAL_DA") 
  HASH PARTITION msisdn_key INTO 128 PARTITIONS

  ########################################

  #dedup_sdp_dump_ma: dedupSdpDumpMa
  define schema dedupSdpDumpMa as
    date_key: Long,
    msisdn_key: Long,
    service_class_id: String
  end

  define hdfs origin dedupSdpDumpMaLz as
    json config dedupSdpDumpMaLzConfig as
    "schemaName": "dedupSdpDumpMa"
    "connName": "fs:hdfs:Hdfs_Con"
    "formatInfo": {"fmt":"Parquet"}
    "dataFolders" : ["/app/hive/warehouse/uc_caches.db/dedup_sdp_dump_ma_view/tbl_dt={{DATA_DATE}}"]
    end
  end
  
  update entity com.mtn.ngusagecluster.UsageClusterBasePackage.UsageClusterBaseEntity from schema dedupSdpDumpMa
    using parameters (
      service_class_id_in = service_class_id,
      date_key_in = date_key
    )
  where msisdn_key == msisdn_key and snapshotDate == date_key and service_type_partition == toStr("CLOSING_BAL_DA") 
  HASH PARTITION msisdn_key INTO 128 PARTITIONS

  #dedup_sdp_dump_ma: dedupSdpDumpMaPrev
  define schema dedupSdpDumpMaPrev as
    date_key: Long,
    msisdn_key: Long,
    service_class_id: String
  end

  define hdfs origin dedupSdpDumpMaPrevLz as
    json config dedupSdpDumpMaPrevLzConfig as
    "schemaName": "dedupSdpDumpMaPrev"
    "connName": "fs:hdfs:Hdfs_Con"
    "formatInfo": {"fmt":"Parquet"}
    "dataFolders" : ["/app/hive/warehouse/uc_caches.db/dedup_sdp_dump_ma_view/tbl_dt={{DATA_DATE_PREV}}"]
    end
  end
  
  update entity com.mtn.ngusagecluster.UsageClusterBasePackage.UsageClusterBaseEntity from schema dedupSdpDumpMaPrev
    using parameters (
      service_class_id_in = service_class_id,
      date_key_in = date_key
    )
  where msisdn_key == msisdn_key and snapshotDate == add_days_yyyymmdd(toInt(date_key),1) and service_type_partition == toStr("OPENING_BAL_DA") 
  HASH PARTITION msisdn_key INTO 128 PARTITIONS



  define hdfs destination NgUsageClusterDest as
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
    from entity com.mtn.ngusagecluster.UsageClusterBasePackage.UsageClusterBaseEntity.aggregatedDAs where rnk == 1 and wallet_type == "CHARGEABLE"
    partition by snapshotDate as date_key , service_type_partition as service_part
     with path toStr("date_key=")+date_key+toStr("/service_type=")+service_part+toStr("/sub_part=0") as partPath
    json config NgUsageClusterCfg as
      saveDataFolder: "/user/hive/ucl/cs18_usage_cluster_by_msisdn_NEW{{DEST_DOT_SNAPSHOT_ID}}"
      formatInfo: {fmt: Parquet, compression:"GZIP"}
      filePrefix: "NgUsageCluster"
      fileSuffix: ".dat"
    end
  end
end