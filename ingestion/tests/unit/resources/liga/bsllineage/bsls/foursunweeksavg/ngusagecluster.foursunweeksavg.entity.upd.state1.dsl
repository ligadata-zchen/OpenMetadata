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
      date_dt_in = add_days_yyyymmdd(toInt(concat(sqlsubstr(date_dt, 1, 4), sqlsubstr(date_dt, 6, 7), sqlsubstr(date_dt, 9, 10))),1),
      dow_in = dow,
      event_type_in = toStr("Four Sun Weeks Avg"),
      amount_in = round(amount, 0)
    )
    where dummy_msisdn_key == toLong(sqlsubstr(date_dt, 1, 2)) and snapshotDate == add_days_yyyymmdd(toInt(concat(sqlsubstr(date_dt, 1, 4), sqlsubstr(date_dt, 6, 7), sqlsubstr(date_dt, 9, 10))),1) and service_type_partition == toStr("Four Sun Weeks Avg") and event_type in ("VOUCHER", "VTU DUMP", "DYA", "DEMAND", "MOD FASTLINK", "MOD VOICE", "MOD DATA", "APPRechg", "Data Reset", "Airtime Sales", "SP ECW&DYA", "SP Smart APP", "SP Data Reset") and dow == toStr("SUN")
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
      date_dt_in = add_days_yyyymmdd(toInt(concat(sqlsubstr(date_dt, 1, 4), sqlsubstr(date_dt, 6, 7), sqlsubstr(date_dt, 9, 10))),2),
      dow_in = dow,
      event_type_in = toStr("Four Sun Weeks Avg"),
      amount_in = round(amount, 0)
    )
    where dummy_msisdn_key == toLong(sqlsubstr(date_dt, 1, 2)) and snapshotDate == add_days_yyyymmdd(toInt(concat(sqlsubstr(date_dt, 1, 4), sqlsubstr(date_dt, 6, 7), sqlsubstr(date_dt, 9, 10))),2) and service_type_partition == toStr("Four Sun Weeks Avg") and event_type in ("VOUCHER", "VTU DUMP", "DYA", "DEMAND", "MOD FASTLINK", "MOD VOICE", "MOD DATA", "APPRechg", "Data Reset", "Airtime Sales", "SP ECW&DYA", "SP Smart APP", "SP Data Reset") and dow == toStr("SUN")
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
      date_dt_in = add_days_yyyymmdd(toInt(concat(sqlsubstr(date_dt, 1, 4), sqlsubstr(date_dt, 6, 7), sqlsubstr(date_dt, 9, 10))),3),
      dow_in = dow,
      event_type_in = toStr("Four Sun Weeks Avg"),
      amount_in = round(amount, 0)
    )
    where dummy_msisdn_key == toLong(sqlsubstr(date_dt, 1, 2)) and snapshotDate == add_days_yyyymmdd(toInt(concat(sqlsubstr(date_dt, 1, 4), sqlsubstr(date_dt, 6, 7), sqlsubstr(date_dt, 9, 10))),3) and service_type_partition == toStr("Four Sun Weeks Avg") and event_type in ("VOUCHER", "VTU DUMP", "DYA", "DEMAND", "MOD FASTLINK", "MOD VOICE", "MOD DATA", "APPRechg", "Data Reset", "Airtime Sales", "SP ECW&DYA", "SP Smart APP", "SP Data Reset") and dow == toStr("SUN")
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
      date_dt_in = add_days_yyyymmdd(toInt(concat(sqlsubstr(date_dt, 1, 4), sqlsubstr(date_dt, 6, 7), sqlsubstr(date_dt, 9, 10))),4),
      dow_in = dow,
      event_type_in = toStr("Four Sun Weeks Avg"),
      amount_in = round(amount, 0)
    )
    where dummy_msisdn_key == toLong(sqlsubstr(date_dt, 1, 2)) and snapshotDate == add_days_yyyymmdd(toInt(concat(sqlsubstr(date_dt, 1, 4), sqlsubstr(date_dt, 6, 7), sqlsubstr(date_dt, 9, 10))),4) and service_type_partition == toStr("Four Sun Weeks Avg") and event_type in ("VOUCHER", "VTU DUMP", "DYA", "DEMAND", "MOD FASTLINK", "MOD VOICE", "MOD DATA", "APPRechg", "Data Reset", "Airtime Sales", "SP ECW&DYA", "SP Smart APP", "SP Data Reset") and dow == toStr("SUN")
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
      date_dt_in = add_days_yyyymmdd(toInt(concat(sqlsubstr(date_dt, 1, 4), sqlsubstr(date_dt, 6, 7), sqlsubstr(date_dt, 9, 10))),5),
      dow_in = dow,
      event_type_in = toStr("Four Sun Weeks Avg"),
      amount_in = round(amount, 0)
    )
    where dummy_msisdn_key == toLong(sqlsubstr(date_dt, 1, 2)) and snapshotDate == add_days_yyyymmdd(toInt(concat(sqlsubstr(date_dt, 1, 4), sqlsubstr(date_dt, 6, 7), sqlsubstr(date_dt, 9, 10))),5) and service_type_partition == toStr("Four Sun Weeks Avg") and event_type in ("VOUCHER", "VTU DUMP", "DYA", "DEMAND", "MOD FASTLINK", "MOD VOICE", "MOD DATA", "APPRechg", "Data Reset", "Airtime Sales", "SP ECW&DYA", "SP Smart APP", "SP Data Reset") and dow == toStr("SUN")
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
      date_dt_in = add_days_yyyymmdd(toInt(concat(sqlsubstr(date_dt, 1, 4), sqlsubstr(date_dt, 6, 7), sqlsubstr(date_dt, 9, 10))),6),
      dow_in = dow,
      event_type_in = toStr("Four Sun Weeks Avg"),
      amount_in = round(amount, 0)
    )
    where dummy_msisdn_key == toLong(sqlsubstr(date_dt, 1, 2)) and snapshotDate == add_days_yyyymmdd(toInt(concat(sqlsubstr(date_dt, 1, 4), sqlsubstr(date_dt, 6, 7), sqlsubstr(date_dt, 9, 10))),6) and service_type_partition == toStr("Four Sun Weeks Avg") and event_type in ("VOUCHER", "VTU DUMP", "DYA", "DEMAND", "MOD FASTLINK", "MOD VOICE", "MOD DATA", "APPRechg", "Data Reset", "Airtime Sales", "SP ECW&DYA", "SP Smart APP", "SP Data Reset") and dow == toStr("SUN")
    HASH PARTITION toLong(sqlsubstr(date_dt, 1, 2)) INTO 1 PARTITIONS

  define schema Cs18UsageClusterByMsisdn7 as
    date_dt: String,
    dow: String,
    amount: Double,
    event_type: String
  end

  define hdfs origin Cs18UsageClusterByMsisdn7Lz as
    json config Cs18UsageClusterByMsisdn7Config as
    "schemaName": "Cs18UsageClusterByMsisdn7"
    "connName": "fs:hdfs:Hdfs_Con"
    "formatInfo": {"fmt":"Parquet"}
    "dataFolders" : ["/user/hive/dataops_prod/cs18_usage_cluster_by_msisdn_NEW/date_key={{DATA_DATE_7}}/service_type=SmartApps","/user/hive/dataops_prod/cs18_usage_cluster_by_msisdn_NEW/date_key={{DATA_DATE_7}}/service_type=PAYMENTS"]
    end
  end

  update entity com.mtn.ngusagecluster.UsageClusterBasePackage.UsageClusterBaseEntity from schema Cs18UsageClusterByMsisdn7
    using parameters (
      date_dt_in = add_days_yyyymmdd(toInt(concat(sqlsubstr(date_dt, 1, 4), sqlsubstr(date_dt, 6, 7), sqlsubstr(date_dt, 9, 10))),7),
      dow_in = dow,
      event_type_in = toStr("Four Sun Weeks Avg"),
      amount_in = round(amount, 0)
    )
    where dummy_msisdn_key == toLong(sqlsubstr(date_dt, 1, 2)) and snapshotDate == add_days_yyyymmdd(toInt(concat(sqlsubstr(date_dt, 1, 4), sqlsubstr(date_dt, 6, 7), sqlsubstr(date_dt, 9, 10))),7) and service_type_partition == toStr("Four Sun Weeks Avg") and event_type in ("VOUCHER", "VTU DUMP", "DYA", "DEMAND", "MOD FASTLINK", "MOD VOICE", "MOD DATA", "APPRechg", "Data Reset", "Airtime Sales", "SP ECW&DYA", "SP Smart APP", "SP Data Reset") and dow == toStr("SUN")
    HASH PARTITION toLong(sqlsubstr(date_dt, 1, 2)) INTO 1 PARTITIONS

  define schema Cs18UsageClusterByMsisdn8 as
    date_dt: String,
    dow: String,
    amount: Double,
    event_type: String
  end

  define hdfs origin Cs18UsageClusterByMsisdn8Lz as
    json config Cs18UsageClusterByMsisdn8Config as
    "schemaName": "Cs18UsageClusterByMsisdn8"
    "connName": "fs:hdfs:Hdfs_Con"
    "formatInfo": {"fmt":"Parquet"}
    "dataFolders" : ["/user/hive/dataops_prod/cs18_usage_cluster_by_msisdn_NEW/date_key={{DATA_DATE_8}}/service_type=SmartApps","/user/hive/dataops_prod/cs18_usage_cluster_by_msisdn_NEW/date_key={{DATA_DATE_8}}/service_type=PAYMENTS"]
    end
  end

  update entity com.mtn.ngusagecluster.UsageClusterBasePackage.UsageClusterBaseEntity from schema Cs18UsageClusterByMsisdn8
    using parameters (
      date_dt_in = add_days_yyyymmdd(toInt(concat(sqlsubstr(date_dt, 1, 4), sqlsubstr(date_dt, 6, 7), sqlsubstr(date_dt, 9, 10))),8),
      dow_in = dow,
      event_type_in = toStr("Four Sun Weeks Avg"),
      amount_in = round(amount, 0)
    )
    where dummy_msisdn_key == toLong(sqlsubstr(date_dt, 1, 2)) and snapshotDate == add_days_yyyymmdd(toInt(concat(sqlsubstr(date_dt, 1, 4), sqlsubstr(date_dt, 6, 7), sqlsubstr(date_dt, 9, 10))),8) and service_type_partition == toStr("Four Sun Weeks Avg") and event_type in ("VOUCHER", "VTU DUMP", "DYA", "DEMAND", "MOD FASTLINK", "MOD VOICE", "MOD DATA", "APPRechg", "Data Reset", "Airtime Sales", "SP ECW&DYA", "SP Smart APP", "SP Data Reset") and dow == toStr("SUN")
    HASH PARTITION toLong(sqlsubstr(date_dt, 1, 2)) INTO 1 PARTITIONS

