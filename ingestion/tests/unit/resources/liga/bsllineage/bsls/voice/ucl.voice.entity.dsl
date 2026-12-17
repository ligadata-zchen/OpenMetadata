package base is com.mtn.ucl.voice

entity package UsageClusterPackage as
  define externally partitioned entity UsageClusterEntity as
    partitioned by date using snapshotDate:Int,part_key:Int
    primary key is customer_id: Long

    Parameters are
      da_id: String,
      serviceclassid: String,
      cgi_enrich: String,
      locationmccmnc: String,
      roamingposition: String,
      tdf1_in: Boolean,
      network_type_enrich_desc: String,
      call_type_enrich_desc: String,
      rattype: String,
      subscriptionidlocation: String,
      otherpartylocation: String,
      servicescenario: String,
      ratinggroup: String,
      hour_enrich: String,
      offer_id: String,
      servicetypeenrich: String,
      totalcharge_money: Double,
      serviceduration: Double,
      dd_amount: Double,
      wallet_type: String,
      amount: Double,
      event_count: Long,
      duration: Double,
      date_key: Int,
      #part_key: Int,
      bts_mu_site_id: String,
      das: String #,
      #is_valid_record: Boolean
    #end
    
    Temp dow_int = dayOfWeekFromYYYYMMDD(toInt(date_key))
    Temp dow_tmp = case
            when dow_int == 0 then "SUN"
            when dow_int == 1 then "MON"
            when dow_int == 2 then "TUE"
            when dow_int == 3 then "WED"
            when dow_int == 4 then "THU"
            when dow_int == 5 then "FRI"
            else "SAT"
    end
   

    Temp is_valid_record_tmp = (da_id != "0" or (abs(toDouble(split_part(split_part(das,"#",2),"~",4))) > 0 and not regexMatch(toStr("0.00"),split_part(split_part(das,"#",2),"~",4))) or abs(toDouble(serviceduration)) > 0)
      
    Temp cgi_val = case
          when length(trim(cgi_enrich)) > 0 and cgi_enrich not in ("NA","N/A")
               and length(replaceAll(cgi_enrich, "-", "")) == 15
               and sqlsubstr(replaceAll(cgi_enrich, "-", ""),1,5) == "62130"
            then cgi_enrich
          else bts_mu_site_id
        end

    Temp product_type = upper(
          concat(
            case
              when servicetypeenrich in ("VOICE","SMS","VoLTE","DATA") and tdf1_in and roamingposition <> "1" then "GENERAL_VAS"
              when servicetypeenrich in ("VOICE","SMS","VoLTE","DATA","GPRS") and roamingposition == "1" then "ROAMING"
              when servicetypeenrich == "GPRS" and (not regexMatch(toStr("62130"), toStr(locationmccmnc))) and length(locationmccmnc) <> 0 then "ROAMING"
              else network_type_enrich_desc
            end,
            "-",
            call_type_enrich_desc
          )
        )
   
    cgi_max = max(cgi_enrich)
    bts_mu_site_id_max = max(bts_mu_site_id)
    lazy cgi_final = case
          when length(trim(cgi_max)) > 0 and cgi_max not in ("NA","N/A")
               and length(replaceAll(cgi_max, "-", "")) == 15
               and sqlsubstr(replaceAll(cgi_max, "-", ""),1,5) == "62130"
            then cgi_max
          else bts_mu_site_id_max
        end

    Temp event_type = case
                        when subscriptionidlocation == "8030040440" and servicetypeenrich in ("VoLTE","VOICE") then "CREDITCALL"
                        when (otherpartylocation == "8030040470" and servicescenario == "MT" and servicetypeenrich in ("VoLTE","VOICE"))
                             then "MTN Collect Call"
                        else
                        servicetypeenrich
                        end
    table UsageAgg with primary key (da_id,hour_enrich,cgi_enrich, serviceclassid, offer_id,subscriptionidlocation,product_type,event_type) as
      total_events = sum(event_count)
      total_amount = sum(abs(dd_amount))
      total_duration = sum(duration)
        #case
        #  when totalcharge_money == abs(dd_amount) then serviceduration
        #  when abs(dd_amount) <> 0 and totalcharge_money == 0 then 0.0
        #  when abs(dd_amount) <> 0 then abs(dd_amount) / totalcharge_money * serviceduration
        #  else 0.0
        #end
      #)
      r_locationmccmnc = max(locationmccmnc)
      r_roamingposition = max(roamingposition)
      r_tdf1 = max(tdf1_in)
      r_network_type_enrich_desc = max(network_type_enrich_desc)
      r_call_type_enrich_desc = max(call_type_enrich_desc)
      r_rattype = max(rattype)
      r_subscriptionidlocation = max(subscriptionidlocation)
      r_ratinggroup = max(ratinggroup)
        // subscriber_type (vp.package_group)
      lazy vp_dim_package_ng_obj = select cache object from com.mtn.ucl.voice.UsageClusterPackage.vp_dim_package_ng where package_cd == serviceclassid
      lazy subscriber_type = vp_dim_package_ng_obj.package_group

      // wallet_type
      lazy cs18_wallet_types_obj = select cache object from com.mtn.ucl.voice.UsageClusterPackage.cs18_wallet_types where da_id == da_id
      lazy wallet_type_raw = cs18_wallet_types_obj.wallet_type
      lazy wallet_type = case when da_id == "0" then "MAIN" else wallet_type_raw end

      // date_dt / dow / month (store them here)
      date_dt = max(concat(sqlsubstr(toStr(date_key), 1, 4), "-", sqlsubstr(toStr(date_key), 5, 6), "-", sqlsubstr(toStr(date_key), 7, 8)))
      dow = MAX(dow_tmp)
      month = max( concat(sqlsubstr(toStr(date_key),1,4), "-", sqlsubstr(toStr(date_key),5,6)) )
      lazy servicetypeenrich = "VOICE"

      // channel
      channel = max(
        case
          when servicetypeenrich in ("VoLTE","VOICE") then servicetypeenrich
          when rattype == "2" then "2G"
          when rattype == "1" then "3G"
          when rattype == "6" then "4G"
          when rattype == "5" then "5G"
          else "2G"
        end
      )
      is_valid_record = max(is_valid_record_tmp)
      // network_type
      network_type = max(
        case
          when servicetypeenrich == "GPRS" and (not regexMatch(toStr("62130"), toStr(locationmccmnc))) and length(locationmccmnc) <> 0 then "ROAMING"
          else upper(call_type_enrich_desc)
        end
      )
      r_cgi_enrich = max(cgi_enrich)
      // cgi from geo + validation on cgi_enrich
      lazy vp_dim_cellsite_obj = select cache object from com.mtn.ucl.voice.UsageClusterPackage.vp_dim_cellsite where cdr_cgi == r_cgi_enrich
      #lazy cgi_geo = vp_dim_cellsite_obj.cdr_cgi
      #lazy cgi = max(
      #  case
      #    when r_cgi_enrich != null and length(trim(r_cgi_enrich)) > 0 and r_cgi_enrich not in ("NA","N/A")
      #         and length(replaceAll(r_cgi_enrich, "-", "")) == 15
      #         and sqlsubstr(replaceAll(r_cgi_enrich, "-", ""),1,5) == "62130"
      #      then r_cgi_enrich
      #    else cgi_geo
      #  end
      #)

      // final "cgi_enrich" output rule
      #lazy cgi_enrich_out = max( case when length(toStr(r_cgi_enrich)) == 0 then cgi else cgi_val end )

      // state + region
      lazy state = vp_dim_cellsite_obj.state
      lazy region = case
          when upper(state) in ("DELTA","ANAMBRA","EBONYI","ENUGU","BENUE") then "EAST"
          when upper(state) == "LAGOS" then "LAGOS"
          when upper(state) in ("BORNO","TARABA","KATSINA","ADAMAWA","GOMBE","KANO","SOKOTO","YOBE","KEBBI","JIGAWA","ZAMFARA") then "NORTH EAST"
          when upper(state) in ("FCT","KOGI","KADUNA","BAUCHI","NIGER","NASSARAWA","PLATEAU") then "NORTH WEST"
          when upper(state) in ("ABIA","RIVERS","AKWA IBOM","CROSS RIVER","IMO","BAYELSA") then "SOUTH"
          when upper(state) in ("KWARA","OSUN","OGUN","OYO","ONDO","EKITI","EDO") then "WEST"
          else "UNKNOWN"
        end
      

      // constant/null columns (materialize here so destination just selects)
      lazy product_id = toStr(null)
      lazy partner_name = toStr(null)
      lazy partner_id = toStr(null)
      lazy service_name = toStr(null)
      lazy service_id = toStr(null)
      lazy providermsisdn = toStr(null)
      lazy country = toStr(null)
      lazy operator = toStr(null)
      lazy servedimei = toStr(null)
      lazy accountgroupid = toStr(null)      
      
      #event_type = max(servicetypeenrich)
      product_name = max(servicetypeenrich)
      service_type = max(servicetypeenrich)
      lazy refresh_time = timestampToLocalTsString(getCurrentTimestamp(0), "%Y-%m-%d %H:%M:%S.000")
     
    end
  end
end
