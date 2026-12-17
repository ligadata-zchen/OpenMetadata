package base is com.mtn.ucl.oob_gprs

// ===================================================================
// Entity Definition
// ===================================================================
entity package OobGprsPackage as
  define externally partitioned entity OobGprsEntity as
    partitioned by date using snapshotDate:Int
    primary key is msisdn_key: Long

    Parameters are
      date_dt_in: String,
      dow_in: String,
      month_in: String,
      subscriber_type_in: String,
      event_count_in: Long,
      duration_in: Double,
      da_id_in: String,
      product_id_in: String,
      offer_id_in: String,
      wallet_type_in: String,
      amount_in: Double,
      #event_type_in: String,
      product_type_in: String,
      partner_name_in: String,
      partner_id_in: String,
      service_name_in: String,
      service_id_in: String,
      product_name_in: String,
      channel_in: String,
      network_type_in: String,
      ratinggroup_in: String,
      service_class_id_in: String,
      providermsisdn_in: String,
      hour_enrich_in: String,
      subscriptionidlocation_in: String,
      state_in: String,
      region_in: String,
      country_in: String,
      operator_in: String,
      cgi_in: String,
      servedimei_in: String,
      accountgroupid_in: String,
      #refresh_time_in: String,
      date_key_in: Int,
      src: Int
      #service_type_in: String
    #end


     Temp vp_da_classification_grp_obj = select cache object from com.mtn.ucl.oob_gprs.UsageClusterPackage.vp_da_classification_grp where da_id == da_id_in
     Temp billing_traffic_raw = vp_da_classification_grp_obj.billing_traffic
     Temp is_oob = (billing_traffic_raw == "OUT OF BUNDLE") 
     Temp is_main = (wallet_type_in == "MAIN")
     Temp is_valid_record = is_oob or is_main

    // keep “as-is” rows; no re-aggregation needed
    table OobRows with primary key (da_id_in,hour_enrich_in,cgi_in,service_class_id_in, offer_id_in,subscriptionidlocation_in,product_type_in,ratinggroup_in,is_valid_record) as
      date_dt = max(date_dt_in)
      dow = max(dow_in)
      month = max(month_in)
      subscriber_type = max(subscriber_type_in)
      event_count = sum(event_count_in)
      duration = sum(duration_in)
      da_id = max(da_id_in)
      product_id = max(product_id_in)
      offer_id = max(offer_id_in)
      wallet_type = max(wallet_type_in)
      amount = sum(amount_in)
      lazy event_type = "OOB GPRS" #max(event_type_in)
      product_type = max(product_type_in)
      partner_name = max(partner_name_in)
      partner_id = max(partner_id_in)
      service_name = max(service_name_in)
      service_id = max(service_id_in)
      product_name = max(product_name_in)
      channel = max(channel_in)
      network_type = max(network_type_in)
      ratinggroup = max(ratinggroup_in)
      service_class_id = max(service_class_id_in)
      providermsisdn = max(providermsisdn_in)
      hour_enrich = max(hour_enrich_in)
      subscriptionidlocation = max(subscriptionidlocation_in)
      state = max(state_in)
      region = max(region_in)
      country = max(country_in)
      operator_out = max(operator_in)
      cgi = max(cgi_in)
      servedimei = max(servedimei_in)
      accountgroupid = max(accountgroupid_in)
      lazy refresh_time = timestampToLocalTsString(getCurrentTimestamp(0), "%Y%m%d %H%M%S") #max(refresh_time_in)
      date_key = max(date_key_in)
      lazy service_type = "OOB" #max(service_type_in)
    end
  end
end
