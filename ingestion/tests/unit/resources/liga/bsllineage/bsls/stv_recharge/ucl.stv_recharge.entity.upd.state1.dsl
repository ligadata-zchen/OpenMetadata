package base is com.mtn.ucl.stv_recharge

// ===================================================================
// Data Aggregation Job (simple mapping only, 1 destination)
// ===================================================================
Data Aggregation Package UsageClusterPackage as

  define schema StvSchema as
    msisdn_key: Long,
    date_key: Int,
    hour_enrich: String,
    serviceclassid: String,
    vas_productid: String,
    vas_productname: String,
    vas_channelname: String,
    ma_amount_used: Double,
    scapv2_spi1: String,
    cgi_enrich: String
  end

  define hdfs origin StvData as
    json config StvCfg as
      "schemaName": "StvSchema"
      "connName": "fs:hdfs:Hdfs_Con"
      "formatInfo": {"fmt":"Parquet"}
      "dataFolders": ["/FlareData/output_8/CS6_CCN_CDR/tbl_dt={{DATA_DATE}}/servicetypeenrich=VAS"]
    end
  end

  // -------------------- Update Entity --------------------
  update entity com.mtn.ucl.stv_recharge.UsageClusterPackage.StvRechargeEntity from schema StvSchema
    using parameters (
      date_key=date_key,
      hour_enrich=hour_enrich,
      serviceclassid=serviceclassid,
      vas_productid=vas_productid,
      vas_productname=vas_productname,
      vas_channelname=vas_channelname,
      ma_amount_used=abs(toDouble(ma_amount_used)),
      scapv2_spi1=scapv2_spi1,
      servicetypeenrich="STV Recharge",
      cgi_enrich=cgi_enrich,

      subscriber_type="", #lookup("nigeria.vp_dim_package_ng", serviceclassid, "package_group"),
      event_type=case when vas_channelname != "EVD" then "STV_OTHER_CHANNELS" else "STV_VTU_DATA" end,
      product_type="STV Recharge",
      product_id=vas_productid,
      channel=vas_channelname,
      amount=abs(toDouble(ma_amount_used)),
      event_count=1,
      duration=1.0
    )
  where
    msisdn_key == msisdn_key and snapshotDate == date_key and
    msisdn_key != 0 and
    regexMatch(toStr("STV"),toStr(scapv2_spi1))
  HASH PARTITION msisdn_key INTO 128 PARTITIONS

  // -------------------- Single Destination (NO aliases, only column names) --------------------
  define hdfs destination stv_recharge as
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
      product_name,
      channel,
      service_class_id,
      cgi_enrich,
      hour_enrich,
      refresh_time,
      snapshotDate,
      service_type
    from entity com.mtn.ucl.stv_recharge.UsageClusterPackage.StvRechargeEntity.StvAgg
    partition by snapshotDate as tbl_dt
      with path toStr("date_key=")+tbl_dt+toStr("/service_type=STV Recharge") as partPath
    json config StvByMsisdnCfg as
      saveDataFolder: "/user/hive/siq/stg_tmp_usage_cluster_by_msisdn_stv_recharge"
      formatInfo: {fmt: Parquet, compression:"GZIP"}
      filePrefix: "ucl.stv_recharge.usage_cluster_by_msisdn"
      fileSuffix: ".dat"
    end
  end
end