define schema Cs18UsageClusterByMsisdn9 as
  date_dt: String,
  dow: String,
  amount: Double,
  event_type: String
end

define hdfs origin Cs18UsageClusterByMsisdn9Lz as
  json config Cs18UsageClusterByMsisdn9Config as
  "schemaName": "Cs18UsageClusterByMsisdn9"
  "connName": "fs:hdfs:Hdfs_Con"
  "formatInfo": {"fmt":"Parquet"}
  "dataFolders" : ["/user/hive/dataops_prod/cs18_usage_cluster_by_msisdn_NEW/date_key={{DATA_DATE_9}}/service_type=SmartApps","/user/hive/dataops_prod/cs18_usage_cluster_by_msisdn_NEW/date_key={{DATA_DATE_9}}/service_type=PAYMENTS"]
  end
end

update entity com.mtn.ngusagecluster.UsageClusterBasePackage.UsageClusterBaseEntity from schema Cs18UsageClusterByMsisdn9
  using parameters (
    date_dt_in = add_days_yyyymmdd(toInt(concat(sqlsubstr(date_dt, 1, 4), sqlsubstr(date_dt, 6, 7), sqlsubstr(date_dt, 9, 10))),9),
    dow_in = dow,
    event_type_in = toStr("Four Sun Weeks Avg"),
    amount_in = round(amount, 0)
  )
  where dummy_msisdn_key == toLong(sqlsubstr(date_dt, 1, 2)) and snapshotDate == add_days_yyyymmdd(toInt(concat(sqlsubstr(date_dt, 1, 4), sqlsubstr(date_dt, 6, 7), sqlsubstr(date_dt, 9, 10))),9) and service_type_partition == toStr("Four Sun Weeks Avg") and event_type in ("VOUCHER", "VTU DUMP", "DYA", "DEMAND", "MOD FASTLINK", "MOD VOICE", "MOD DATA", "APPRechg", "Data Reset", "Airtime Sales", "SP ECW&DYA", "SP Smart APP", "SP Data Reset") and dow == toStr("SUN")
  HASH PARTITION toLong(sqlsubstr(date_dt, 1, 2)) INTO 1 PARTITIONS

define schema Cs18UsageClusterByMsisdn10 as
  date_dt: String,
  dow: String,
  amount: Double,
  event_type: String
end

