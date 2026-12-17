package base is com.mtn.ngusagecluster
entity package UsageClusterBasePackage as
    define externally partitioned entity UsageClusterBaseEntity as
      partitioned by date using snapshotDate:Int, service_type_partition: String, bucket_id: Int
      primary key is msisdn_key: Long
        Parameters are
          date_dt_in: String,
          dow_int: Int,
          month_in: String,
          service_class_id: String,
          event_type: String,
          totalcharge_money_in: Double,
          serviceduration_in: Double,
          event_count_in: Int,
          network_type_in: String

        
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
        network_type = MAX(network_type_in)

        Temp vp_dim_package_ng_obj = select cache object from com.mtn.ngusagecluster.NgUsageClusterCachesPackage.vp_dim_package_ng where package_cd == service_class_id
        Temp subscriber_type = vp_dim_package_ng_obj.package_group

        table AggregateData with primary key (service_class_id, event_type, subscriber_type) as
            amount = SUM(totalcharge_money_in)
            duration = SUM(serviceduration_in)
            event_count = SUM(event_count_in)
        end


        ######################## NULLS ###########################
        # Lazy date_dt = max("") when false 
        # Lazy dow = max("") when false 
        # Lazy month = max("") when false 
        # Lazy msisdn_key = sum(toLong(0)) when false 
        # Lazy subscriber_type = max("") when false 
        # Lazy event_count = sum(toLong(0)) when false 
        # Lazy duration = sum(0.0) when false 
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
        # Lazy network_type = max("") when false 
        Lazy ratinggroup = max("") when false 
        # Lazy service_class_id = max("") when false 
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
