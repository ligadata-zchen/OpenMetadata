package base is com.mtn.ucl.sdp_cdr

entity package UsageClusterPackage as
  define externally partitioned entity SdpCdrEntity as
    partitioned by date using snapshotDate:Int
    primary key is msisdn_key: Long

    Parameters are
      date_key_in: Int,
      serviceclassid_in: String,
      transactionamount_in: Double,
      event_type_in: String,
      product_type_in: String,
      transactiontype_in: String,
      cgi_enrich_in: String,
      hh_in: String,

      #subscriber_type_in: String,
      #state_in: String,
      #region_in: String,

      event_count_in: Long,
      amount_in: Double,
      duration_in: Double
    #end

    // -------------------- Derived fields (row-level) --------------------
    Temp network_type_tmp = upper(product_type_in)

    Temp dow_int = dayOfWeekFromYYYYMMDD(date_key_in)
    Temp dow_tmp = case
      when dow_int == 1 then "MON"
      when dow_int == 2 then "TUE"
      when dow_int == 3 then "WED"
      when dow_int == 4 then "THU"
      when dow_int == 5 then "FRI"
      when dow_int == 6 then "SAT"
      when dow_int == 7 then "SUN"
      else "UNK"
    end

    Temp date_dt_tmp =
      concat(
        sqlsubstr(toStr(date_key_in),1,4), "-",
        sqlsubstr(toStr(date_key_in),5,6), "-",
        sqlsubstr(toStr(date_key_in),7,8)
      )

    Temp month_tmp =
      concat(
        sqlsubstr(toStr(date_key_in),1,4), "-",
        sqlsubstr(toStr(date_key_in),5,6)
      )

    Temp hour_enrich_tmp = hh_in

    #Temp state_tmp =
    #  case
    #    when state_in == null or length(trim(state_in)) == 0 then "UNKNOWN"
    #    else state_in
    #  end

    #Temp region_tmp =
    #  case
    #    when region_in == null or length(trim(region_in)) == 0 then "UNKNOWN"
    #    else region_in
    #  end

    Temp da_id_tmp = toStr("0")
    Temp wallet_type_tmp = toStr("MAIN")
    Temp refresh_time_tmp =
      timestampToLocalTsString(getCurrentTimestamp(0), "%d-%m-%Y %H:%M:%S")
    Temp service_type_tmp = toStr("SDP_CDR")

    // -------------------- Aggregation (final output shape) --------------------
    table SdpCdrAgg
      with primary key (
        serviceclassid_in,
        event_type_in,
        product_type_in,
        transactiontype_in,
        cgi_enrich_in,
        hh_in
      ) as

      // output dimensions
      date_dt         = max(date_dt_tmp)
      dow             = max(dow_tmp)
      month           = max(month_tmp)
      network_type    = max(network_type_tmp)
      #subscriber_type = "" #max(subscriber_type_in)
      da_id           = max(da_id_tmp)
      wallet_type     = max(wallet_type_tmp)
      product_type    = max(product_type_in)
      transactiontype = max(transactiontype_in)
      service_class_id= max(serviceclassid_in)
      cgi_enrich      = max(cgi_enrich_in)
      hour_enrich     = max(hour_enrich_tmp)
      date_key        = max(date_key_in)
      lazy service_type    = "SDP_CDR" #max(service_type_tmp)
      refresh_time    = max(refresh_time_tmp)

      // measures
      event_count = sum(event_count_in)
      amount      = sum(amount_in)
      duration    = sum(duration_in)

      lazy vp_dim_package_ng_obj = select cache object from com.mtn.ucl.sdp_cdr.UsageClusterPackage.vp_dim_package_ng where package_cd == serviceclassid_in
      lazy subscriber_type = vp_dim_package_ng_obj.package_group
      
      lazy vp_dim_cellsite_obj = select cache object from com.mtn.ucl.sdp_cdr.UsageClusterPackage.vp_dim_cellsite where cdr_cgi == cgi_enrich_in
      lazy state = vp_dim_cellsite_obj.state
      lazy region = vp_dim_cellsite_obj.region
    end
  end
end