define hdfs origin Cs18UsageClusterByMsisdn10Lz as
  json config Cs18UsageClusterByMsisdn10Config as
  "schemaName": "Cs18UsageClusterByMsisdn10"
  "connName": "fs:hdfs:Hdfs_Con"
  "formatInfo": {"fmt":"Parquet"}
  "dataFolders" : ["/user/hive/dataops_prod/cs18_usage_cluster_by_msisdn_NEW/date_key={{DATA_DATE_10}}/service_type=SmartApps","/user/hive/dataops_prod/cs18_usage_cluster_by_msisdn_NEW/date_key={{DATA_DATE_10}}/service_type=PAYMENTS"]
  end
end

update entity com.mtn.ngusagecluster.UsageClusterBasePackage.UsageClusterBaseEntity from schema Cs18UsageClusterByMsisdn10
  using parameters (
    date_dt_in = add_days_yyyymmdd(toInt(concat(sqlsubstr(date_dt, 1, 4), sqlsubstr(date_dt, 6, 7), sqlsubstr(date_dt, 9, 10))),10),
    dow_in = dow,
    event_type_in = toStr("Four Sun Weeks Avg"),
    amount_in = round(amount, 0)
  )
  where dummy_msisdn_key == toLong(sqlsubstr(date_dt, 1, 2)) and snapshotDate == add_days_yyyymmdd(toInt(concat(sqlsubstr(date_dt, 1, 4), sqlsubstr(date_dt, 6, 7), sqlsubstr(date_dt, 9, 10))),10) and service_type_partition == toStr("Four Sun Weeks Avg") and event_type in ("VOUCHER", "VTU DUMP", "DYA", "DEMAND", "MOD FASTLINK", "MOD VOICE", "MOD DATA", "APPRechg", "Data Reset", "Airtime Sales", "SP ECW&DYA", "SP Smart APP", "SP Data Reset") and dow == toStr("SUN")
  HASH PARTITION toLong(sqlsubstr(date_dt, 1, 2)) INTO 1 PARTITIONS

define schema Cs18UsageClusterByMsisdn11 as
  date_dt: String,
  dow: String,
  amount: Double,
  event_type: String
end

define hdfs origin Cs18UsageClusterByMsisdn11Lz as
  json config Cs18UsageClusterByMsisdn11Config as
  "schemaName": "Cs18UsageClusterByMsisdn11"
  "connName": "fs:hdfs:Hdfs_Con"
  "formatInfo": {"fmt":"Parquet"}
  "dataFolders" : ["/user/hive/dataops_prod/cs18_usage_cluster_by_msisdn_NEW/date_key={{DATA_DATE_11}}/service_type=SmartApps","/user/hive/dataops_prod/cs18_usage_cluster_by_msisdn_NEW/date_key={{DATA_DATE_11}}/service_type=PAYMENTS"]
  end
end

update entity com.mtn.ngusagecluster.UsageClusterBasePackage.UsageClusterBaseEntity from schema Cs18UsageClusterByMsisdn11
  using parameters (
    date_dt_in = add_days_yyyymmdd(toInt(concat(sqlsubstr(date_dt, 1, 4), sqlsubstr(date_dt, 6, 7), sqlsubstr(date_dt, 9, 10))),11),
    dow_in = dow,
    event_type_in = toStr("Four Sun Weeks Avg"),
    amount_in = round(amount, 0)
  )
  where dummy_msisdn_key == toLong(sqlsubstr(date_dt, 1, 2)) and snapshotDate == add_days_yyyymmdd(toInt(concat(sqlsubstr(date_dt, 1, 4), sqlsubstr(date_dt, 6, 7), sqlsubstr(date_dt, 9, 10))),11) and service_type_partition == toStr("Four Sun Weeks Avg") and event_type in ("VOUCHER", "VTU DUMP", "DYA", "DEMAND", "MOD FASTLINK", "MOD VOICE", "MOD DATA", "APPRechg", "Data Reset", "Airtime Sales", "SP ECW&DYA", "SP Smart APP", "SP Data Reset") and dow == toStr("SUN")
  HASH PARTITION toLong(sqlsubstr(date_dt, 1, 2)) INTO 1 PARTITIONS

define schema Cs18UsageClusterByMsisdn12 as
  date_dt: String,
  dow: String,
  amount: Double,
  event_type: String
end

define hdfs origin Cs18UsageClusterByMsisdn12Lz as
  json config Cs18UsageClusterByMsisdn12Config as
  "schemaName": "Cs18UsageClusterByMsisdn12"
  "connName": "fs:hdfs:Hdfs_Con"
  "formatInfo": {"fmt":"Parquet"}
  "dataFolders" : ["/user/hive/dataops_prod/cs18_usage_cluster_by_msisdn_NEW/date_key={{DATA_DATE_12}}/service_type=SmartApps","/user/hive/dataops_prod/cs18_usage_cluster_by_msisdn_NEW/date_key={{DATA_DATE_12}}/service_type=PAYMENTS"]
  end
end

update entity com.mtn.ngusagecluster.UsageClusterBasePackage.UsageClusterBaseEntity from schema Cs18UsageClusterByMsisdn12
  using parameters (
    date_dt_in = add_days_yyyymmdd(toInt(concat(sqlsubstr(date_dt, 1, 4), sqlsubstr(date_dt, 6, 7), sqlsubstr(date_dt, 9, 10))),12),
    dow_in = dow,
    event_type_in = toStr("Four Sun Weeks Avg"),
    amount_in = round(amount, 0)
  )
  where dummy_msisdn_key == toLong(sqlsubstr(date_dt, 1, 2)) and snapshotDate == add_days_yyyymmdd(toInt(concat(sqlsubstr(date_dt, 1, 4), sqlsubstr(date_dt, 6, 7), sqlsubstr(date_dt, 9, 10))),12) and service_type_partition == toStr("Four Sun Weeks Avg") and event_type in ("VOUCHER", "VTU DUMP", "DYA", "DEMAND", "MOD FASTLINK", "MOD VOICE", "MOD DATA", "APPRechg", "Data Reset", "Airtime Sales", "SP ECW&DYA", "SP Smart APP", "SP Data Reset") and dow == toStr("SUN")
  HASH PARTITION toLong(sqlsubstr(date_dt, 1, 2)) INTO 1 PARTITIONS

define schema Cs18UsageClusterByMsisdn13 as
  date_dt: String,
  dow: String,
  amount: Double,
  event_type: String
end

define hdfs origin Cs18UsageClusterByMsisdn13Lz as
  json config Cs18UsageClusterByMsisdn13Config as
  "schemaName": "Cs18UsageClusterByMsisdn13"
  "connName": "fs:hdfs:Hdfs_Con"
  "formatInfo": {"fmt":"Parquet"}
  "dataFolders" : ["/user/hive/dataops_prod/cs18_usage_cluster_by_msisdn_NEW/date_key={{DATA_DATE_13}}/service_type=SmartApps","/user/hive/dataops_prod/cs18_usage_cluster_by_msisdn_NEW/date_key={{DATA_DATE_13}}/service_type=PAYMENTS"]
  end
