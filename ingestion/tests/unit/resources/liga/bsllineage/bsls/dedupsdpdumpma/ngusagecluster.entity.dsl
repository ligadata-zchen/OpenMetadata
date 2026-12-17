package base is com.mtn.ngusagecluster

entity package UsageClusterBasePackage as
  // Table-based retainer entity (no feature collections)
  define externally partitioned entity UsageClusterBaseEntity as
    partitioned by date using snapshotDate:Int, service_type_partition: String
    primary key is msisdn_key: Long # msisdn_key % 256

    Parameters are
      date_key_in: Int,
      amount: Double,
      service_class_id: String,
      service_type: String,
      event_type: String,
      da_id: String,
      wallet_type: String,
      date_dt_in: String,
      dow_int: Int,
      month_in: String

      Temp dow_str = case 
        when dow_int == 0 then "SUN"
        when dow_int == 1 then "MON"
        when dow_int == 2 then "TUE"
        when dow_int == 3 then "WED"
        when dow_int == 4 then "THU"
        when dow_int == 5 then "FRI"
        else "SAT"
      end
      
 

            Temp  vp_dim_package_ng_obj = SELECT CACHE OBJECT FROM com.mtn.ngusagecluster.UsageClusterBasePackage.vp_dim_package_ng where package_cd == service_class_id
            Temp subscriber_type = vp_dim_package_ng_obj.package_group


          // -------------------- Aggregation table --------------------
      table aggregatedDAs with primary key (date_key_in,service_type,event_type,wallet_type,service_class_id,amount,da_id,subscriber_type) as
        #amount as max(amount_in) 
            dow = MAX(dow_str)
            date_dt = MAX(date_dt_in) 
            month = MAX(month_in)    


      end  


    country = max("") when false
    state = max("") when false	
    region = max("") when false	
    operator_1 = max("") when false	
    cgi = max("") when false	
    sub_part	= 0 #count(0) when false
    duration	= sum(0.0) when false
    product_id = max("") when false	
    offer_id = max("") when false	
    event_count	= sum(toLong(0)) when false
    product_type = max("") when false	
    partner_name = max("") when false	
    partner_id = max("") when false	
    product_name = max("") when false	
    channel = max("") when false	
    network_type = max("") when false	
    ratinggroup = max("") when false	
    providermsisdn = max("") when false	
    hour_enrich = max("") when false	
    subscriptionidlocation = max("") when false	
    servedimei = max("") when false	
    accountgroupid = max("") when false	
    refresh_time = max("") when false
    service_name = max("") when false	
    service_id = max("") when false

  end
end
