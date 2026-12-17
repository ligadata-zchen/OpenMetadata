package base is com.mtn.ucl.stv_recharge

// ===================================================================
// Entity Definition (ALL calculations happen here)
// ===================================================================
entity package UsageClusterPackage as
  define externally partitioned entity StvRechargeEntity as
    partitioned by date using snapshotDate:Int
    primary key is msisdn_key: Long

    Parameters are
      date_key: Int,
      hour_enrich: String,
      serviceclassid: String,
      vas_productid: String,
      vas_productname: String,
      vas_channelname: String,
      ma_amount_used: Double,
      scapv2_spi1: String,
      servicetypeenrich: String,
      cgi_enrich: String,

      subscriber_type: String,
      event_type: String,
      product_type: String,
      product_id: String,
      channel: String,
      amount: Double,
      event_count: Long,
      duration: Double
    #end

    // -------------------- Derived fields per row --------------------
    Temp date_dt_tmp = concat(sqlsubstr(toStr(date_key),1,4), "-", sqlsubstr(toStr(date_key),5,6), "-", sqlsubstr(toStr(date_key),7,8)) 
    #Temp dow_tmp = upper(substr(dateFormat(dateParse(toStr(date_key), "%Y%m%d"), "%W"), 0, 3))
    Temp dow_int = dayOfWeekFromYYYYMMDD(date_key)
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
    Temp month_tmp = concat(sqlsubstr(toStr(date_key),1,4), "-", sqlsubstr(toStr(date_key),5,6)) 
    Temp da_id_tmp = toStr("0")
    Temp offer_id_tmp = toStr(null)
    Temp wallet_type_tmp = toStr("MAIN")
    Temp service_type_tmp = toStr("STV Recharge")
    Temp refresh_time_tmp = timestampToLocalTsString(getCurrentTimestamp(0), "%d-%m-%Y %H:%M:%S")

    // ===================================================================
    // Final output shape (what destination reads)
    // ===================================================================
    table StvAgg with primary key (serviceclassid, vas_productid, vas_channelname, hour_enrich, cgi_enrich) as

      // keys/meta
      date_dt = max(date_dt_tmp)
      dow = max(dow_tmp)
      month = max(month_tmp)
      da_id = max(da_id_tmp)
      product_id = max(product_id)
      offer_id = max(offer_id_tmp)
      wallet_type = max(wallet_type_tmp)
      service_type = max(service_type_tmp)
      refresh_time = max(refresh_time_tmp)
      date_key = max(date_key)

      // dims
      #subscriber_type = max(subscriber_type)
      lazy vp_dim_package_ng_obj = select cache object from com.mtn.ucl.stv_recharge.UsageClusterPackage.vp_dim_package_ng where package_cd == serviceclassid
      lazy subscriber_type = vp_dim_package_ng_obj.package_group
      event_type = max(event_type)
      product_type = max(product_type)
      product_name = max(vas_productname)
      channel = max(channel)
      service_class_id = max(serviceclassid)
      cgi_enrich = max(cgi_enrich)

      // measures
      event_count = sum(event_count)
      duration = sum(duration)
      amount = sum(amount)

    end
  end
end