end

update entity com.mtn.ngusagecluster.UsageClusterBasePackage.UsageClusterBaseEntity from schema Cs18UsageClusterByMsisdn13
  using parameters (
    date_dt_in = add_days_yyyymmdd(toInt(concat(sqlsubstr(date_dt, 1, 4), sqlsubstr(date_dt, 6, 7), sqlsubstr(date_dt, 9, 10))),13),
    dow_in = dow,
    event_type_in = toStr("Four Sun Weeks Avg"),
    amount_in = round(amount, 0)
  )
  where dummy_msisdn_key == toLong(sqlsubstr(date_dt, 1, 2)) and snapshotDate == add_days_yyyymmdd(toInt(concat(sqlsubstr(date_dt, 1, 4), sqlsubstr(date_dt, 6, 7), sqlsubstr(date_dt, 9, 10))),13) and service_type_partition == toStr("Four Sun Weeks Avg") and event_type in ("VOUCHER", "VTU DUMP", "DYA", "DEMAND", "MOD FASTLINK", "MOD VOICE", "MOD DATA", "APPRechg", "Data Reset", "Airtime Sales", "SP ECW&DYA", "SP Smart APP", "SP Data Reset") and dow == toStr("SUN")
  HASH PARTITION toLong(sqlsubstr(date_dt, 1, 2)) INTO 1 PARTITIONS

define schema Cs18UsageClusterByMsisdn14 as
  date_dt: String,
  dow: String,
  amount: Double,
  event_type: String
end

define hdfs origin Cs18UsageClusterByMsisdn14Lz as
  json config Cs18UsageClusterByMsisdn14Config as
  "schemaName": "Cs18UsageClusterByMsisdn14"
  "connName": "fs:hdfs:Hdfs_Con"
  "formatInfo": {"fmt":"Parquet"}
  "dataFolders" : ["/user/hive/dataops_prod/cs18_usage_cluster_by_msisdn_NEW/date_key={{DATA_DATE_14}}/service_type=SmartApps","/user/hive/dataops_prod/cs18_usage_cluster_by_msisdn_NEW/date_key={{DATA_DATE_14}}/service_type=PAYMENTS"]
  end
end

update entity com.mtn.ngusagecluster.UsageClusterBasePackage.UsageClusterBaseEntity from schema Cs18UsageClusterByMsisdn14
  using parameters (
    date_dt_in = add_days_yyyymmdd(toInt(concat(sqlsubstr(date_dt, 1, 4), sqlsubstr(date_dt, 6, 7), sqlsubstr(date_dt, 9, 10))),14),
    dow_in = dow,
    event_type_in = toStr("Four Sun Weeks Avg"),
    amount_in = round(amount, 0)
  )
  where dummy_msisdn_key == toLong(sqlsubstr(date_dt, 1, 2)) and snapshotDate == add_days_yyyymmdd(toInt(concat(sqlsubstr(date_dt, 1, 4), sqlsubstr(date_dt, 6, 7), sqlsubstr(date_dt, 9, 10))),14) and service_type_partition == toStr("Four Sun Weeks Avg") and event_type in ("VOUCHER", "VTU DUMP", "DYA", "DEMAND", "MOD FASTLINK", "MOD VOICE", "MOD DATA", "APPRechg", "Data Reset", "Airtime Sales", "SP ECW&DYA", "SP Smart APP", "SP Data Reset") and dow == toStr("SUN")
  HASH PARTITION toLong(sqlsubstr(date_dt, 1, 2)) INTO 1 PARTITIONS

define schema Cs18UsageClusterByMsisdn15 as
  date_dt: String,
  dow: String,
  amount: Double,
  event_type: String
end

define hdfs origin Cs18UsageClusterByMsisdn15Lz as
  json config Cs18UsageClusterByMsisdn15Config as
  "schemaName": "Cs18UsageClusterByMsisdn15"
  "connName": "fs:hdfs:Hdfs_Con"
  "formatInfo": {"fmt":"Parquet"}
  "dataFolders" : ["/user/hive/dataops_prod/cs18_usage_cluster_by_msisdn_NEW/date_key={{DATA_DATE_15}}/service_type=SmartApps","/user/hive/dataops_prod/cs18_usage_cluster_by_msisdn_NEW/date_key={{DATA_DATE_15}}/service_type=PAYMENTS"]
  end
end

update entity com.mtn.ngusagecluster.UsageClusterBasePackage.UsageClusterBaseEntity from schema Cs18UsageClusterByMsisdn15
  using parameters (
    date_dt_in = add_days_yyyymmdd(toInt(concat(sqlsubstr(date_dt, 1, 4), sqlsubstr(date_dt, 6, 7), sqlsubstr(date_dt, 9, 10))),15),
    dow_in = dow,
    event_type_in = toStr("Four Sun Weeks Avg"),
    amount_in = round(amount, 0)
  )
  where dummy_msisdn_key == toLong(sqlsubstr(date_dt, 1, 2)) and snapshotDate == add_days_yyyymmdd(toInt(concat(sqlsubstr(date_dt, 1, 4), sqlsubstr(date_dt, 6, 7), sqlsubstr(date_dt, 9, 10))),15) and service_type_partition == toStr("Four Sun Weeks Avg") and event_type in ("VOUCHER", "VTU DUMP", "DYA", "DEMAND", "MOD FASTLINK", "MOD VOICE", "MOD DATA", "APPRechg", "Data Reset", "Airtime Sales", "SP ECW&DYA", "SP Smart APP", "SP Data Reset") and dow == toStr("SUN")
  HASH PARTITION toLong(sqlsubstr(date_dt, 1, 2)) INTO 1 PARTITIONS

define schema Cs18UsageClusterByMsisdn16 as
  date_dt: String,
  dow: String,
  amount: Double,
  event_type: String
end

define hdfs origin Cs18UsageClusterByMsisdn16Lz as
  json config Cs18UsageClusterByMsisdn16Config as
  "schemaName": "Cs18UsageClusterByMsisdn16"
  "connName": "fs:hdfs:Hdfs_Con"
  "formatInfo": {"fmt":"Parquet"}
  "dataFolders" : ["/user/hive/dataops_prod/cs18_usage_cluster_by_msisdn_NEW/date_key={{DATA_DATE_16}}/service_type=SmartApps","/user/hive/dataops_prod/cs18_usage_cluster_by_msisdn_NEW/date_key={{DATA_DATE_16}}/service_type=PAYMENTS"]
  end
end

