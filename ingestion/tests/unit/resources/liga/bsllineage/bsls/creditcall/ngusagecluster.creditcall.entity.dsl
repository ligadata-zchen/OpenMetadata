package base is com.mtn.ngusageclustercreditcall
entity package UsageClustercreditcallBasePackage as
    define externally partitioned entity UsageClusterBaseEntity as
    #partitioned by date using snapshotDate:Int
    partitioned by date using snapshotDate:Int, service_type_partition: String
    primary key is msisdn_key: Long # msisdn_key % 256
      Parameters are
        dow_int: Int,
        serviceclassid: String,
        da_id_in: String,
        servicetypeenrich_in: String,
        call_type_enrich_desc: String,
        locationmccmnc_in: String,
        cgi_enrich_in: String,
        bts_mu_site_id_in: String,
        rattype_in: String,
        date_dt_in: String,
        product_id_in: String,
        offer_id_in: String,
        ratinggroup_in: String,
        providermsisdn_in: String,
        subscriptionidlocation_in: String,
        accountgroupid_in: String,
        duration_in: Double,
        month_in: String,
        amount_in: Double,
        event_count_in:	Long,
        event_type_in: String,
        product_type_in: String,
        hour_enrich_in: String,
        sub_part_in: Int,
        date_key_in: Long,
        is_valid_record_in: Boolean


        date_key = MAX(date_key_in)
        date_dt = MAX(date_dt_in)
        month = MAX(month_in)
        sub_part = MAX(sub_part_in)
        event_type = MAX(event_type_in)
        service_type = MAX(servicetypeenrich_in)

      Temp dow_str = case 
        when dow_int == 0 then "SUN"
        when dow_int == 1 then "MON"
        when dow_int == 2 then "TUE"
        when dow_int == 3 then "WED"
        when dow_int == 4 then "THU"
        when dow_int == 5 then "FRI"
        else "SAT"
      end

      dow = MAX(dow_str)

      Temp channel_tmp = case 
        when servicetypeenrich_in in ("VoLTE","VOICE") then servicetypeenrich_in
        when rattype_in == "2" then "2G"
        when rattype_in == "1" then "3G"
        when rattype_in == "6" then "4G"
        when rattype_in == "5" then "5G"
        else "2G"
      end

      channel = MAX(channel_tmp)

      Temp call_type_enrich_desc_tmp = call_type_enrich_desc

      Temp network_type_tmp = case 
        when servicetypeenrich_in in ("GPRS") and not regexMatch(locationmccmnc_in, toStr("62130")) and length(locationmccmnc_in) <> 0 then "ROAMING"
        else upper(call_type_enrich_desc_tmp)
      end

     network_type = MAX(network_type_tmp)

      Temp vp_dim_package_ng_obj = SELECT CACHE OBJECT FROM com.mtn.ngusageclustercreditcall.UsageClustercreditcallCachesPackage.vp_dim_package_ng where package_cd == serviceclassid
      Temp subscriber_type_tmp = vp_dim_package_ng_obj.package_group

      subscriber_type = MAX(subscriber_type_tmp)

      is_valid_record = MAX(is_valid_record_in)
      

      Temp cs18_wallet_types_obj = SELECT CACHE OBJECT FROM com.mtn.ngusageclustercreditcall.UsageClustercreditcallCachesPackage.cs18_wallet_types where da_id == da_id_in
      Temp wallet_type_cache = cs18_wallet_types_obj.wallet_type
      Temp wallet_type_tmp = case 
        when da_id_in == "0" then "MAIN"
        else wallet_type_cache
      end
      wallet_type  = MAX(wallet_type_tmp)

    Temp cgi_enrich_in_tmp = cgi_enrich_in 
    
    Temp final_cgi = if (length(trim(replaceAll(cgi_enrich_in, "-", ""))) == 15 and (sqlsubstr(trim(cgi_enrich_in), 1, 5)) == toStr("62130")) then cgi_enrich_in else bts_mu_site_id_in
    Temp final_cgi_nvl = if final_cgi is not null then final_cgi else "-1"
    cgi =  if  length(cgi_enrich_in_tmp) == 0  then final_cgi else cgi_enrich_in_tmp


    // -------------------- Aggregation table --------------------
    table aggregatedDAs with primary key (serviceclassid,da_id_in,duration_in,accountgroupid_in,ratinggroup_in,hour_enrich_in,product_id_in,providermsisdn_in,offer_id_in,subscriptionidlocation_in,product_type_in) as

      amount as sum(amount_in)
      event_count as sum(event_count_in)

    end

      state = MAX("") when false
      region = max("") when false
      servedimei = max("") when false
      partner_name = max("") when false
      partner_id = max("") when false
      service_name = max("") when false
      service_id = max("") when false
      product_name = max("") when false
      country = max("") when false
      operator_1 = max("") when false
      refresh_time = max("") when false

    end
  end