package base is com.mtn.fivebyfive

entity package FiveByFiveOOBPkg as
  define externally partitioned entity FiveByFiveOOB as
    partitioned by date using snapshotDate:Int
    primary key is msisdn_key:Long

    Parameters are
      service_class_id: String,
      service_class_category: String,
      service_type: String,
      network_type: String,
      cgi: String,
      amount: Double,
      date_key: Int

    # ---- Aggregation pattern (like the sample entity) ----
    # Use flags to avoid countIf; sum over 0/1 instead
    temp roaming_str = upper("ROAM")
    #temp flag_roaming_row = if service_type = "OOB" and stringContains(network_type,roaming_str) then 1 else 0
    #temp flag_local_row   = if service_type = "OOB" and not stringContains(network_type,roaming_str) then 1 else 0
    temp abs_amount = if amount < 0 then (amount * -1) else amount
    
    temp oob_roaming_event = CASE 
       WHEN (service_type = "OOB" and stringContains(upper(network_type), roaming_str)) then 1 
       ELSE 0
    END
    
    temp oob_local_event = CASE 
       WHEN (service_type = "OOB" and stringContains(upper(network_type), roaming_str)) then 1 
       ELSE 0
    END

    table OobAgg with primary key (service_class_id, service_class_category, cgi,oob_local_event,oob_roaming_event) as
      OPTIMIZE KEYS
        service_class_id        WITH MAX UNIQUE VALUES 5000,
        service_class_category  WITH MAX UNIQUE VALUES 200,
        cgi                     WITH MAX UNIQUE VALUES 500000,
        oob_local_event VALUE RANGE 0 TO 1,
        oob_roaming_event VALUE RANGE 0 TO 1 
    
      #Attributes are
      #sum_rows         as SUM(1),
      sum_roaming_rows as SUM(oob_roaming_event),
      sum_local_rows   as SUM(oob_local_event),
      be_oob_amount    as SUM(abs_amount),
      be_roaming_gprs  as SUM(abs_amount) 

      
      #lazy oob_rows               = select sum(sum_rows)         from OobAgg
    end
    
    # Lazy Attributes
    lazy roaming_oob_rows       = select SUM(sum_roaming_rows) from OobAgg
    lazy local_oob_rows         = select SUM(sum_local_rows) from OobAgg   
    lazy total_be_oob_amount          = select SUM(be_oob_amount) where oob_local_event = 1 from OobAgg
    lazy total_be_roaming_gprs_amount = select SUM(be_roaming_gprs)  where oob_roaming_event = 1 from OobAgg
    #lazy total_oob_amount             = total_be_oob_amount + total_be_roaming_gprs_amount

  end
end