update entity com.mtn.ngusagecluster.UsageClusterBasePackage.UsageClusterBaseEntity from schema Cs18UsageClusterByMsisdn16
  using parameters (
    date_dt_in = add_days_yyyymmdd(toInt(concat(sqlsubstr(date_dt, 1, 4), sqlsubstr(date_dt, 6, 7), sqlsubstr(date_dt, 9, 10))),16),
    dow_in = dow,
    event_type_in = toStr("Four Sun Weeks Avg"),
    amount_in = round(amount, 0)
  )
  where dummy_msisdn_key == toLong(sqlsubstr(date_dt, 1, 2)) and snapshotDate == add_days_yyyymmdd(toInt(concat(sqlsubstr(date_dt, 1, 4), sqlsubstr(date_dt, 6, 7), sqlsubstr(date_dt, 9, 10))),16) and service_type_partition == toStr("Four Sun Weeks Avg") and event_type in ("VOUCHER", "VTU DUMP", "DYA", "DEMAND", "MOD FASTLINK", "MOD VOICE", "MOD DATA", "APPRechg", "Data Reset", "Airtime Sales", "SP ECW&DYA", "SP Smart APP", "SP Data Reset") and dow == toStr("SUN")
  HASH PARTITION toLong(sqlsubstr(date_dt, 1, 2)) INTO 1 PARTITIONS

define schema Cs18UsageClusterByMsisdn17 as
  date_dt: String,
  dow: String,
  amount: Double,
  event_type: String
end

define hdfs origin Cs18UsageClusterByMsisdn17Lz as
  json config Cs18UsageClusterByMsisdn17Config as
  "schemaName": "Cs18UsageClusterByMsisdn17"
  "connName": "fs:hdfs:Hdfs_Con"
  "formatInfo": {"fmt":"Parquet"}
  "dataFolders" : ["/user/hive/dataops_prod/cs18_usage_cluster_by_msisdn_NEW/date_key={{DATA_DATE_17}}/service_type=SmartApps","/user/hive/dataops_prod/cs18_usage_cluster_by_msisdn_NEW/date_key={{DATA_DATE_17}}/service_type=PAYMENTS"]
  end
end

update entity com.mtn.ngusagecluster.UsageClusterBasePackage.UsageClusterBaseEntity from schema Cs18UsageClusterByMsisdn17
  using parameters (
    date_dt_in = add_days_yyyymmdd(toInt(concat(sqlsubstr(date_dt, 1, 4), sqlsubstr(date_dt, 6, 7), sqlsubstr(date_dt, 9, 10))),17),
    dow_in = dow,
    event_type_in = toStr("Four Sun Weeks Avg"),
    amount_in = round(amount, 0)
  )
  where dummy_msisdn_key == toLong(sqlsubstr(date_dt, 1, 2)) and snapshotDate == add_days_yyyymmdd(toInt(concat(sqlsubstr(date_dt, 1, 4), sqlsubstr(date_dt, 6, 7), sqlsubstr(date_dt, 9, 10))),17) and service_type_partition == toStr("Four Sun Weeks Avg") and event_type in ("VOUCHER", "VTU DUMP", "DYA", "DEMAND", "MOD FASTLINK", "MOD VOICE", "MOD DATA", "APPRechg", "Data Reset", "Airtime Sales", "SP ECW&DYA", "SP Smart APP", "SP Data Reset") and dow == toStr("SUN")
  HASH PARTITION toLong(sqlsubstr(date_dt, 1, 2)) INTO 1 PARTITIONS

define schema Cs18UsageClusterByMsisdn18 as
  date_dt: String,
  dow: String,
  amount: Double,
  event_type: String
end

define hdfs origin Cs18UsageClusterByMsisdn18Lz as
  json config Cs18UsageClusterByMsisdn18Config as
  "schemaName": "Cs18UsageClusterByMsisdn18"
  "connName": "fs:hdfs:Hdfs_Con"
  "formatInfo": {"fmt":"Parquet"}
  "dataFolders" : ["/user/hive/dataops_prod/cs18_usage_cluster_by_msisdn_NEW/date_key={{DATA_DATE_18}}/service_type=SmartApps","/user/hive/dataops_prod/cs18_usage_cluster_by_msisdn_NEW/date_key={{DATA_DATE_18}}/service_type=PAYMENTS"]
  end
end

update entity com.mtn.ngusagecluster.UsageClusterBasePackage.UsageClusterBaseEntity from schema Cs18UsageClusterByMsisdn18
  using parameters (
    date_dt_in = add_days_yyyymmdd(toInt(concat(sqlsubstr(date_dt, 1, 4), sqlsubstr(date_dt, 6, 7), sqlsubstr(date_dt, 9, 10))),18),
    dow_in = dow,
    event_type_in = toStr("Four Sun Weeks Avg"),
    amount_in = round(amount, 0)
  )
  where dummy_msisdn_key == toLong(sqlsubstr(date_dt, 1, 2)) and snapshotDate == add_days_yyyymmdd(toInt(concat(sqlsubstr(date_dt, 1, 4), sqlsubstr(date_dt, 6, 7), sqlsubstr(date_dt, 9, 10))),18) and service_type_partition == toStr("Four Sun Weeks Avg") and event_type in ("VOUCHER", "VTU DUMP", "DYA", "DEMAND", "MOD FASTLINK", "MOD VOICE", "MOD DATA", "APPRechg", "Data Reset", "Airtime Sales", "SP ECW&DYA", "SP Smart APP", "SP Data Reset") and dow == toStr("SUN")
  HASH PARTITION toLong(sqlsubstr(date_dt, 1, 2)) INTO 1 PARTITIONS

define schema Cs18UsageClusterByMsisdn19 as
  date_dt: String,
  dow: String,
  amount: Double,
  event_type: String
end

define hdfs origin Cs18UsageClusterByMsisdn19Lz as
  json config Cs18UsageClusterByMsisdn19Config as
  "schemaName": "Cs18UsageClusterByMsisdn19"
  "connName": "fs:hdfs:Hdfs_Con"
  "formatInfo": {"fmt":"Parquet"}
  "dataFolders" : ["/user/hive/dataops_prod/cs18_usage_cluster_by_msisdn_NEW/date_key={{DATA_DATE_19}}/service_type=SmartApps","/user/hive/dataops_prod/cs18_usage_cluster_by_msisdn_NEW/date_key={{DATA_DATE_19}}/service_type=PAYMENTS"]
  end
end

