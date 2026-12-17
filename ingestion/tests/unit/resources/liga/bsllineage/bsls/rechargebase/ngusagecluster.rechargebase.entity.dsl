package base is com.mtn.ngusagecluster
entity package UsageClusterBasePackage as
    define externally partitioned entity UsageClusterBaseEntity as
      partitioned by date using snapshotDate:Int, service_type_partition: String
      primary key is dummy_msisdn_key: Long
        Parameters are
          date_dt_in: String,
          dow_int: Int,
          month_in: String,
          event_type_in: String,
          msisdn_key_col: Int


        Temp dow_tmp = case
            when dow_int == 0 then "SUN"
            when dow_int == 1 then "MON"
            when dow_int == 2 then "TUE"
            when dow_int == 3 then "WED"
            when dow_int == 4 then "THU"
            when dow_int == 5 then "FRI"
            else "SAT"
        end
        dow = MAX(dow_tmp)

        date_dt = MAX(date_dt_in)
        month = MAX(month_in)
        event_type = MAX(event_type_in)

        distcount =  COUNT distinct (msisdn_key_col)
        Lazy amount = toDouble(toStr(distcount))

        # table AggregateData with primary key (msisdn_key_col) as
        #     amount_in as 1.0
        # end
        # Lazy amount = select SUM(amount_in) from AggregateData

        # Temp count_msisdns = COUNT(msisdn_key_col)
        # amount = toDouble(count_msisdns)
        # table AggregateData with primary key (msisdn_key_col) as
        #     amount_in as COUNT(msisdn_key_col)
        # end

        # Lazy amount_tmp = select SUM(amount_in) from AggregateData
        # Lazy amount = MAX(toDouble(toStr(amount_tmp)))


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
