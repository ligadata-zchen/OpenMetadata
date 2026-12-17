package base is com.mtn.ngusageclustercreditcall

  Data Aggregation Package UsageClustercreditcallBasePackage as

    #daily_Usage_summary
    define schema daily_Usage_summarySchema as
      date_key: Long,
      msisdn_key: Long,
      servicetypeenrich: String,
      serviceclassid: String,
      serviceduration: Double,
      da_id: String,
      product_id: String,
      offer_id: String,
      da_type: String,
      call_type_enrich_desc: String,
      locationmccmnc: String,
      ratinggroup: String,
      providermsisdn: String,
      subscriptionidlocation: String,
      cgi_enrich: String,
      accountgroupid: String,
      hour_enrich: String,
      event_count:	Long,
      amount:	Double,
      rattype: String
    end

    define hdfs origin daily_Usage_summarySchemaLz as
      json config daily_Usage_summarySchemaConfig as
        "schemaName": "daily_Usage_summarySchema"
        "connName": "fs:hdfs:Hdfs_Con"
        "formatInfo": {"fmt":"Parquet"}
        "dataFolders" : ["/app/hive/warehouse/uc_caches.db/daily_usage_summary_view/tbl_dt={{DATA_DATE}}"]
      end
    end

    update entity com.mtn.ngusageclustercreditcall.UsageClustercreditcallBasePackage.UsageClusterBaseEntity from schema daily_Usage_summarySchema
    using parameters (
      date_dt_in= concat(sqlsubstr(toStr(date_key), 1, 4), "-", sqlsubstr(toStr(date_key), 5, 6), "-", sqlsubstr(toStr(date_key), 7, 8)),
      dow_int = dayOfWeekFromYYYYMMDD(toInt(date_key)),
      month_in= concat(sqlsubstr(toStr(date_key), 1, 4), "-", sqlsubstr(toStr(date_key), 5, 6)),
      date_key_in = date_key,
      serviceclassid,
      duration_in = serviceduration,
      da_id_in = da_id,
      product_id_in = product_id,
      offer_id_in = offer_id,
      event_type_in = "VOICE",
      product_type_in = da_type,
      servicetypeenrich_in = servicetypeenrich,
      call_type_enrich_desc,
      locationmccmnc_in = locationmccmnc,
      ratinggroup_in =ratinggroup,
      providermsisdn_in = providermsisdn,
      subscriptionidlocation_in = subscriptionidlocation,
      cgi_enrich_in = cgi_enrich,
      accountgroupid_in = accountgroupid,
      sub_part_in = 0,
      hour_enrich_in = hour_enrich,
      event_count_in = event_count,
      amount_in = amount,
      rattype_in = rattype,
      is_valid_record_in = true
    )
    where msisdn_key == msisdn_key and snapshotDate == date_key and servicetypeenrich == toStr("CreditCall")  and service_type_partition == toStr("CreditCall")
    HASH PARTITION msisdn_key INTO 128 PARTITIONS

    #geography
    define schema geographySchema as
    msisdn_key: Long,
    date_key: Int,
    bts_mu_site_id: String,
    aggr: String
    end
    
    define hdfs origin geographySchemaLz as
      json config geographySchemaConfig as
        "schemaName": "geographySchema"
        "connName": "fs:hdfs:Hdfs_Con"
        "formatInfo": {"fmt":"Parquet"}
        "dataFolders" : ["/app/hive/warehouse/uc_caches.db/geography_view2/tbl_dt={{DATA_DATE}}"]
      end
    end


    update entity com.mtn.ngusageclustercreditcall.UsageClustercreditcallBasePackage.UsageClusterBaseEntity from schema geographySchema
    using parameters (
      bts_mu_site_id_in = bts_mu_site_id,
      is_valid_record_in = false
    )
    where msisdn_key == msisdn_key and snapshotDate == date_key and aggr = "daily"  and service_type_partition == toStr("CreditCall")
    HASH PARTITION msisdn_key INTO 128 PARTITIONS  



  #define the destination
  define hdfs destination NgUsageClusterCreditCallDest as
  select
    date_dt,
    dow,
    month,
    msisdn_key,
    subscriber_type,
    event_count,
    duration_in,
    da_id_in,
    product_id_in,
    offer_id_in,
    wallet_type,
    amount,
    event_type,
    product_type_in,
    partner_name,
    partner_id,
    service_name,
    service_id,
    product_name,
    channel,
    network_type,
    ratinggroup_in,
    serviceclassid,
    providermsisdn_in,
    hour_enrich_in,
    subscriptionidlocation_in,
    state,
    region,
    country,
    operator_1,
    cgi,
    servedimei,
    accountgroupid_in,
    refresh_time
   from entity com.mtn.ngusageclustercreditcall.UsageClustercreditcallBasePackage.UsageClusterBaseEntity.aggregatedDAs where is_valid_record
   partition by snapshotDate as date_key , service_type_partition as service_part
     with path toStr("date_key=")+date_key+toStr("/service_type=")+service_part+toStr("/sub_part=0") as partPath
   json config ngusageclustercreditcall as
      saveDataFolder: "/user/hive/ucl/cs18_usage_cluster_by_msisdn_NEW{{DEST_DOT_SNAPSHOT_ID}}"
      formatInfo: {fmt: Parquet, compression:"GZIP"}
      filePrefix: "NgUsageClusterCreditCall"
      fileSuffix: ".dat"
  end

  end
end
