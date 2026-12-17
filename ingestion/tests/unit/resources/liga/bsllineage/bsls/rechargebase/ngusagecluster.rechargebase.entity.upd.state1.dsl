package base is com.mtn.ngusagecluster

Data Aggregation Package UsageClusterBasePackage as
  define schema Cs6AirCdr as
    date_key: Int,
    msisdn_key: Long,
    cdr_type_main: String
  end

  define hdfs origin Cs6AirCdrLz as
    json config Cs6AirCdrConfig as
    "schemaName": "Cs6AirCdr"
    "connName": "fs:hdfs:Hdfs_Con"
    "formatInfo": {"fmt":"Parquet"}
    "dataFolders" : ["/FlareData/output_8/CS6_AIR_CDR/tbl_dt={{DATA_DATE}}"]
    end
  end

  update entity com.mtn.ngusagecluster.UsageClusterBasePackage.UsageClusterBaseEntity from schema Cs6AirCdr
    using parameters (
      date_dt_in = concat(sqlsubstr(toStr(date_key), 1, 4), "-", sqlsubstr(toStr(date_key), 5, 6), "-", sqlsubstr(toStr(date_key), 7, 8)),
      dow_int = dayOfWeekFromYYYYMMDD(date_key),
      month_in = concat(sqlsubstr(toStr(date_key), 1, 4), "-", sqlsubstr(toStr(date_key), 5, 6)),
      event_type_in = toStr("Recharge Base"),
      msisdn_key_col = toInt(msisdn_key)
    )
    where dummy_msisdn_key == toLong(replaceAll(toStr(date_key), toStr("-"), "")) and snapshotDate == date_key and service_type_partition == toStr("Recharge Base") and cdr_type_main == toStr("RR")
    HASH PARTITION toLong(date_key) INTO 1 PARTITIONS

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
      saveDataFolder: "/user/hive/siq/cs18_usage_cluster_by_msisdn_rechargebase{{DEST_DOT_SNAPSHOT_ID}}"
      formatInfo: {fmt: Parquet, compression:"GZIP"}
      filePrefix: "NgUsageClusterRechargeBase"
      fileSuffix: ".dat"
    end
  end
end
