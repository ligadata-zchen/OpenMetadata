package base is com.mtn.ngusagecluster
entity package UsageClusterBasePackage as
    define externally partitioned entity UsageClusterBaseEntity as
      partitioned by date using snapshotDate:Int, bucket_id: Int , service_type_partition: String
      primary key is msisdn_key: Long
        Parameters are
          date_dt_in: String,
          dow_in: String,
          month_in: String,
          product_type: String,
          channel: String,
          da_id_in: String,
          event_count_in: Int,
          ammount_per_rec: Double,
          product_id: String,
          event_type: String,
          product_name: String,
          service_name: String,
          partner_name: String,
          partner_id: String,
          ratinggroup: String,
          service_class_id: String,
          subscriptionidlocation: String,
          wallet_type_in: String,
          hour_enrich: String,
          # vas_3pptxnid_v: String,
          # vas_3pptxnid_c: String,
          msisdn_key_vas_3pptxnid: String,
          tp3_transaction_id: String,
          null_network_type: String

        # Temp anti_join1_obj = select cache object from com.mtn.ngusagecluster.NgUsageClusterCachesPackage.vas_anti_join1 where msisdn_vas_3pptxnid_key == msisdn_key_vas_3pptxnid
        # Temp anti_join2_obj = select cache object from com.mtn.ngusagecluster.NgUsageClusterCachesPackage.vas_anti_join2 where msisdn_vas_3pptxnid_key == msisdn_key_vas_3pptxnid
        # Temp anti_join2_obj_flag = length(anti_join2_obj.scapv2_spi1) where anti_join1_obj.msisdn_vas_3pptxnid_key == msisdn_key_vas_3pptxnid
        # Temp anti_join1_obj_flag = length(anti_join1_obj.scapv2_spi1) where anti_join2_obj.msisdn_vas_3pptxnid_key == msisdn_key_vas_3pptxnid
        
        Temp anti_join_obj = select cache object from com.mtn.ngusagecluster.NgUsageClusterCachesPackage.vas_anti_join where msisdn_vas_3pptxnid_key == msisdn_key_vas_3pptxnid
        Temp anti_join_obj_flag = length(anti_join_obj.msisdn_vas_3pptxnid_key) where anti_join_obj.msisdn_vas_3pptxnid_key == msisdn_key_vas_3pptxnid
        
        Temp is_valid_record = if (anti_join_obj_flag > 0) then false else true
        # is_valid_record = MAX(is_valid_record_cond)

        # Temp is_valid_record_cond = if (vas_3pptxnid_v == vas_3pptxnid_c) then false else true
        # is_valid_record = MAX(is_valid_record_cond)

        Temp mod_banks_obj = select cache object from com.mtn.ngusagecluster.NgUsageClusterCachesPackage.mod_banks where cbn == tp3_transaction_id
        Temp network_type = case when mod_banks_obj.network_type is null then "" else mod_banks_obj.network_type end
        # Temp network_type = mod_banks_obj.network_type # if (length(mod_banks_obj.cbn) > 0) then mod_banks_obj.network_type else null_network_type
        # Temp network_type = if (length(mod_banks_obj.bank_code) > 0 and length(mod_banks_obj.bank_name) > 0) then network_type_str else null_network_type

        Temp vp_dim_package_ng_obj = select cache object from com.mtn.ngusagecluster.NgUsageClusterCachesPackage.vp_dim_package_ng where package_cd == service_class_id
        Temp subscriber_type = vp_dim_package_ng_obj.package_group

        table AggregateData with primary key (network_type, event_type, service_name, service_class_id, hour_enrich, product_type, channel, product_id, subscriber_type, partner_name, partner_id, product_name, ratinggroup, subscriptionidlocation, is_valid_record) as
            amount as SUM(ammount_per_rec)
            event_count as SUM(event_count_in)
        end

        date_dt = MAX(date_dt_in)
        dow = MAX(dow_in)
        month = MAX(month_in)
        da_id = MAX(da_id_in)
        wallet_type = MAX(wallet_type_in)
        # product_type = MAX(product_type_in)
        # hour_enrich = MAX(toStr(hour_enrich_in))
        Lazy refresh_time = timestampToLocalTsString(getCurrentTimestamp(0), "%Y-%m-%d %H:%M:%S")

        # Lazy date_dt = max("") when false 
        # Lazy dow = max("") when false 
        # Lazy month = max("") when false 
        # Lazy msisdn_key = sum(toLong(0)) when false 
        # Lazy subscriber_type = max("") when false 
        # Lazy event_count = sum(toLong(0)) when false 
        Lazy duration = sum(0.0) when false 
        # Lazy da_id = max("") when false 
        # Lazy product_id = max("") when false 
        Lazy offer_id = max("") when false 
        # Lazy wallet_type = max("") when false 
        # Lazy amount = sum(0.0) when false 
        # Lazy event_type = max("") when false 
        # Lazy product_type = max("") when false 
        # Lazy partner_name = max("") when false 
        # Lazy partner_id = max("") when false 
        # Lazy service_name = max("") when false 
        Lazy service_id = max("") when false 
        # Lazy product_name = max("") when false 
        # Lazy channel = max("") when false 
        # Lazy network_type = max("") when false 
        # Lazy ratinggroup = max("") when false 
        # Lazy service_class_id = max("") when false 
        Lazy providermsisdn = max("") when false 
        # Lazy hour_enrich = max("") when false 
        # Lazy subscriptionidlocation = max("") when false 
        Lazy state = max("") when false 
        Lazy region = max("") when false 
        Lazy country = max("") when false 
        Lazy operator_1 = max("") when false 
        Lazy cgi = max("") when false 
        Lazy servedimei = max("") when false 
        Lazy accountgroupid = max("") when false 
        # Lazy refresh_time = max("") when false
    end
  end
