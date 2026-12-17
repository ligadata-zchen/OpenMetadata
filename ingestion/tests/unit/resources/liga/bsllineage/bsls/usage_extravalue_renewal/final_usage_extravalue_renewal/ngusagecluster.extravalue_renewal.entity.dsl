package base is com.mtn.ngusageclusterextravaluerenewal
  entity package UsageClusterExtraValueRenewalBasePackage as
    define externally partitioned entity UsageClusterBaseEntity as
      partitioned by date using snapshotDate:Int, service_type_partition: String
      primary key is msisdn_key: Long # msisdn_key % 256
      Parameters are
        subscriber_type: String,
        event_count_in: Int,
        bundle_amount_in: Double,
        da_id: String,
        product_id: String,
        offer_id: String,
        event_type: String,
        product_type_tmp: String,
        ratinggroup: String,
        channel: String,
        network_type: String,
        service_class_id: String,
        providermsisdn: String,
        subscriptionidlocation: String,
        servedimei: String,
        accountgroupid: String,
        hr: String,
        #date_key_in: Int,
        date_dt_in: String,
        dow_int: Int,
        month_in: String,
        service_type: String


      date_dt = MAX(date_dt_in)
      month = MAX(month_in)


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
      Temp product_type = product_type_tmp

      lazy refresh_time = timestampToLocalTsString(getCurrentTimestamp(0), "%d-%m-%Y %H:%M:%S")
      Temp cs18_wallet_types_obj = SELECT CACHE OBJECT FROM com.mtn.ngusageclusterextravaluerenewal.UsageClusterExtraValueRenewalBasePackage.cs18_wallet_types where da_id == da_id
      Temp wallet_type_tmp = cs18_wallet_types_obj.wallet_type


      Temp wallet_type_calc = Case when da_id in ("0","00") THEN "MAIN"
        WHEN wallet_type_tmp not in ("CHARGEABLE","NON-CHARGEABLE","BONUS","ALLOCATED BUNDLE") OR wallet_type_tmp IS NULL THEN "Unclassified"
        ELSE upper(wallet_type_tmp)
        End

      wallet_type =  MAX(wallet_type_calc)

      // -------------------- Aggregation table --------------------
      table aggregatedDAs with primary key (subscriber_type, da_id, product_id, offer_id, wallet_type_calc, event_type, product_type,  ratinggroup, service_class_id,providermsisdn, hr, subscriptionidlocation, servedimei, accountgroupid,channel, service_type,network_type) as
      
        event_count as sum(event_count_in)
        amount as sum(round(bundle_amount_in,2))
        product_id_tmp	=  max("") when false

      end

      duration	= sum(0.0) when false
      partner_name	=  max("") when false 
      partner_id	=  max("") when false 
      service_name	=  max("") when false 
      service_id	=  max("") when false 
      product_name	=  max("") when false 
      state	=  max("") when false 
      region	=  max("") when false 
      country	=  max("") when false 
      operator_1	=  max("") when false 
      cgi	=  max("") when false  
      sub_part	=  0


  end
end
