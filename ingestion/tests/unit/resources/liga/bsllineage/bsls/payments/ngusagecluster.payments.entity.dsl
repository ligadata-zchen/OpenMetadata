package base is com.mtn.ngusageclusterpayments
entity package UsageClusterpaymentsBasePackage as
    define externally partitioned entity UsageClusterBaseEntity as
    partitioned by date using snapshotDate:Int, service_type_partition: String
    primary key is msisdn_key: Long # msisdn_key % 256
      Parameters are
        date_key_in: Long,
        amount_per_rec: Double,
        network_type: String,
        service_type: String,
        event_type: String,
        da_id: String,
        date_dt_in: String,
        dow_int: String,
        month_in: String,
        duration_in: Int,
        service_name: String,
        wallet_type_in: String,
        hour_enrich: String,
        cgi_in: String,
        service_class_id: String,
        product_type: String



      dow = MAX(dow_int)
      date_dt = MAX(date_dt_in)
      month = MAX(month_in)
      duration = MAX(toDouble(toStr(duration_in)))
      wallet_type = MAX(wallet_type_in)

      
      table aggregatedData with primary key (
        network_type,da_id,event_type,product_type,service_name,service_type,cgi_in,hour_enrich,service_class_id
      ) as

            amount as sum(amount_per_rec)
            event_count as count(amount_per_rec)


            lazy vp_dim_package_ng_obj = SELECT CACHE OBJECT FROM com.mtn.ngusageclusterpayments.UsageClusterpaymentsCachesPackage.vp_dim_package_ng where package_cd == service_class_id
            lazy subscriber_type =  vp_dim_package_ng_obj.package_group

            cgi = MAX(cgi_in)
            
            lazy cgi_tmp = case when  cgi is not null and cgi != "" then  cgi else "NotFound" end
            lazy vp_dim_cellsite_obj = SELECT CACHE OBJECT FROM com.mtn.ngusageclusterpayments.UsageClusterpaymentsCachesPackage.vp_dim_cellsite where cdr_cgi == cgi_tmp
            lazy state = vp_dim_cellsite_obj.state
            lazy region = vp_dim_cellsite_obj.region
    end


   
    lazy refresh_time = timestampToLocalTsString(getCurrentTimestamp(0), "%d-%m-%Y %H:%M:%S")
    service_id	= max("") when false		
    product_id	= max("") when false
    offer_id	= max("") when false
    partner_name	= max("") when false
    partner_id	= max("") when false
    product_name	= max("") when false		
    channel	= max("") when false				
    ratinggroup	= max("") when false			
    providermsisdn	= max("") when false			
    subscriptionidlocation	= max("") when false			
    country	= max("") when false		
    operator_1	= max("") when false			
    servedimei	= max("") when false		
    accountgroupid	= max("") when false		
    sub_part = 0	

    end
  end
  