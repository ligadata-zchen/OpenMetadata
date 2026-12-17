package base is com.mtn.ngusagecluster
entity package UsageClusterBasePackage as
    define externally partitioned entity UsageClusterBaseEntity as
    partitioned by date using snapshotDate:Int, service_type_partition: String, bucket_id: Int
      primary key is msisdn_key: Long
      Parameters are
        date_key: Int,
        date_dt_in: String,
        dow_int: Int,
        month_in: String,
        event_type: String,
        product_type: String,
        amount_per_rec: Double,
        instruct_hdr_fid: String,
        service_type_in: String

        date_dt = MAX(date_dt_in)
        month = MAX(month_in)
        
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

        Temp dim_financial_log_commited_obj = select cache object from com.mtn.ngusagecluster.NgUsageClusterCachesPackage.dim_financial_log_commited where instruct_hdr_fid == instruct_hdr_fid
        Temp in_instruct_hdr_fid = length(dim_financial_log_commited_obj.instruct_hdr_fid) where dim_financial_log_commited_obj.instruct_hdr_fid == instruct_hdr_fid
        # Temp in_instruct_hdr_fid = length(toStr(dim_financial_log_commited_obj.instruct_hdr_fid)) where dim_financial_log_commited_obj.instruct_hdr_fid == instruct_hdr_fid
        
        Temp is_valid_record = if (in_instruct_hdr_fid > 0) then true else false
        # is_valid_record = MAX(is_valid_record_cond)

        table AggregateDataEventType with primary key (event_type, product_type, is_valid_record) as
            # OPTIMIZE KEYS 
            #    product_type_id VALUE RANGE 0 TO 1,
            #    event_type_id VALUE RANGE 0 TO 1
            amount = SUM(amount_per_rec)
        end

        # Temp product_type_str = case when product_type_id == 1 then "WALLET" else "Agent" end
        # product_type = MAX(product_type_str)
        # product_type = MAX(product_type_id)

        # Temp event_type_str = case when event_type_id == 1 then "Airtime" else "Data" end
        # event_type = MAX(event_type_str)
        # event_type = MAX(event_type_id)

        # Lazy amount = select SUM(sum_amount) from AggregateDataEventType

        # Temp in_instruct_hdr_fid = select cache object from com.mtn.ngusagecluster.NgUsageClusterCachesPackage.dim_financial_log_commited where instruct_hdr_fid == instruct_hdr_fid

        # is_in_instruct_hdr_fid = count(in_instruct_hdr_fid) where in_instruct_hdr_fid
        # lazy is_valid_record = (is_in_instruct_hdr_fid is not null) and is_in_instruct_hdr_fid > 0


        # service_type = MAX(service_type_in)

        # Lazy date_dt = max("") when false 
        # Lazy dow = max("") when false 
        # Lazy month = max("") when false 
        # Lazy msisdn_key = sum(toLong(0)) when false 
        Lazy subscriber_type = max("") when false 
        Lazy event_count = sum(toLong(0)) when false 
        Lazy duration = sum(0.0) when false 
        Lazy da_id = max("") when false 
        Lazy product_id = max("") when false 
        Lazy offer_id = max("") when false 
        Lazy wallet_type = max("") when false 
        # Lazy amount = sum(0.0) when false 
        # Lazy event_type = max("") when false 
        # Lazy product_type = max("") when false 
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
