package base is com.mtn.ngusagecluster
entity package UsageClusterBasePackage as
    define externally partitioned entity UsageClusterBaseEntity as
      partitioned by date using snapshotDate:Int, bucket_id: Int , service_type_partition: String
      primary key is msisdn_key: Long
        Parameters are
          date_dt_in: String,
          dow_in: String,
          month_in: String,
          # msisdn_key_in: Long,
          event_count_in: Int,
          duration_in: Double,
          da_id_in: String,
          wallet_type_in: String,
          amount_in: Double,
          event_type: String,
          product_type_in: String,
          service_name: String,
          network_type: String,
          service_class_id: String,
          hour_enrich_in: Long,
          cgi_in: String,
          refresh_time_in: String,
          service_type_in: String
          

        Temp vp_dim_package_ng_obj = select cache object from com.mtn.ngusagecluster.NgUsageClusterCachesPackage.vp_dim_package_ng where package_cd == service_class_id
        Temp subscriber_type = vp_dim_package_ng_obj.package_group

        table AggregateData with primary key (network_type, event_type, subscriber_type, service_name, service_class_id, cgi_in, hour_enrich_in, service_type_in) as #removed subscriber_type
            amount as SUM(amount_in)
            event_count as SUM(event_count_in)
        end

      # Lazy amount = select SUM(sum_amount) from AggregateData
      # Lazy event_count = select SUM(sum_event_count) from AggregateData

      date_dt = MAX(date_dt_in)
      dow = MAX(dow_in)
      month = MAX(month_in)
      duration = MAX(duration_in)
      da_id = MAX(da_id_in)
      refresh_time = MAX(refresh_time_in)
      wallet_type = MAX(wallet_type_in)
      product_type = MAX(product_type_in)
      hour_enrich = MAX(toStr(hour_enrich_in))
      cgi = MAX(cgi_in)
      service_type = MAX(service_type_in)

        # Lazy date_dt = max("") when false 
        # Lazy dow = max("") when false 
        # Lazy month = max("") when false 
        # Lazy msisdn_key = sum(toLong(0)) when false 
        # Lazy subscriber_type = max("") when false 
        # Lazy event_count = sum(toLong(0)) when false 
        # Lazy duration = sum(0.0) when false 
        # Lazy da_id = max("") when false 
        Lazy product_id = max("") when false 
        Lazy offer_id = max("") when false 
        # Lazy wallet_type = max("") when false 
        # Lazy amount = sum(0.0) when false 
        # Lazy event_type = max("") when false 
        # Lazy product_type = max("") when false 
        Lazy partner_name = max("") when false 
        Lazy partner_id = max("") when false 
        # Lazy service_name = max("") when false 
        Lazy service_id = max("") when false 
        Lazy product_name = max("") when false 
        Lazy channel = max("") when false 
        # Lazy network_type = max("") when false 
        Lazy ratinggroup = max("") when false 
        # Lazy service_class_id = max("") when false 
        Lazy providermsisdn = max("") when false 
        # Lazy hour_enrich = max("") when false 
        Lazy subscriptionidlocation = max("") when false 
        Lazy state = max("") when false 
        Lazy region = max("") when false 
        Lazy country = max("") when false 
        Lazy operator_1 = max("") when false 
        # Lazy cgi = max("") when false 
        Lazy servedimei = max("") when false 
        Lazy accountgroupid = max("") when false 
        # Lazy refresh_time = max("") when false
    end
  end
