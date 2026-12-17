// ===================================================================
// Data Aggregation Package
// ===================================================================
Data Aggregation Package Epg5GPackage as

  // -------------------- Input schema (MATCHES actual Parquet types) --------------------
  define schema Dpi5GSchema as
    chargingid: String,
    event_timestamp_enrich: Long,        # FoundType:int64_t
    recordopeningtime: Long,             # FoundType:int64_t
    changetime: String,
    duration: Long,                      # FoundType:int64_t
    ran_start_time_5g: String,
    ran_end_time_5g: String,
    secondary_rat_type_5g: String,
    rattype: String,
    sgsnipaddress: String,
    msisdn_key: Long,
    servedimsi: Long,                    # FoundType:int64_t
    imei: String,
    changecondition: String,
    causeforrecclosing: String,
    mcc: Long,                           # FoundType:int64_t
    mnc: Long,                           # FoundType:int64_t
    lac: Long,                           # FoundType:int64_t
    ci: Long,                            # FoundType:int64_t
    userlocationinformation: String,
    trafficup: Long,                     # FoundType:int64_t
    trafficdown: Long,                   # FoundType:int64_t
    datavolumedownlink_5g: String,        # FoundType:std::string
    datavolumeuplink_5g: String,          # FoundType:std::string
    protocol: String,
    protocol_uplink: String,
    protocol_downlink: String,
    msg_unique_id_enrich: String,
    date_key: Int,
    hour: String
  end

  define hdfs origin Dpi5GData as
    json config Dpi5GCfg as
      "schemaName": "Dpi5GSchema"
      "connName": "fs:hdfs:Hdfs_Con"
      "formatInfo": {"fmt":"Parquet"}
      "dataFolders": ["/FlareData/output_8/DPI_CDR_wrk/tbl_dt={{DATA_DATE}}"]
    end
  end

  // -------------------- Step 1: Load (datavolumedownlink_5g > 0) --------------------
  update entity com.mtn.ucl.epg5g.Epg5GPackage.Epg5GEntity from schema Dpi5GSchema
    using parameters (
      chargingid=chargingid,
      event_timestamp_enrich=toStr(event_timestamp_enrich),
      recordopeningtime=toStr(recordopeningtime),
      changetime=changetime,
      duration=toDouble(toStr(duration)),
      ran_start_time_5g=ran_start_time_5g,
      ran_end_time_5g=ran_end_time_5g,
      secondary_rat_type_5g=secondary_rat_type_5g,
      rattype=rattype,
      sgsnipaddress=sgsnipaddress,
      servedimsi=toStr(servedimsi),
      imei=imei,
      changecondition=changecondition,
      causeforrecclosing=causeforrecclosing,
      mcc=toStr(mcc),
      mnc=toStr(mnc),
      lac=toStr(lac),
      ci=toStr(ci),
      userlocationinformation=userlocationinformation,
      trafficup=toDouble(toStr(trafficup)),
      trafficdown=toDouble(toStr(trafficdown)),
      datavolumedownlink_5g=toDouble(datavolumedownlink_5g),
      datavolumeuplink_5g=toDouble(datavolumeuplink_5g),
      protocol=protocol,
      protocol_uplink=protocol_uplink,
      protocol_downlink=protocol_downlink,
      base_file_name=toStr(msg_unique_id_enrich),
      line_number=msg_unique_id_enrich,
      update_datetime=timestampToLocalTsString(getCurrentTimestamp(0), "%Y%m%d %H%M%S"),
      cnt=1,
      date_key=date_key,
      hr=hour
    )
  where
    msisdn_key = msisdn_key and snapshotDate == date_key and (toDouble(datavolumedownlink_5g) + toDouble(datavolumeuplink_5g)) > 0
  HASH PARTITION msisdn_key INTO 128 PARTITIONS

  // -------------------- Step 2: Destination (unchanged) --------------------
  define hdfs destination epg5g as
    select
      date_dt,
      dow,
      month,
      channel,
      msisdn_key,
      imei,
      servedimsi,
      cgi,
      duration,
      cnt_total,
      hr,
      snapshotDate,
      service_type,
      refresh_time
    from entity com.mtn.ucl.epg5g.Epg5GPackage.Epg5GEntity.Epg5G_Agg
    partition by snapshotDate as tbl_dt
        with path toStr("date_key=")+tbl_dt as partPath
    json config Epg5GUsageCfg as
      saveDataFolder: "/user/hive/siq/stg_tmp_usage_cluster_by_msisdn_epg5g"
      formatInfo: {fmt: Parquet, compression:"GZIP"}
      filePrefix: "ucl.epg5g.usage_cluster_by_msisdn"
      fileSuffix: ".dat"
    end
  end
end
