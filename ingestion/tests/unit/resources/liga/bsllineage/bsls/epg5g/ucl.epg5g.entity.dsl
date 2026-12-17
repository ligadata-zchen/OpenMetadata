package base is com.mtn.ucl.epg5g

// ===================================================================
// Entity definition: raw-to-aggregated EPG_5G entity (from dpi_cdr)
// ===================================================================
entity package Epg5GPackage as
  define externally partitioned entity Epg5GEntity as
    partitioned by date using snapshotDate:Int
    primary key is msisdn_key: Long

    Parameters are
      chargingid: String,
      event_timestamp_enrich: String,
      recordopeningtime: String,
      changetime: String,
      duration: Double,
      ran_start_time_5g: String,
      ran_end_time_5g: String,
      secondary_rat_type_5g: String,
      rattype: String,
      sgsnipaddress: String,
      servedimsi: String,
      imei: String,
      changecondition: String,
      causeforrecclosing: String,
      mcc: String,
      mnc: String,
      lac: String,
      ci: String,
      userlocationinformation: String,
      trafficup: Double,
      trafficdown: Double,
      datavolumedownlink_5g: Double,
      datavolumeuplink_5g: Double,
      protocol: String,
      protocol_uplink: String,
      protocol_downlink: String,
      base_file_name: String,
      line_number: String,
      update_datetime: String,
      cnt: Long,
      date_key: Int,
      hr: String
    #end
    
    #Temp is_valid_record = if (toDouble(datavolumeuplink_5g) > 0.0 or toDouble(datavolumeuplink_5g) > 0.0) then true else false
    Temp cgi_val = concat(concat(mcc,"|"), concat(mnc,"|"),concat(lac,"|"), concat(ci,"")) #concat(mcc, mnc, lac, ci,"|")
    Temp dow_int = dayOfWeekFromYYYYMMDD(date_key)
    Temp dow_val = case
      when dow_int == 1 then "MON"
      when dow_int == 2 then "TUE"
      when dow_int == 3 then "WED"
      when dow_int == 4 then "THU"
      when dow_int == 5 then "FRI"
      when dow_int == 6 then "SAT"
      when dow_int == 7 then "SUN"
      else "UNK"
    end

    // -------------------- Aggregation table (from dpi_cdr) --------------------
    table Epg5G_Agg with primary key (
      hr,     
      secondary_rat_type_5g,
      rattype,
      servedimsi,
      imei,
      protocol,
      cgi_val
    ) as
      duration_total = sum(duration)
      traffic_up_total = sum(trafficup)
      traffic_down_total = sum(trafficdown)
      data_volume_dl_total = sum(datavolumedownlink_5g)
      data_volume_ul_total = sum(datavolumeuplink_5g)
      cnt_total = sum(cnt)
      duration = sum(toDouble(datavolumedownlink_5g) + toDouble(datavolumeuplink_5g))
    end

    lazy channel = "5G"
    cgi = max(cgi_val)
    lazy service_type = "EPG"
    lazy refresh_time = timestampToLocalTsString(getCurrentTimestamp(0), "%d-%m-%Y %H:%M:%S")
    date_dt = max(concat(sqlsubstr(toStr(date_key),1,4), "-", sqlsubstr(toStr(date_key),5,6), "-", sqlsubstr(toStr(date_key),7,8)))
    dow = max(dow_val)
    month = max(concat(sqlsubstr(toStr(date_key),1,4), "-", sqlsubstr(toStr(date_key),5,6)))
    #lazy servedimei = max(imei)
    #lazy accountgroupid = max(servedimsi)
  end
end