update entity com.mtn.ngusagecluster.UsageClusterBasePackage.UsageClusterBaseEntity from schema Cs18UsageClusterByMsisdn19
  using parameters (
    date_dt_in = add_days_yyyymmdd(toInt(concat(sqlsubstr(date_dt, 1, 4), sqlsubstr(date_dt, 6, 7), sqlsubstr(date_dt, 9, 10))),19),
    dow_in = dow,
    event_type_in = toStr("Four Sun Weeks Avg"),
    amount_in = round(amount, 0)
  )
  where dummy_msisdn_key == toLong(sqlsubstr(date_dt, 1, 2)) and snapshotDate == add_days_yyyymmdd(toInt(concat(sqlsubstr(date_dt, 1, 4), sqlsubstr(date_dt, 6, 7), sqlsubstr(date_dt, 9, 10))),19) and service_type_partition == toStr("Four Sun Weeks Avg") and event_type in ("VOUCHER", "VTU DUMP", "DYA", "DEMAND", "MOD FASTLINK", "MOD VOICE", "MOD DATA", "APPRechg", "Data Reset", "Airtime Sales", "SP ECW&DYA", "SP Smart APP", "SP Data Reset") and dow == toStr("SUN")
  HASH PARTITION toLong(sqlsubstr(date_dt, 1, 2)) INTO 1 PARTITIONS

define schema Cs18UsageClusterByMsisdn20 as
  date_dt: String,
  dow: String,
  amount: Double,
  event_type: String
end

define hdfs origin Cs18UsageClusterByMsisdn20Lz as
  json config Cs18UsageClusterByMsisdn20Config as
  "schemaName": "Cs18UsageClusterByMsisdn20"
  "connName": "fs:hdfs:Hdfs_Con"
  "formatInfo": {"fmt":"Parquet"}
  "dataFolders" : ["/user/hive/dataops_prod/cs18_usage_cluster_by_msisdn_NEW/date_key={{DATA_DATE_20}}/service_type=SmartApps","/user/hive/dataops_prod/cs18_usage_cluster_by_msisdn_NEW/date_key={{DATA_DATE_20}}/service_type=PAYMENTS"]
  end
end

update entity com.mtn.ngusagecluster.UsageClusterBasePackage.UsageClusterBaseEntity from schema Cs18UsageClusterByMsisdn20
  using parameters (
    date_dt_in = add_days_yyyymmdd(toInt(concat(sqlsubstr(date_dt, 1, 4), sqlsubstr(date_dt, 6, 7), sqlsubstr(date_dt, 9, 10))),20),
    dow_in = dow,
    event_type_in = toStr("Four Sun Weeks Avg"),
    amount_in = round(amount, 0)
  )
  where dummy_msisdn_key == toLong(sqlsubstr(date_dt, 1, 2)) and snapshotDate == add_days_yyyymmdd(toInt(concat(sqlsubstr(date_dt, 1, 4), sqlsubstr(date_dt, 6, 7), sqlsubstr(date_dt, 9, 10))),20) and service_type_partition == toStr("Four Sun Weeks Avg") and event_type in ("VOUCHER", "VTU DUMP", "DYA", "DEMAND", "MOD FASTLINK", "MOD VOICE", "MOD DATA", "APPRechg", "Data Reset", "Airtime Sales", "SP ECW&DYA", "SP Smart APP", "SP Data Reset") and dow == toStr("SUN")
  HASH PARTITION toLong(sqlsubstr(date_dt, 1, 2)) INTO 1 PARTITIONS

define schema Cs18UsageClusterByMsisdn21 as
  date_dt: String,
  dow: String,
  amount: Double,
  event_type: String
end

define hdfs origin Cs18UsageClusterByMsisdn21Lz as
  json config Cs18UsageClusterByMsisdn21Config as
  "schemaName": "Cs18UsageClusterByMsisdn21"
  "connName": "fs:hdfs:Hdfs_Con"
  "formatInfo": {"fmt":"Parquet"}
  "dataFolders" : ["/user/hive/dataops_prod/cs18_usage_cluster_by_msisdn_NEW/date_key={{DATA_DATE_21}}/service_type=SmartApps","/user/hive/dataops_prod/cs18_usage_cluster_by_msisdn_NEW/date_key={{DATA_DATE_21}}/service_type=PAYMENTS"]
  end
end

update entity com.mtn.ngusagecluster.UsageClusterBasePackage.UsageClusterBaseEntity from schema Cs18UsageClusterByMsisdn21
  using parameters (
    date_dt_in = add_days_yyyymmdd(toInt(concat(sqlsubstr(date_dt, 1, 4), sqlsubstr(date_dt, 6, 7), sqlsubstr(date_dt, 9, 10))),21),
    dow_in = dow,
    event_type_in = toStr("Four Sun Weeks Avg"),
    amount_in = round(amount, 0)
  )
  where dummy_msisdn_key == toLong(sqlsubstr(date_dt, 1, 2)) and snapshotDate == add_days_yyyymmdd(toInt(concat(sqlsubstr(date_dt, 1, 4), sqlsubstr(date_dt, 6, 7), sqlsubstr(date_dt, 9, 10))),21) and service_type_partition == toStr("Four Sun Weeks Avg") and event_type in ("VOUCHER", "VTU DUMP", "DYA", "DEMAND", "MOD FASTLINK", "MOD VOICE", "MOD DATA", "APPRechg", "Data Reset", "Airtime Sales", "SP ECW&DYA", "SP Smart APP", "SP Data Reset") and dow == toStr("SUN")
  HASH PARTITION toLong(sqlsubstr(date_dt, 1, 2)) INTO 1 PARTITIONS

define schema Cs18UsageClusterByMsisdn22 as
  date_dt: String,
  dow: String,
  amount: Double,
  event_type: String
end

define hdfs origin Cs18UsageClusterByMsisdn22Lz as
  json config Cs18UsageClusterByMsisdn22Config as
  "schemaName": "Cs18UsageClusterByMsisdn22"
  "connName": "fs:hdfs:Hdfs_Con"
  "formatInfo": {"fmt":"Parquet"}
  "dataFolders" : ["/user/hive/dataops_prod/cs18_usage_cluster_by_msisdn_NEW/date_key={{DATA_DATE_22}}/service_type=SmartApps","/user/hive/dataops_prod/cs18_usage_cluster_by_msisdn_NEW/date_key={{DATA_DATE_22}}/service_type=PAYMENTS"]
  end
end

update entity com.mtn.ngusagecluster.UsageClusterBasePackage.UsageClusterBaseEntity from schema Cs18UsageClusterByMsisdn22
  using parameters (
    date_dt_in = add_days_yyyymmdd(toInt(concat(sqlsubstr(date_dt, 1, 4), sqlsubstr(date_dt, 6, 7), sqlsubstr(date_dt, 9, 10))),22),
    dow_in = dow,
    event_type_in = toStr("Four Sun Weeks Avg"),
    amount_in = round(amount, 0)
  )
  where dummy_msisdn_key == toLong(sqlsubstr(date_dt, 1, 2)) and snapshotDate == add_days_yyyymmdd(toInt(concat(sqlsubstr(date_dt, 1, 4), sqlsubstr(date_dt, 6, 7), sqlsubstr(date_dt, 9, 10))),22) and service_type_partition == toStr("Four Sun Weeks Avg") and event_type in ("VOUCHER", "VTU DUMP", "DYA", "DEMAND", "MOD FASTLINK", "MOD VOICE", "MOD DATA", "APPRechg", "Data Reset", "Airtime Sales", "SP ECW&DYA", "SP Smart APP", "SP Data Reset") and dow == toStr("SUN")
  HASH PARTITION toLong(sqlsubstr(date_dt, 1, 2)) INTO 1 PARTITIONS

