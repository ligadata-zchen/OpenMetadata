package base is com.mtn.ucl.sdp_cdr

Data Aggregation Package UsageClusterPackage as

  define schema SdpBaseSchema as
    msisdn_key: Long,
    serviceclassid: String,
    date_key: Int,
    transactionamount: Double,
    event_type: String,
    product_type: String,
    transactiontype: String,
    cgi_enrich: String,
    hh: Long
  end

  define hdfs origin SdpBaseLz as
    json config SdpBaseCfg as
      "schemaName": "SdpBaseSchema"
      "connName": "fs:hdfs:Hdfs_Con"
      "formatInfo": {"fmt":"Parquet"}
      "dataFolders": [
        "/warehouse/tablespace/managed/hive/dataops_prod.db/cs18_xtratime_xtrabyte_events_parq/tbl_dt={{DATA_DATE}}"
      ]
    end
  end


  update entity com.mtn.ucl.sdp_cdr.UsageClusterPackage.SdpCdrEntity
    from schema SdpBaseSchema
    using parameters (

      date_key_in           = date_key,
      serviceclassid_in     = serviceclassid,
      transactionamount_in  = abs(toDouble(transactionamount)),
      event_type_in         = event_type,
      product_type_in       = product_type,
      transactiontype_in    = transactiontype,
      cgi_enrich_in         = cgi_enrich,
      hh_in                 = toStr(hh),

      subscriber_type_in    = "",

      state_in              = "",   # lookup("nigeria.vp_dim_cellsite", cgi_enrich, "state"),
      region_in             = "",   # lookup("nigeria.vp_dim_cellsite", cgi_enrich, "region"),

      event_count_in        = 1,
      amount_in             = abs(toDouble(transactionamount)),
      duration_in           = 0.0
    )
  where
    msisdn_key == msisdn_key
    and snapshotDate == date_key
    and event_type in ("EXTRA_TIME_COMM","COMMISION","SUBSCRIPTION")
    and abs(toDouble(transactionamount)) > 0.0
  HASH PARTITION msisdn_key INTO 128 PARTITIONS


  define hdfs destination sdp_cdrDest as
    select
      date_dt,
      dow,
      month,
      msisdn_key,
      network_type,
      subscriber_type,
      event_count,
      duration,
      da_id,
      wallet_type,
      amount,
      event_type_in,
      product_type,
      transactiontype,
      service_class_id,
      cgi_enrich,
      hour_enrich,
      state,
      region,
      snapshotDate,
      service_type,
      refresh_time
    from entity com.mtn.ucl.sdp_cdr.UsageClusterPackage.SdpCdrEntity.SdpCdrAgg
    partition by snapshotDate as tbl_dt
      with path toStr("date_key=")+tbl_dt+toStr("/service_type=SDP_CDR/sub_part=0") as partPath
    json config sdp_cdrCfg as
      saveDataFolder: "/user/hive/siq/stg_tmp_usage_cluster_by_msisdn_sdp_cdr"
      formatInfo: {fmt: Parquet, compression:"GZIP"}
      filePrefix: "ucl.sdp_cdr"
      fileSuffix: ".dat"
    end
  end
end

