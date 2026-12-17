package base is com.mtn.ucl.gprs

Data Aggregation Package UsageClusterPackage as

  // =========================================================
  // (1) Origin #1: RAW GPRS CDR from cs6_ccn_cdr (main DA only)
  // =========================================================
  define schema GprsCdrSchema as
    msisdn_key: Long,
    das: String,
    extra3: String,
    date_key: Int,
    serviceclassid: String,
    cgi_enrich: String,
    locationmccmnc: String,
    roamingposition: String,
    tdf1: String,
    network_type_enrich_desc: String,
    call_type_enrich_desc: String,
    rattype: String,
    subscriptionidlocation: String,
    otherpartylocation: String,
    servicescenario: String,
    ratinggroup: String,
    hour_enrich: String,
    offer_ids: String,
    totalcharge_money: String,
    serviceduration: String,
    chargingcontextid: String,
    ma_amount_used: Double
    #servicetypeenrich: String
  end

  define hdfs origin GprsCdr as
    json config GprsCdrCfg as
      "schemaName": "GprsCdrSchema"
      "connName": "fs:hdfs:Hdfs_Con"
      "formatInfo": {"fmt":"Parquet"}
      "dataFolders" : ["/FlareData/output_8/CS6_CCN_CDR/tbl_dt={{DATA_DATE}}/servicetypeenrich=GPRS"]
    end
  end

  // Main DA (da_id = "0") from RAW table
  update entity com.mtn.ucl.gprs.UsageClusterPackage.UsageClusterEntity from schema GprsCdrSchema
    using parameters (
      da_id="0",
      dd_amount=abs(toDouble(split_part(split_part(das,"#",2),"~",4))),
      tdf1_in=regexMatch(toStr("ShortCod"),toStr(tdf1)),
      amount=abs(toDouble(split_part(split_part(das,"#",2),"~",4))),
      das=das,
      duration=case
        when toDouble(serviceduration) == 0.0 then 0.0
        when toDouble(totalcharge_money) == 0.0 and toDouble(serviceduration) > 0.0 then toDouble(serviceduration)
        when toDouble(totalcharge_money) == ma_amount_used and ma_amount_used > 0.0 then toDouble(serviceduration)
        when toDouble(serviceduration) > 0.0 and ma_amount_used > 0.0 then (ma_amount_used/toDouble(totalcharge_money))*abs(toDouble(serviceduration))
        else 0.0
      end,
      event_count=case when (abs(ma_amount_used) > 0 or abs(toDouble(serviceduration)) > 0) then 1 else 0 end,
      servicetypeenrich="GPRS",
      serviceclassid=serviceclassid,
      cgi_enrich=cgi_enrich,
      locationmccmnc=locationmccmnc,
      roamingposition=roamingposition,
      network_type_enrich_desc=network_type_enrich_desc,
      call_type_enrich_desc=call_type_enrich_desc,
      rattype=rattype,
      subscriptionidlocation=subscriptionidlocation,
      otherpartylocation=otherpartylocation,
      servicescenario=servicescenario,
      ratinggroup=ratinggroup,
      hour_enrich=hour_enrich,
      offer_id=offer_ids,
      totalcharge_money=toDouble(totalcharge_money),
      serviceduration=toDouble(serviceduration),
      date_key=date_key #,
      #part_key=toInt(substr(reverse(toStr(msisdn_key)), 0, 1), -1),
      #is_valid_record=true
    )
  where customer_id == msisdn_key and snapshotDate == date_key and part_key == toInt(sqlsubstr(toStr(msisdn_key),toInt(length(toStr(msisdn_key))),toInt(length(toStr(msisdn_key))))) and (abs(toDouble(split_part(split_part(das,"#",2),"~",4))) + abs(toDouble(serviceduration))) <> 0 and SimpleFuncs.isRowInCurrentBuckets(SimpleFuncs.abs(SimpleFuncs.hc(msisdn_key) % 8))
  HASH PARTITION msisdn_key INTO 128 PARTITIONS


  // =========================================================
  // (2) Origin #2: Dedicated Accounts UNNEST source (p2)
  //     already has da_id/amount/duration per DA row
  // =========================================================
  define schema GprsDaUnnestSchema as
    version_label: String,
    msisdn_key: Long,
    da_id: String,
    serviceclassid: String,
    cgi_enrich: String,
    locationmccmnc: String,
    roamingposition: String,
    tdf1: String,
    network_type_enrich_desc: String,
    call_type_enrich_desc: String,
    rattype: String,
    subscriptionidlocation: String,
    otherpartylocation: String,
    servicescenario: String,
    ratinggroup: String,
    hour_enrich: String,
    offer_id: String,
    event_count: Long,
    amount: Double,
    duration: Double,
    date_key: Int,
    service_type: String
    #tbl_dt: Int,
    #part_key: Int
  end

  define hdfs origin GprsDaUnnest as
    json config GprsDaUnnestCfg as
      "schemaName": "GprsDaUnnestSchema"
      "connName": "fs:hdfs:Hdfs_Con"
      "formatInfo": {"fmt":"Parquet"}
      "dataFolders" : ["/app/hive/warehouse/flare_8.db/cs6_ccn_cdr_v1_unnest_p2/tbl_dt={{DATA_DATE}}/servicetypeenrich=GPRS"]
    end
  end

  // DA rows (already exploded) from UNNEST p2 table
  update entity com.mtn.ucl.gprs.UsageClusterPackage.UsageClusterEntity from schema GprsDaUnnestSchema
    using parameters (
      da_id=da_id,
      dd_amount=amount,
      tdf1_in=toBool(tdf1),
      amount=amount,
      das="",
      duration=duration,
      event_count=event_count,
      servicetypeenrich=service_type, #servicetypeenrich,
      serviceclassid=serviceclassid,
      cgi_enrich=cgi_enrich,
      locationmccmnc=locationmccmnc,
      roamingposition=roamingposition,
      network_type_enrich_desc=network_type_enrich_desc,
      call_type_enrich_desc=call_type_enrich_desc,
      rattype=rattype,
      subscriptionidlocation=subscriptionidlocation,
      otherpartylocation=otherpartylocation,
      servicescenario=servicescenario,
      ratinggroup=ratinggroup,
      hour_enrich=hour_enrich,
      offer_id=offer_id,
      totalcharge_money=0.0,
      serviceduration=0.0,
      date_key=date_key #,
      #part_key=toInt(substr(reverse(toStr(msisdn_key)), 0, 1), -1), #part_key
      #is_valid_record=true
    )
  where customer_id == msisdn_key and snapshotDate == date_key and part_key == toInt(sqlsubstr(toStr(msisdn_key),toInt(length(toStr(msisdn_key))), toInt(length(toStr(msisdn_key))))) and abs(amount) <> 0.0 and SimpleFuncs.isRowInCurrentBuckets(SimpleFuncs.abs(SimpleFuncs.hc(msisdn_key) % 8))
  HASH PARTITION msisdn_key INTO 128 PARTITIONS

