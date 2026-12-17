package base is com.mtn.ngusagecluster

Data Aggregation Package UsageClusterBasePackage as
  define schema Cs18UsageClusterByMsisdn1 as
    date_dt: String,
    dow: String,
    amount: Double,
    event_type: String
  end

  define hdfs origin Cs18UsageClusterByMsisdn1Lz as
    json config Cs18UsageClusterByMsisdn1Config as
    "schemaName": "Cs18UsageClusterByMsisdn1"
    "connName": "fs:hdfs:Hdfs_Con"
    "formatInfo": {"fmt":"Parquet"}
    "dataFolders" : ["/user/hive/dataops_prod/cs18_usage_cluster_by_msisdn_NEW/date_key={{DATA_DATE_1}}/service_type=SmartApps","/user/hive/dataops_prod/cs18_usage_cluster_by_msisdn_NEW/date_key={{DATA_DATE_1}}/service_type=PAYMENTS"]
    end
  end

  update entity com.mtn.ngusagecluster.UsageClusterBasePackage.UsageClusterBaseEntity from schema Cs18UsageClusterByMsisdn1
    using parameters (
      date_dt_in = add_days_yyyymmdd(toInt(concat(sqlsubstr(date_dt, 1, 4), sqlsubstr(date_dt, 6, 7), sqlsubstr(date_dt, 9, 10))),7),
      dow_in = dow,
      event_type_in = toStr("Six Weeks Avg"),
      amount_in = round(amount, 0)
    )
    where dummy_msisdn_key == toLong(sqlsubstr(date_dt, 1, 2)) and snapshotDate == add_days_yyyymmdd(toInt(concat(sqlsubstr(date_dt, 1, 4), sqlsubstr(date_dt, 6, 7), sqlsubstr(date_dt, 9, 10))),7) and service_type_partition == toStr("Six Weeks Avg") and event_type in ("VOUCHER", "VTU DUMP", "DYA", "DEMAND", "MOD FASTLINK", "MOD VOICE", "MOD DATA", "APPRechg", "Data Reset", "Airtime Sales", "SP ECW&DYA", "SP Smart APP", "SP Data Reset")
    HASH PARTITION toLong(sqlsubstr(date_dt, 1, 2)) INTO 1 PARTITIONS

  define schema Cs18UsageClusterByMsisdn2 as
    date_dt: String,
    dow: String,
    amount: Double,
    event_type: String
  end

  define hdfs origin Cs18UsageClusterByMsisdn2Lz as
    json config Cs18UsageClusterByMsisdn2Config as
    "schemaName": "Cs18UsageClusterByMsisdn2"
    "connName": "fs:hdfs:Hdfs_Con"
    "formatInfo": {"fmt":"Parquet"}
    "dataFolders" : ["/user/hive/dataops_prod/cs18_usage_cluster_by_msisdn_NEW/date_key={{DATA_DATE_2}}/service_type=SmartApps","/user/hive/dataops_prod/cs18_usage_cluster_by_msisdn_NEW/date_key={{DATA_DATE_2}}/service_type=PAYMENTS"]
    end
  end

  update entity com.mtn.ngusagecluster.UsageClusterBasePackage.UsageClusterBaseEntity from schema Cs18UsageClusterByMsisdn2
    using parameters (
      date_dt_in = add_days_yyyymmdd(toInt(concat(sqlsubstr(date_dt, 1, 4), sqlsubstr(date_dt, 6, 7), sqlsubstr(date_dt, 9, 10))),14),
      dow_in = dow,
      event_type_in = toStr("Six Weeks Avg"),
      amount_in = round(amount, 0)
    )
    where dummy_msisdn_key == toLong(sqlsubstr(date_dt, 1, 2)) and snapshotDate == add_days_yyyymmdd(toInt(concat(sqlsubstr(date_dt, 1, 4), sqlsubstr(date_dt, 6, 7), sqlsubstr(date_dt, 9, 10))),14) and service_type_partition == toStr("Six Weeks Avg") and event_type in ("VOUCHER", "VTU DUMP", "DYA", "DEMAND", "MOD FASTLINK", "MOD VOICE", "MOD DATA", "APPRechg", "Data Reset", "Airtime Sales", "SP ECW&DYA", "SP Smart APP", "SP Data Reset")
    HASH PARTITION toLong(sqlsubstr(date_dt, 1, 2)) INTO 1 PARTITIONS

  define schema Cs18UsageClusterByMsisdn3 as
    date_dt: String,
    dow: String,
    amount: Double,
    event_type: String
  end

  define hdfs origin Cs18UsageClusterByMsisdn3Lz as
    json config Cs18UsageClusterByMsisdn3Config as
    "schemaName": "Cs18UsageClusterByMsisdn3"
    "connName": "fs:hdfs:Hdfs_Con"
    "formatInfo": {"fmt":"Parquet"}
    "dataFolders" : ["/user/hive/dataops_prod/cs18_usage_cluster_by_msisdn_NEW/date_key={{DATA_DATE_3}}/service_type=SmartApps","/user/hive/dataops_prod/cs18_usage_cluster_by_msisdn_NEW/date_key={{DATA_DATE_3}}/service_type=PAYMENTS"]
    end
  end

  update entity com.mtn.ngusagecluster.UsageClusterBasePackage.UsageClusterBaseEntity from schema Cs18UsageClusterByMsisdn3
    using parameters (
      date_dt_in = add_days_yyyymmdd(toInt(concat(sqlsubstr(date_dt, 1, 4), sqlsubstr(date_dt, 6, 7), sqlsubstr(date_dt, 9, 10))),21),
      dow_in = dow,
      event_type_in = toStr("Six Weeks Avg"),
      amount_in = round(amount, 0)
    )
    where dummy_msisdn_key == toLong(sqlsubstr(date_dt, 1, 2)) and snapshotDate == add_days_yyyymmdd(toInt(concat(sqlsubstr(date_dt, 1, 4), sqlsubstr(date_dt, 6, 7), sqlsubstr(date_dt, 9, 10))),21) and service_type_partition == toStr("Six Weeks Avg") and event_type in ("VOUCHER", "VTU DUMP", "DYA", "DEMAND", "MOD FASTLINK", "MOD VOICE", "MOD DATA", "APPRechg", "Data Reset", "Airtime Sales", "SP ECW&DYA", "SP Smart APP", "SP Data Reset")
    HASH PARTITION toLong(sqlsubstr(date_dt, 1, 2)) INTO 1 PARTITIONS

  define schema Cs18UsageClusterByMsisdn4 as
    date_dt: String,
    dow: String,
    amount: Double,
    event_type: String
  end

  define hdfs origin Cs18UsageClusterByMsisdn4Lz as
    json config Cs18UsageClusterByMsisdn4Config as
    "schemaName": "Cs18UsageClusterByMsisdn4"
    "connName": "fs:hdfs:Hdfs_Con"
    "formatInfo": {"fmt":"Parquet"}
    "dataFolders" : ["/user/hive/dataops_prod/cs18_usage_cluster_by_msisdn_NEW/date_key={{DATA_DATE_4}}/service_type=SmartApps","/user/hive/dataops_prod/cs18_usage_cluster_by_msisdn_NEW/date_key={{DATA_DATE_4}}/service_type=PAYMENTS"]
    end
  end

  update entity com.mtn.ngusagecluster.UsageClusterBasePackage.UsageClusterBaseEntity from schema Cs18UsageClusterByMsisdn4
    using parameters (
      date_dt_in = add_days_yyyymmdd(toInt(concat(sqlsubstr(date_dt, 1, 4), sqlsubstr(date_dt, 6, 7), sqlsubstr(date_dt, 9, 10))),28),
      dow_in = dow,
      event_type_in = toStr("Six Weeks Avg"),
      amount_in = round(amount, 0)
    )
    where dummy_msisdn_key == toLong(sqlsubstr(date_dt, 1, 2)) and snapshotDate == add_days_yyyymmdd(toInt(concat(sqlsubstr(date_dt, 1, 4), sqlsubstr(date_dt, 6, 7), sqlsubstr(date_dt, 9, 10))),28) and service_type_partition == toStr("Six Weeks Avg") and event_type in ("VOUCHER", "VTU DUMP", "DYA", "DEMAND", "MOD FASTLINK", "MOD VOICE", "MOD DATA", "APPRechg", "Data Reset", "Airtime Sales", "SP ECW&DYA", "SP Smart APP", "SP Data Reset")
    HASH PARTITION toLong(sqlsubstr(date_dt, 1, 2)) INTO 1 PARTITIONS

  define schema Cs18UsageClusterByMsisdn5 as
    date_dt: String,
    dow: String,
    amount: Double,
    event_type: String
  end

  define hdfs origin Cs18UsageClusterByMsisdn5Lz as
    json config Cs18UsageClusterByMsisdn5Config as
    "schemaName": "Cs18UsageClusterByMsisdn5"
    "connName": "fs:hdfs:Hdfs_Con"
    "formatInfo": {"fmt":"Parquet"}
    "dataFolders" : ["/user/hive/dataops_prod/cs18_usage_cluster_by_msisdn_NEW/date_key={{DATA_DATE_5}}/service_type=SmartApps","/user/hive/dataops_prod/cs18_usage_cluster_by_msisdn_NEW/date_key={{DATA_DATE_5}}/service_type=PAYMENTS"]
    end
  end

  update entity com.mtn.ngusagecluster.UsageClusterBasePackage.UsageClusterBaseEntity from schema Cs18UsageClusterByMsisdn5
    using parameters (
      date_dt_in = add_days_yyyymmdd(toInt(concat(sqlsubstr(date_dt, 1, 4), sqlsubstr(date_dt, 6, 7), sqlsubstr(date_dt, 9, 10))),35),
      dow_in = dow,
      event_type_in = toStr("Six Weeks Avg"),
      amount_in = round(amount, 0)
    )
    where dummy_msisdn_key == toLong(sqlsubstr(date_dt, 1, 2)) and snapshotDate == add_days_yyyymmdd(toInt(concat(sqlsubstr(date_dt, 1, 4), sqlsubstr(date_dt, 6, 7), sqlsubstr(date_dt, 9, 10))),35) and service_type_partition == toStr("Six Weeks Avg") and event_type in ("VOUCHER", "VTU DUMP", "DYA", "DEMAND", "MOD FASTLINK", "MOD VOICE", "MOD DATA", "APPRechg", "Data Reset", "Airtime Sales", "SP ECW&DYA", "SP Smart APP", "SP Data Reset")
    HASH PARTITION toLong(sqlsubstr(date_dt, 1, 2)) INTO 1 PARTITIONS

  define schema Cs18UsageClusterByMsisdn6 as
    date_dt: String,
    dow: String,
    amount: Double,
    event_type: String
  end

  define hdfs origin Cs18UsageClusterByMsisdn6Lz as
    json config Cs18UsageClusterByMsisdn6Config as
    "schemaName": "Cs18UsageClusterByMsisdn6"
    "connName": "fs:hdfs:Hdfs_Con"
    "formatInfo": {"fmt":"Parquet"}
    "dataFolders" : ["/user/hive/dataops_prod/cs18_usage_cluster_by_msisdn_NEW/date_key={{DATA_DATE_6}}/service_type=SmartApps","/user/hive/dataops_prod/cs18_usage_cluster_by_msisdn_NEW/date_key={{DATA_DATE_6}}/service_type=PAYMENTS"]
    end
  end

  update entity com.mtn.ngusagecluster.UsageClusterBasePackage.UsageClusterBaseEntity from schema Cs18UsageClusterByMsisdn6
    using parameters (
      date_dt_in = add_days_yyyymmdd(toInt(concat(sqlsubstr(date_dt, 1, 4), sqlsubstr(date_dt, 6, 7), sqlsubstr(date_dt, 9, 10))),42),
      dow_in = dow,
      event_type_in = toStr("Six Weeks Avg"),
      amount_in = round(amount, 0)
    )
    where dummy_msisdn_key == toLong(sqlsubstr(date_dt, 1, 2)) and snapshotDate == add_days_yyyymmdd(toInt(concat(sqlsubstr(date_dt, 1, 4), sqlsubstr(date_dt, 6, 7), sqlsubstr(date_dt, 9, 10))),42) and service_type_partition == toStr("Six Weeks Avg") and event_type in ("VOUCHER", "VTU DUMP", "DYA", "DEMAND", "MOD FASTLINK", "MOD VOICE", "MOD DATA", "APPRechg", "Data Reset", "Airtime Sales", "SP ECW&DYA", "SP Smart APP", "SP Data Reset")
    HASH PARTITION toLong(sqlsubstr(date_dt, 1, 2)) INTO 1 PARTITIONS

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
     with path toStr("date_key=")+date_key+toStr("/service_type=")+service_part+toStr("/sub_part=0") as partPath
   json config ngUsageClusterCfg as
      saveDataFolder: "/user/hive/siq/cs18_usage_cluster_by_msisdn_sixweeksavg{{DEST_DOT_SNAPSHOT_ID}}"
      formatInfo: {fmt: Parquet, compression:"GZIP"}
      filePrefix: "NgUsageClusterSixWeeksAvg"
      fileSuffix: ".dat"
    end
  end
end
