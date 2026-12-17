package base is com.mtn.ngusagecluster
entity package UsageClusterBasePackage as
    define externally partitioned entity UsageClusterBaseEntity as
      partitioned by date using snapshotDate:Int, service_type_partition: String
      primary key is dummy_msisdn_key: Long
        Parameters are
          date_dt_in: Int,
          dow_in: String,
          event_type_in: String,
          amount_in: Double

        Temp date_dt_tmp = concat(sqlsubstr(toStr(date_dt_in), 1, 4), "-", sqlsubstr(toStr(date_dt_in), 5, 6), "-", sqlsubstr(toStr(date_dt_in), 7, 8))
        Temp month_tmp = concat(sqlsubstr(toStr(date_dt_in), 1, 4), "-", sqlsubstr(toStr(date_dt_in), 5, 6))
        date_dt = MAX(date_dt_tmp)
        dow = MAX(dow_in)
        month = MAX(month_tmp)
        event_type = MAX(event_type_in)

        amount = SUM(amount_in) / 4



        ######################## NULLS ###########################
        # Lazy date_dt = max("") when false 
        # Lazy dow = max("") when false 
        # Lazy month = max("") when false 
        Lazy msisdn_key = sum(toLong(0)) when false 
        Lazy subscriber_type = max("") when false 
        Lazy event_count = sum(toLong(0)) when false 
        Lazy duration = sum(0.0) when false 
        Lazy da_id = max("") when false 
        Lazy product_id = max("") when false 
        Lazy offer_id = max("") when false 
        Lazy wallet_type = max("") when false 
        # Lazy amount = sum(0.0) when false 
        # Lazy event_type = max("") when false 
        Lazy product_type = max("") when false 
        Lazy partner_name = max("") when false 
        Lazy partner_id = max("") when false 
        Lazy service_name = max("") when false 
        Lazy service_id = max("") when false 
        Lazy product_name = max("") when false 
        Lazy channel = max("") when false 
        Lazy network_type = max("") when false 
        Lazy ratinggroup = max("") when false 
        Lazy service_class_id = max("") when false 
        Lazy providermsisdn = max("") when false 
        Lazy hour_enrich = max("") when false 
        Lazy subscriptionidlocation = max("") when false 
        Lazy state = max("") when false 
        Lazy region = max("") when false 
        Lazy country = max("") when false 
        Lazy operator_1 = max("") when false 
        Lazy cgi = max("") when false 
        Lazy servedimei = max("") when false 
        Lazy accountgroupid = max("") when false 
        Lazy refresh_time = max("") when false
    end
end
