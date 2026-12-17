package base is com.mtn.ucl.vas

// ===================================================================
// Entity Definition (ALL calculations happen here)
// ===================================================================
entity package UsageClusterPackage as
  define externally partitioned entity VasEntity as
    partitioned by date using snapshotDate:Int
    primary key is msisdn_key: Long

    Parameters are
      date_key: Int,
      hour_enrich: String,
      service_class_id: String,
      product_id: String,
      vas_productname: String,
      service_name: String,
      partner_name: String,
      partner_id: String,
      service_id: String,
      ratinggroup: String,
      subscriptionidlocation: String,
      product_type: String,
      channel: String,
      cgi: String,
      transactionid: String,
      da_id: String,
      wallet_type: String,
      event_type: String,
      ma_amount_used: Double,

      amount: Double,
      event_count: Long,
      duration: Double
    #end

    // -------------------- Derived fields per row --------------------
    Temp date_dt_tmp = concat(sqlsubstr(toStr(date_key),1,4), "-", sqlsubstr(toStr(date_key),5,6), "-", sqlsubstr(toStr(date_key),7,8))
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
    Temp offer_id_tmp = toStr("N/A")
    Temp providermsisdn_tmp = toStr("N/A")
    Temp servedimei_tmp = toStr("N/A")
    Temp accountgroupid_tmp = toStr("N/A")
    Temp service_type_tmp = toStr("VAS")
    Temp refresh_time_tmp = timestampToLocalTsString(getCurrentTimestamp(0), "%d-%m-%Y %H:%M:%S")

    // mod_banks row-level lookup: SUBSTR(transactionid, 2, 3) → bank_code, bank_name
    Temp bank_cbn_tmp = sqlsubstr(toStr(transactionid), 2, 3)
    Temp mod_banks_obj_tmp = select cache object from com.mtn.ucl.vas.UsageClusterPackage.vp_mod_banks where cbn == bank_cbn_tmp
    Temp bank_code_tmp = mod_banks_obj_tmp.bank_code
    Temp bank_name_tmp = mod_banks_obj_tmp.bank_name
    Temp network_type_tmp = concat(bank_code_tmp, ",", bank_name_tmp)

    Temp event_type_upper_tmp = toStr(event_type)

    // ===================================================================
    // Final output shape (what destination reads)
    // ===================================================================
    table VasAgg with primary key (service_class_id, product_id, event_type, vas_productname, service_name, partner_name, partner_id, service_id, ratinggroup, da_id, wallet_type, channel, cgi, subscriptionidlocation, product_type, hour_enrich) as

      // keys/meta
      date_dt              = max(date_dt_tmp)
      dow                  = max(dow_tmp)
      month                = max(month_tmp)
      offer_id             = max(offer_id_tmp)
      providermsisdn       = max(providermsisdn_tmp)
      servedimei           = max(servedimei_tmp)
      accountgroupid       = max(accountgroupid_tmp)
      service_type         = max(service_type_tmp)
      refresh_time         = max(refresh_time_tmp)
      date_key             = max(date_key)
      network_type         = max(network_type_tmp)
      event_type_out       = max(event_type_upper_tmp)

      // dims — post-aggregation cache lookups
      lazy vp_dim_package_ng_obj = select cache object from com.mtn.ucl.vas.UsageClusterPackage.vp_dim_package_ng where package_cd == service_class_id
      lazy subscriber_type = vp_dim_package_ng_obj.package_group

      lazy dim_cellsite_obj = select cache object from com.mtn.ucl.vas.UsageClusterPackage.vp_dim_cellsite where cdr_cgi == cgi
      lazy state  = dim_cellsite_obj.state
      lazy region = dim_cellsite_obj.region

      lazy roaming_obj = select cache object from com.mtn.ucl.vas.UsageClusterPackage.vp_roaming_lookup where mcc_mnc_mgt == subscriptionidlocation
      lazy roaming_country  = roaming_obj.country
      lazy operator         = roaming_obj.operator
      lazy country = case
        when length(roaming_country) == 0 then subscriptionidlocation
        else concat(subscriptionidlocation, " - ", roaming_country)
      end

      // measures
      event_count = sum(event_count)
      duration    = sum(duration)
      amount      = sum(amount)

    end
  end
end
