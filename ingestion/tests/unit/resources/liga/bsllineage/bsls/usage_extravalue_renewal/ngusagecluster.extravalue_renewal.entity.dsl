package base is com.mtn.ngusageclusterextravaluerenewal
  entity package UsageClusterExtraValueRenewalBasePackage as
    define externally partitioned entity UsageClusterBaseEntity as
      partitioned by date using snapshotDate:Int, aggr_partition:String
      primary key is msisdn_key: Long # msisdn_key % 256
      Parameters are
        original_timestamp_enrich: String,
        da_id: String,
        wallet_type_in: String,
        servicetypeenrich: String,
        event_type_in: String,
        event_count_1: Int,
        ratinggroup: String,
        providermsisdn: String,
        accountgroupid: String,
        servedimei: String,
        service_class_id: String,
        offer_id: String,
        subscriptionidlocation: String,
        chrononumber: String,
        callreferencenumber: String,
        chargestarttime: String,
        uc: String,
        totalcharge_money_in: String,
        product_name: String,
        bundle_amount_in:	Double,
        amount_in:	Double,
        hr: String,
        partition_no:	String,
        product_id:	String,
        bill_type:	String,
        #aggr:	String,
        product_type: String,
        cgi: String,
        date_key_in: Int


     table aggregatedData with primary key (original_timestamp_enrich,product_name,da_id,servicetypeenrich,chrononumber,callreferencenumber,chargestarttime,uc,product_type,ratinggroup,product_id,bill_type,providermsisdn,accountgroupid,cgi,hr,servedimei,offer_id,service_class_id,subscriptionidlocation,partition_no
   
      ) as

         bundle_amount as  SUM(bundle_amount_in)
         amount as  SUM(amount_in)
        totalcharge_money_sum as SUM(toDouble(totalcharge_money_in))
        event_count as count(event_count_1)
      end

     lazy totalcharge_money =  select MAX(toStr(totalcharge_money_sum)) from aggregatedData

        date_key = MAX(date_key_in)
        wallet_type = MAX(wallet_type_in)
        event_type = MAX(event_type_in)
       
      Temp vp_dim_package_ng_obj = SELECT CACHE OBJECT FROM com.mtn.ngusageclusterextravaluerenewal.UsageClusterExtraValueRenewalBasePackage.vp_dim_package_ng where package_cd == service_class_id
      Lazy subscriber_type = vp_dim_package_ng_obj.package_group


  end
end