define schema Cs18UsageClusterByMsisdn23 as
  date_dt: String,
  dow: String,
  amount: Double,
  event_type: String
end

define hdfs origin Cs18UsageClusterByMsisdn23Lz as
  json config Cs18UsageClusterByMsisdn23Config as
  "schemaName": "Cs18UsageClusterByMsisdn23"
  "connName": "fs:hdfs:Hdfs_Con"
  "formatInfo": {"fmt":"Parquet"}
  "dataFolders" : ["/user/hive/dataops_prod/cs18_usage_cluster_by_msisdn_NEW/date_key={{DATA_DATE_23}}/service_type=SmartApps","/user/hive/dataops_prod/cs18_usage_cluster_by_msisdn_NEW/date_key={{DATA_DATE_23}}/service_type=PAYMENTS"]
  end
end

update entity com.mtn.ngusagecluster.UsageClusterBasePackage.UsageClusterBaseEntity from schema Cs18UsageClusterByMsisdn23
  using parameters (
    date_dt_in = add_days_yyyymmdd(toInt(concat(sqlsubstr(date_dt, 1, 4), sqlsubstr(date_dt, 6, 7), sqlsubstr(date_dt, 9, 10))),23),
    dow_in = dow,
    event_type_in = toStr("Four Sun Weeks Avg"),
    amount_in = round(amount, 0)
  )
  where dummy_msisdn_key == toLong(sqlsubstr(date_dt, 1, 2)) and snapshotDate == add_days_yyyymmdd(toInt(concat(sqlsubstr(date_dt, 1, 4), sqlsubstr(date_dt, 6, 7), sqlsubstr(date_dt, 9, 10))),23) and service_type_partition == toStr("Four Sun Weeks Avg") and event_type in ("VOUCHER", "VTU DUMP", "DYA", "DEMAND", "MOD FASTLINK", "MOD VOICE", "MOD DATA", "APPRechg", "Data Reset", "Airtime Sales", "SP ECW&DYA", "SP Smart APP", "SP Data Reset") and dow == toStr("SUN")
  HASH PARTITION toLong(sqlsubstr(date_dt, 1, 2)) INTO 1 PARTITIONS

define schema Cs18UsageClusterByMsisdn24 as
  date_dt: String,
  dow: String,
  amount: Double,
  event_type: String
end

define hdfs origin Cs18UsageClusterByMsisdn24Lz as
  json config Cs18UsageClusterByMsisdn24Config as
  "schemaName": "Cs18UsageClusterByMsisdn24"
  "connName": "fs:hdfs:Hdfs_Con"
  "formatInfo": {"fmt":"Parquet"}
  "dataFolders" : ["/user/hive/dataops_prod/cs18_usage_cluster_by_msisdn_NEW/date_key={{DATA_DATE_24}}/service_type=SmartApps","/user/hive/dataops_prod/cs18_usage_cluster_by_msisdn_NEW/date_key={{DATA_DATE_24}}/service_type=PAYMENTS"]
  end
end

update entity com.mtn.ngusagecluster.UsageClusterBasePackage.UsageClusterBaseEntity from schema Cs18UsageClusterByMsisdn24
  using parameters (
    date_dt_in = add_days_yyyymmdd(toInt(concat(sqlsubstr(date_dt, 1, 4), sqlsubstr(date_dt, 6, 7), sqlsubstr(date_dt, 9, 10))),24),
    dow_in = dow,
    event_type_in = toStr("Four Sun Weeks Avg"),
    amount_in = round(amount, 0)
  )
  where dummy_msisdn_key == toLong(sqlsubstr(date_dt, 1, 2)) and snapshotDate == add_days_yyyymmdd(toInt(concat(sqlsubstr(date_dt, 1, 4), sqlsubstr(date_dt, 6, 7), sqlsubstr(date_dt, 9, 10))),24) and service_type_partition == toStr("Four Sun Weeks Avg") and event_type in ("VOUCHER", "VTU DUMP", "DYA", "DEMAND", "MOD FASTLINK", "MOD VOICE", "MOD DATA", "APPRechg", "Data Reset", "Airtime Sales", "SP ECW&DYA", "SP Smart APP", "SP Data Reset") and dow == toStr("SUN")
  HASH PARTITION toLong(sqlsubstr(date_dt, 1, 2)) INTO 1 PARTITIONS

define schema Cs18UsageClusterByMsisdn25 as
  date_dt: String,
  dow: String,
  amount: Double,
  event_type: String
end

define hdfs origin Cs18UsageClusterByMsisdn25Lz as
  json config Cs18UsageClusterByMsisdn25Config as
  "schemaName": "Cs18UsageClusterByMsisdn25"
  "connName": "fs:hdfs:Hdfs_Con"
  "formatInfo": {"fmt":"Parquet"}
  "dataFolders" : ["/user/hive/dataops_prod/cs18_usage_cluster_by_msisdn_NEW/date_key={{DATA_DATE_25}}/service_type=SmartApps","/user/hive/dataops_prod/cs18_usage_cluster_by_msisdn_NEW/date_key={{DATA_DATE_25}}/service_type=PAYMENTS"]
  end
end

update entity com.mtn.ngusagecluster.UsageClusterBasePackage.UsageClusterBaseEntity from schema Cs18UsageClusterByMsisdn25
  using parameters (
    date_dt_in = add_days_yyyymmdd(toInt(concat(sqlsubstr(date_dt, 1, 4), sqlsubstr(date_dt, 6, 7), sqlsubstr(date_dt, 9, 10))),25),
    dow_in = dow,
    event_type_in = toStr("Four Sun Weeks Avg"),
    amount_in = round(amount, 0)
  )
  where dummy_msisdn_key == toLong(sqlsubstr(date_dt, 1, 2)) and snapshotDate == add_days_yyyymmdd(toInt(concat(sqlsubstr(date_dt, 1, 4), sqlsubstr(date_dt, 6, 7), sqlsubstr(date_dt, 9, 10))),25) and service_type_partition == toStr("Four Sun Weeks Avg") and event_type in ("VOUCHER", "VTU DUMP", "DYA", "DEMAND", "MOD FASTLINK", "MOD VOICE", "MOD DATA", "APPRechg", "Data Reset", "Airtime Sales", "SP ECW&DYA", "SP Smart APP", "SP Data Reset") and dow == toStr("SUN")
  HASH PARTITION toLong(sqlsubstr(date_dt, 1, 2)) INTO 1 PARTITIONS

