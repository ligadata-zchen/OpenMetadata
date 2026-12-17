package base is com.mtn.ngusagecluster

Data Aggregation Package UsageClusterBasePackage as
  define schema Cs6CcnCdrSchema1 as
    roamingposition: String, 
    totalcharge_money: String, 
    serviceduration: String, 
    serviceclassid: String, 
    tdf1: String, 
    otherpartymsisdn_enrich: Long, 
    network_type_enrich_desc: String, 
    call_type_enrich_desc: String, 
    ma_da_amount_enrich: Double, 
    date_key: Int,
    service_type_enrich_desc: String
  end

  define hdfs origin Cs6CcnCdrSchema1Lz as
    json config Cs6CcnCdrSchema1Config as
    "schemaName": "Cs6CcnCdrSchema1"
    "connName": "fs:hdfs:Hdfs_Con"
    "formatInfo": {"fmt":"Parquet"}
    "dataFolders" : ["/FlareData/output_8/CS6_CCN_CDR/tbl_dt={{DATA_DATE}}/servicetypeenrich=VOICE","/FlareData/output_8/CS6_CCN_CDR/tbl_dt={{DATA_DATE}}/servicetypeenrich=SMS","/FlareData/output_8/CS6_CCN_CDR/tbl_dt={{DATA_DATE}}/servicetypeenrich=VoLTE"]
    end
  end

  update entity com.mtn.ngusagecluster.UsageClusterBasePackage.UsageClusterBaseEntity from schema Cs6CcnCdrSchema1
    using parameters (
      date_dt_in = concat(sqlsubstr(toStr(date_key), 1, 4), "-", sqlsubstr(toStr(date_key), 5, 6), "-", sqlsubstr(toStr(date_key), 7, 8)),
      dow_int = dayOfWeekFromYYYYMMDD(date_key),
      month_in = concat(sqlsubstr(toStr(date_key), 1, 4), "-", sqlsubstr(toStr(date_key), 5, 6)),
      service_class_id = serviceclassid,
      event_type = service_type_enrich_desc,
      totalcharge_money_in = round(toDouble(totalcharge_money),2),
      serviceduration_in = toDouble(serviceduration),
      event_count_in = 1,
      network_type_in = toStr("ONNET-INCOMING")
    )
    where msisdn_key == otherpartymsisdn_enrich and snapshotDate == date_key and bucket_id == otherpartymsisdn_enrich%127 and service_type_partition == toStr("ONNET-INCOMING") and call_type_enrich_desc = "OUTGOING" and ma_da_amount_enrich > 0 and regexNotMatch(toStr("ShortCod"), tdf1) and length(toStr(otherpartymsisdn_enrich)) > 9 and roamingposition <> "1" and network_type_enrich_desc = toStr("ONNET")
    HASH PARTITION otherpartymsisdn_enrich INTO 128 PARTITIONS

  define schema Cs6CcnCdrSchema2 as
    roamingposition: String, 
    totalcharge_money: String, 
    serviceduration: String, 
    serviceclassid: String, 
    tdf1: String, 
    otherpartymsisdn_enrich: Long, 
    network_type_enrich_desc: String, 
    call_type_enrich_desc: String, 
    ma_da_amount_enrich: Double, 
    date_key: Int,
    service_type_enrich_desc: String
  end

  define hdfs origin Cs6CcnCdrSchema2Lz as
    json config Cs6CcnCdrSchema2Config as
    "schemaName": "Cs6CcnCdrSchema2"
    "connName": "fs:hdfs:Hdfs_Con"
    "formatInfo": {"fmt":"Parquet"}
    "dataFolders" : ["/FlareData/output_8/CS6_CCN_CDR/tbl_dt={{DATA_DATE}}/servicetypeenrich=VOICE","/FlareData/output_8/CS6_CCN_CDR/tbl_dt={{DATA_DATE}}/servicetypeenrich=SMS","/FlareData/output_8/CS6_CCN_CDR/tbl_dt={{DATA_DATE}}/servicetypeenrich=VoLTE"]
    end
  end

  update entity com.mtn.ngusagecluster.UsageClusterBasePackage.UsageClusterBaseEntity from schema Cs6CcnCdrSchema2
    using parameters (
      date_dt_in = concat(sqlsubstr(toStr(date_key), 1, 4), "-", sqlsubstr(toStr(date_key), 5, 6), "-", sqlsubstr(toStr(date_key), 7, 8)),
      dow_int = dayOfWeekFromYYYYMMDD(date_key),
      month_in = concat(sqlsubstr(toStr(date_key), 1, 4), "-", sqlsubstr(toStr(date_key), 5, 6)),
      service_class_id = serviceclassid,
      event_type = service_type_enrich_desc,
      totalcharge_money_in = round(toDouble(totalcharge_money),2),
      serviceduration_in = toDouble(serviceduration),
      event_count_in = 1,
      network_type_in = toStr("ONNET-INCOMING")
    )
    where msisdn_key == otherpartymsisdn_enrich and snapshotDate == date_key and bucket_id == otherpartymsisdn_enrich%127 and service_type_partition == toStr("ONNET-INCOMING") and call_type_enrich_desc = "OUTGOING" and ma_da_amount_enrich > 0 and regexNotMatch(toStr("ShortCod"), tdf1) and length(toStr(otherpartymsisdn_enrich)) > 9 and service_type_enrich_desc = toStr("VoLTE") and network_type_enrich_desc = toStr("UNKNOWN")
    HASH PARTITION otherpartymsisdn_enrich INTO 128 PARTITIONS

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
     with path toStr("date_key=")+date_key+toStr("/service_type=")+service_part+toStr("/sub_part=0")+toStr("/")+toStr("bucket_id=")+bucket_id as partPath
   json config ngUsageClusterCfg as
      saveDataFolder: "/user/hive/siq/cs18_usage_cluster_by_msisdn_onnetincoming{{DEST_DOT_SNAPSHOT_ID}}"
      formatInfo: {fmt: Parquet, compression:"GZIP"}
      filePrefix: "NgUsageClusterOnnetIncoming"
      fileSuffix: ".dat"
    end
  end
end
