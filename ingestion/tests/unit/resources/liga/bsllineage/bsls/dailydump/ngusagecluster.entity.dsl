package base is com.mtn.ngusagecluster
  entity package UsageClusterBasePackage as
    define externally partitioned entity UsageClusterBaseEntity as
      partitioned by date using snapshotDate:Int, service_type_partition: String
      primary key is msisdn_key: Long # msisdn_key % 256
      Parameters are
        amount_in: Double,
        #amount: Double,
        service_class_id_in: String,
        service_type: String,
        event_type: String,
        date_dt_in: String,
        dow_int: Int,
        month_in: String,
        da_id: String,
        date_key_in : Long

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
      

      date_dt = MAX(date_dt_in)
      month = MAX(month_in)
      
      service_class_id = MAX(service_class_id_in)  

      Temp vp_dim_package_ng_obj = SELECT CACHE OBJECT FROM com.mtn.ngusagecluster.UsageClusterBasePackage.vp_dim_package_ng where package_cd == service_class_id_in
      Lazy subscriber_type = vp_dim_package_ng_obj.package_group

      // -------------------- Aggregation table --------------------
      table aggregatedDAs with primary key (da_id,date_key_in,service_type) as
          lazy rnk = row_number() over (PARTITION BY da_id,date_key_in)

          lazy cs18_wallet_types_obj = SELECT CACHE OBJECT FROM com.mtn.ngusagecluster.UsageClusterBasePackage.cs18_wallet_types where da_id == da_id 
          lazy wallet_type = cs18_wallet_types_obj.wallet_type
          
          amount =  MAX(amount_in)
           
          lazy event_type = case 
              when trim(da_id) == "80" then "CLM"
              when trim(da_id) == "100" then "DA100"  
              when trim(da_id) in ("8491","8493") then "DA8491" 
              when contains(da_id, toStr("8491")) then "DA8491" 
              when contains(toStr("102"), toStr(da_id))  then "DA102"
              when containsSubstring(da_id, toStr("103")) then "DA103"
              when containsSubstring(toStr("69") , da_id)   then "W-OW"
              when trim(da_id) in  ("49","27","109","112","26","67","66","46","40","88","53","34","157","43","110","56","3363")  then "PREPAID_OTHERS" 
              else   "OTHERS"
          end
           
  
    
      end


      product_id = max("") when false	
      offer_id = max("") when false	
      product_type = max("") when false	
      partner_name = max("") when false	
      partner_id = max("") when false	
      service_name = max("") when false	
      service_id = max("") when false	
      product_name = max("") when false	
      channel = max("") when false	
      network_type = max("") when false	
      ratinggroup = max("") when false	
      providermsisdn = max("") when false	
      hour_enrich = max("") when false	
      subscriptionidlocation = max("") when false	
      state = max("") when false	
      region = max("") when false	
      country = max("") when false	
      operator_1 = max("") when false	
      cgi = max("") when false	
      servedimei = max("") when false	
      accountgroupid = max("") when false	
      refresh_time = max("") when false	
      event_count	= sum(toLong(0)) when false
      duration	= sum(0.0) when false
      sub_part	= 0 # count(0) when false

  end
end