define schema Cs18UsageClusterByMsisdn26 as
  date_dt: String,
  dow: String,
  amount: Double,
  event_type: String
end

define hdfs origin Cs18UsageClusterByMsisdn26Lz as
  json config Cs18UsageClusterByMsisdn26Config as
  "schemaName": "Cs18UsageClusterByMsisdn26"
  "connName": "fs:hdfs:Hdfs_Con"
  "formatInfo": {"fmt":"Parquet"}
  "dataFolders" : ["/user/hive/dataops_prod/cs18_usage_cluster_by_msisdn_NEW/date_key={{DATA_DATE_26}}/service_type=SmartApps","/user/hive/dataops_prod/cs18_usage_cluster_by_msisdn_NEW/date_key={{DATA_DATE_26}}/service_type=PAYMENTS"]
  end
end

update entity com.mtn.ngusagecluster.UsageClusterBasePackage.UsageClusterBaseEntity from schema Cs18UsageClusterByMsisdn26
  using parameters (
    date_dt_in = add_days_yyyymmdd(toInt(concat(sqlsubstr(date_dt, 1, 4), sqlsubstr(date_dt, 6, 7), sqlsubstr(date_dt, 9, 10))),26),
    dow_in = dow,
    event_type_in = toStr("Four Sun Weeks Avg"),
    amount_in = round(amount, 0)
  )
  where dummy_msisdn_key == toLong(sqlsubstr(date_dt, 1, 2)) and snapshotDate == add_days_yyyymmdd(toInt(concat(sqlsubstr(date_dt, 1, 4), sqlsubstr(date_dt, 6, 7), sqlsubstr(date_dt, 9, 10))),26) and service_type_partition == toStr("Four Sun Weeks Avg") and event_type in ("VOUCHER", "VTU DUMP", "DYA", "DEMAND", "MOD FASTLINK", "MOD VOICE", "MOD DATA", "APPRechg", "Data Reset", "Airtime Sales", "SP ECW&DYA", "SP Smart APP", "SP Data Reset") and dow == toStr("SUN")
  HASH PARTITION toLong(sqlsubstr(date_dt, 1, 2)) INTO 1 PARTITIONS

define schema Cs18UsageClusterByMsisdn27 as
  date_dt: String,
  dow: String,
  amount: Double,
  event_type: String
end

define hdfs origin Cs18UsageClusterByMsisdn27Lz as
  json config Cs18UsageClusterByMsisdn27Config as
  "schemaName": "Cs18UsageClusterByMsisdn27"
  "connName": "fs:hdfs:Hdfs_Con"
  "formatInfo": {"fmt":"Parquet"}
  "dataFolders" : ["/user/hive/dataops_prod/cs18_usage_cluster_by_msisdn_NEW/date_key={{DATA_DATE_27}}/service_type=SmartApps","/user/hive/dataops_prod/cs18_usage_cluster_by_msisdn_NEW/date_key={{DATA_DATE_27}}/service_type=PAYMENTS"]
  end
end

update entity com.mtn.ngusagecluster.UsageClusterBasePackage.UsageClusterBaseEntity from schema Cs18UsageClusterByMsisdn27
  using parameters (
    date_dt_in = add_days_yyyymmdd(toInt(concat(sqlsubstr(date_dt, 1, 4), sqlsubstr(date_dt, 6, 7), sqlsubstr(date_dt, 9, 10))),27),
    dow_in = dow,
    event_type_in = toStr("Four Sun Weeks Avg"),
    amount_in = round(amount, 0)
  )
  where dummy_msisdn_key == toLong(sqlsubstr(date_dt, 1, 2)) and snapshotDate == add_days_yyyymmdd(toInt(concat(sqlsubstr(date_dt, 1, 4), sqlsubstr(date_dt, 6, 7), sqlsubstr(date_dt, 9, 10))),27) and service_type_partition == toStr("Four Sun Weeks Avg") and event_type in ("VOUCHER", "VTU DUMP", "DYA", "DEMAND", "MOD FASTLINK", "MOD VOICE", "MOD DATA", "APPRechg", "Data Reset", "Airtime Sales", "SP ECW&DYA", "SP Smart APP", "SP Data Reset") and dow == toStr("SUN")
  HASH PARTITION toLong(sqlsubstr(date_dt, 1, 2)) INTO 1 PARTITIONS

define schema Cs18UsageClusterByMsisdn28 as
  date_dt: String,
  dow: String,
  amount: Double,
  event_type: String
end

define hdfs origin Cs18UsageClusterByMsisdn28Lz as
  json config Cs18UsageClusterByMsisdn28Config as
  "schemaName": "Cs18UsageClusterByMsisdn28"
  "connName": "fs:hdfs:Hdfs_Con"
  "formatInfo": {"fmt":"Parquet"}
  "dataFolders" : ["/user/hive/dataops_prod/cs18_usage_cluster_by_msisdn_NEW/date_key={{DATA_DATE_28}}/service_type=SmartApps","/user/hive/dataops_prod/cs18_usage_cluster_by_msisdn_NEW/date_key={{DATA_DATE_28}}/service_type=PAYMENTS"]
  end
end

update entity com.mtn.ngusagecluster.UsageClusterBasePackage.UsageClusterBaseEntity from schema Cs18UsageClusterByMsisdn28
  using parameters (
    date_dt_in = add_days_yyyymmdd(toInt(concat(sqlsubstr(date_dt, 1, 4), sqlsubstr(date_dt, 6, 7), sqlsubstr(date_dt, 9, 10))),28),
    dow_in = dow,
    event_type_in = toStr("Four Sun Weeks Avg"),
    amount_in = round(amount, 0)
  )
  where dummy_msisdn_key == toLong(sqlsubstr(date_dt, 1, 2)) and snapshotDate == add_days_yyyymmdd(toInt(concat(sqlsubstr(date_dt, 1, 4), sqlsubstr(date_dt, 6, 7), sqlsubstr(date_dt, 9, 10))),28) and service_type_partition == toStr("Four Sun Weeks Avg") and event_type in ("VOUCHER", "VTU DUMP", "DYA", "DEMAND", "MOD FASTLINK", "MOD VOICE", "MOD DATA", "APPRechg", "Data Reset", "Airtime Sales", "SP ECW&DYA", "SP Smart APP", "SP Data Reset") and dow == toStr("SUN")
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
      saveDataFolder: "/user/hive/siq/cs18_usage_cluster_by_msisdn_foursunweeksavg{{DEST_DOT_SNAPSHOT_ID}}"
      formatInfo: {fmt: Parquet, compression:"GZIP"}
      filePrefix: "NgUsageClusterFourSunWeeksAvg"
      fileSuffix: ".dat"
    end
  end
end