#   // =========================================================
#  // (3) Origin Only get cgi if not exist on original sources
#  // =========================================================
#  define schema GeoSchema as
#    customer_id: Long,
#    bts_mu_site_id: String,
#    snapshotDate: Int,
#    #tbl_dt: Int,
#    #part_key: Int
#  end
#
#  define hdfs origin GeoLz as
#    json config GeoCfg as
#      "schemaName": "GeoSchema"
#      "connName": "fs:hdfs:Hdfs_Con"
#      "formatInfo": {"fmt":"Parquet"}
#      "dataFolders" : ["/user/hive/siq/stg_tmp_geolocation_l0_retainer_dsl/tbl_dt={{DATA_DATE}}"]
#    end
#  end
#
#  // cgi from Geo table
#  update entity com.mtn.ucl.gprs.UsageClusterPackage.UsageClusterEntity from schema GeoSchema
#    using parameters (
#      da_id="",
#      dd_amount=0.0,
#      tdf1="",
#      amount=0.0,
#      duration=0.0,
#      event_count=0,
#      servicetypeenrich="GPRS", #servicetypeenrich,
#      serviceclassid="",
#      bts_mu_site_id=bts_mu_site_id,
#      locationmccmnc="",
#      roamingposition="",
#      network_type_enrich_desc="",
#      call_type_enrich_desc="",
#      rattype="",
#      subscriptionidlocation="",
#      otherpartylocation="",
#      servicescenario=servicescenario,
#      ratinggroup="",
#      hour_enrich="",
#      offer_id="",
#      totalcharge_money=0.0,
#      serviceduration=0.0,
#      date_key=snapshotDate,
#      part_key=toInt(substr(reverse(toStr(customer_id)), 0, 1), -1), #part_key
#      is_valid_record=false
#    )
#  where customer_id == customer_id and snapshotDate == snapshotDate
#  HASH PARTITION customer_id INTO 128 PARTITIONS

  define hdfs destination gprsUsageDest as
    select    
    date_dt,
    dow,
    month,
    customer_id,
    subscriber_type,
    total_events,
    total_duration,
    da_id,
    product_id,
    offer_id,
    wallet_type,
    total_amount,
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
    serviceclassid,
    providermsisdn,
    hour_enrich,
    #r_subscriptionidlocation,
    subscriptionidlocation,
    state,
    region,
    country,
    operator,
    cgi_enrich,
    servedimei,
    accountgroupid,
    refresh_time,
    service_type, 
    snapshotDate,
    is_valid_record
    from entity com.mtn.ucl.gprs.UsageClusterPackage.UsageClusterEntity.UsageAgg
    partition by snapshotDate as tbl_dt
      with path toStr("date_key=")+tbl_dt+toStr("/service_type=GPRS")+toStr("/sub_part=")+toStr(part_key) as partPath
    json config gprsUsageCfg as
      #saveDataFolder: "/user/hive/siq/stg_tmp_usage_cluster_gprs_l0{{DEST_DOT_SNAPSHOT_ID}}"
      saveDataFolder: "/user/hive/siq/stg_tmp_usage_cluster_gprs_l0"
      formatInfo: {fmt: Parquet, compression: "GZIP"}
      filePrefix: "ucl.gprs.usage_cluster"
      fileSuffix: ".dat"
    end
  end
end
