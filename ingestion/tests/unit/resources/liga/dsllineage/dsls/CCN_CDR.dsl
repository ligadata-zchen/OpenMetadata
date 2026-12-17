package base is com.ligadata.diexecsvc
Data Integration Package pipelines as
define schema Landing__Zone__CCN__CDR_InLine_Schema as
  opco_id: String  
structure_version: String  
chargeableparty: String  
servicetype: String  
servicesubtype: String  
servedmsisdn: String  
servedmsisdn_norm: String  
servedimsi: String  
servedimei: String  
chargedmsisdn: String  
providermsisdn: String  
serviceidentifier: String  
servicescenario: String  
roamingposition: String  
unique_record_identifier: String  
partialsequencenumber: String  
lastpartialoutput: String  
chrononumber: String  
callreferencenumber: String  
servicesessionid: String  
netflag: String  
peakflag: String  
paytype: String  
chargingcontextid: String  
servicecontextid: String  
servingelement: String  
chargestarttime_SRC: String  
chargestoptime: String  
totalcharge_money: Double  
totalcharge_units: String  
totalcharge_units_unit: String  
serviceduration: String  
serviceduration_unit: String  
debitunits: String  
creditunits: String  
freeunits: String  
ratedunits_unit: String  
sourcefilename: String  
currencycode: String  
serviceclassid: String  
accountgroupid: String  
friendsandfamilyindicator: String  
friendsandfamilynumber: String  
ccn_nodename: String  
sdp_nodename: String  
resultcode: String  
resultcodeextenstion: String  
serviceextension: String  
ccntriggertime: String  
terminationcause: String  
causecode: String  
numberofsdpinterrogations: String  
tariffinfo: String  
serviceofferings_orig: String  
serviceofferings: String  
communityinformation: String  
das: String  
subdas: String  
providersdas: String  
providerssubdas: String  
usagecounters: String  
accumulators: String  
usedoffers: String  
zonediscounts: String  
pamdata: String  
specifiedconsumptions_offers: String  
specifiedconsumptions_offerattributes: String  
specifiedconsumptions_das: String  
specifiedconsumptions_nocost: String  
specifiedconsumptions_duration: String  
specifiedconsumptions_usagecounters: String  
specifiedconsumptions_accumulators: String  
appliedproductfees_total: String  
appliedproductfees_das: String  
appliedproductfees_usagecounters: String  
bonus_amounts: String  
bonus_das: String  
bonus_accumulators: String  
bonus_lifecycle: String  
bonus_offers: String  
authorizedqos: String  
usedunchargedserviceunits: String  
usedunchargedserviceunits_unit: String  
trunkinformationincoming: String  
trunkinformationoutgoing: String  
creditcontrolfailurehandling: String  
usersessionid: String  
relatedicid: String  
subscriptionidlocation: String  
serviceproviderid: String  
otherpartymsisdn: String  
otherpartymsisdn_norm: String  
otherpartymnprn: String  
otherpartylocation: String  
otherpartymnpresult: String  
otherpartymnpimsi: String  
subscriptiontype: String  
smscaddress: String  
chargingid: String  
pdptype: String  
pdpaddress: String  
sgsnaddress: String  
ggsnaddress: String  
apn: String  
chargingcharacteristics: String  
rattype: String  
imei: String  
pdpcontexttype: String  
nasport: String  
locationmccmnc: String  
locationlac: String  
locationci: String  
locationsac: String  
locationrac: String  
locationtac: String  
ratinggroup: String  
nodeid: String  
bitrates: String  
otherpartyidprefix: String  
reroutingaddress: String  
ringduration: String  
dialeddigitlength: String  
otherpartyton: String  
otherpartynpi: String  
extra1: String  
extra2: String  
extra3: String  
extra4: String  
extra5: String  
tdf1: String  
tdf2: String  
tdf3: String  
tdf4: String  
tdf5: String  
providerlookupfailed: String  
specifiedconsumptions_qualifiers: String  
usedoffersadditionalinfo: String  
scapv2_spi1: String  
scapv2_spi2: String  
scapv2_spi3: String  
schema constraint primary key is all attributes
schema constraint event timestamp CommonUDFs.getEventTimestampEnrich(chargestarttime_SRC,"yyyyMMddHHmmssZ","ZoneId.systemDefault")
end
define FS origin CCN_CDR_DSL_0_Landing__Zone__CCN__CDR as 

json config CCN_CDR_DSL_0_Landing__Zone__CCN__CDRConfig as
"schemaName": "Landing__Zone__CCN__CDR_InLine_Schema"
"hasHeader": false
"formatInfo": {"fmt":"CSV", "columnDelim": "\\|", "isArchiveFmt": false }
"lzFolders" : ["${RFS_FS_Live}/CCN_CDR"]
"workDir": "${RFS_FS_Processed}/CCN_CDR"
"readOnly": false
"corruptFiles": { "moveTo": "${RFS_FS_Bad}/CCN_CDR", "organize":{ "subFolders": ["date"], "overwrite": true, "addTimeSuffix": true}}
"archiveFiles": { "moveTo": "${RFS_FS_Verified}/CCN_CDR", "organize":{ "subFolders": ["date"], "overwrite": true, "addTimeSuffix": true}}
"maintainState": false
"partitionsCnt": 20
"feedSrcName": "CCN_CDR_Detail"
end
end

define hdfs destination CCN_CDR as 
# Add more here which are selected from ccncdrdetailrecordsinfo in stage CCN_CDR_DSL_0_DetailsRecords__1 if needed (Looks like in 3.5 some fields are updated/added)
select opco_id , structure_version , chargeableparty , servicetype , servicesubtype , servedmsisdn , servedmsisdn_norm , servedimsi , servedimei , chargedmsisdn , providermsisdn , serviceidentifier , servicescenario , roamingposition , unique_record_identifier , partialsequencenumber , lastpartialoutput , chrononumber , callreferencenumber , servicesessionid , netflag , peakflag , paytype , chargingcontextid , servicecontextid , servingelement , chargestarttime , chargestoptime , totalcharge_money , totalcharge_units , totalcharge_units_unit , serviceduration , serviceduration_unit , debitunits , creditunits , freeunits , ratedunits_unit , sourcefilename , currencycode , serviceclassid , accountgroupid , friendsandfamilyindicator , friendsandfamilynumber , ccn_nodename , sdp_nodename , resultcode , resultcodeextenstion , serviceextension , ccntriggertime , terminationcause , causecode , numberofsdpinterrogations , tariffinfo , serviceofferings_orig , serviceofferings , communityinformation , das , subdas , providersdas , providerssubdas , usagecounters , accumulators , usedoffers , zonediscounts , pamdata , specifiedconsumptions_offers , specifiedconsumptions_offerattributes , specifiedconsumptions_das , specifiedconsumptions_nocost , specifiedconsumptions_duration , specifiedconsumptions_usagecounters , specifiedconsumptions_accumulators , appliedproductfees_total , appliedproductfees_das , appliedproductfees_usagecounters , bonus_amounts , bonus_das , bonus_accumulators , bonus_lifecycle , bonus_offers , authorizedqos , usedunchargedserviceunits , usedunchargedserviceunits_unit , trunkinformationincoming , trunkinformationoutgoing , creditcontrolfailurehandling , usersessionid , relatedicid , subscriptionidlocation , serviceproviderid , otherpartymsisdn , otherpartymsisdn_norm , otherpartymnprn , otherpartylocation , otherpartymnpresult , otherpartymnpimsi , subscriptiontype , smscaddress , chargingid , pdptype , pdpaddress , sgsnaddress , ggsnaddress , apn , chargingcharacteristics , rattype , imei , pdpcontexttype , nasport , locationmccmnc , locationlac , locationci , locationsac , locationrac , locationtac , ratinggroup , nodeid , bitrates , otherpartyidprefix , reroutingaddress , ringduration , dialeddigitlength , otherpartyton , otherpartynpi , extra1 , extra2 , extra3 , extra4 , extra5 , tdf1 , tdf2 , tdf3 , tdf4 , tdf5 , providerlookupfailed , specifiedconsumptions_qualifiers , usedoffersadditionalinfo , scapv2_spi1 , scapv2_spi2 , scapv2_spi3 , file_name , file_offset , kamanja_loaded_date , file_mod_date , msisdn_key , date_key , event_timestamp_enrich , original_timestamp_enrich , msg_unique_id_enrich , base_file_name , path_v , line_number , file_id , processed_timestamp , ltz_event_timestamp_enrich , business_key_hash_enrich , file_hash_enrich , late_arrival_enrich , is_late_arrival_enrich , bill_type_enrich , call_type_enrich , network_type_enrich , country_code_enrich , tac_enrich , cgi_enrich , normalizedchargedpartycgi_enrich , latitude_enrich , longitude_enrich , locationtype_enrich , is_roaming_enrich , is_free_enrich , site_id_enrich , cell_id_enrich , data_type_enrich , service_subtype_enrich , service_type_enrich , hour_enrich , operator_enrich , smartphone_ind_enrich , hs_make_enrich , hs_model_enrich , nw_2g_ind_enrich , nw_3g_ind_enrich , _3gp_enrich , lte_4g_ind_enrich , edge_ind_enrich , gprs_ind_enrich , call_duration_enrich , ma_amount_used_enirch , amount_enrich , ma_balance_before_enrich , ma_balance_after_enrich , amount_ucs_enrich , amount_uas_enrich , uccnt , aucnt , chargedmsisdn_enrich , otherpartymsisdn_enrich , ucs_wallet_enrich , da_id_enrich , da_amount_before_enrich , da_amount_after_enrich , da_amount_enrich , imei_number , imsi_number , data_volume_enrich , charge_duration_enrich , das_wallet_enrich , dacnt , remarkcd , remark , offercode , offerdescr , bundlerate , bundledescr , is_free_pam_source_enrich , is_vas_enrich , is_call_center_enrich
enable dedup based on l2 time clustering with retention of 90 days
partition by date_key as tbl_dt, service_type_enrich as servicetypeenrich
with path "tbl_dt="+tbl_dt + "/" + "servicetypeenrich="+servicetypeenrich as partPath
json config  CCN_CDRConfig as
"schemaName": ""
"connName": "fs:hdfs:Hdfs_con"
"createHiveTable": false
"hiveConnectionName": "db:hive:Hive_con"
"tableName": "flare4_k8.CCN_CDR"
"dupTableName": "dup_Flare4_k8.CCN_CDR"
"saveDataFolder": "${HDFS_OUTPUT}/CCN_CDR"
"filePrefix": "CCN_CDR"
"fileSuffix": "dat"
"formatInfo": {"fmt":"Parquet", "isArchiveFmt": false }
"saveDupDataFolder": "${HDFS_OUTPUT}/Dedup/CCN_CDR"
end
end


  define hdfs destination CCN_CDR_Detail as 
    select chrononumber, msisdn_key, servedmsisdn, otherpartymsisdn_norm, date_key, chargestarttime, servicetype, service_type_enrich, column_type, seq, id, balance_before, balance_after, change, unit, dedicated_account_campaign_id, account_start_date_before, account_start_date_after, account_expiry_date_before, account_expiry_date_after, offer_id, product_id, offer_cd, offer_descr, bundle_rate, bundle_descr, network_type_enrich, call_type_enrich, cgi_enrich, unique_record_identifier, das, usagecounters, accumulators, unknown_id_enrich, cdr_amount_enrich, roaming_enrich, bill_type_enrich, call_duration_enrich, charge_duration_enrich, is_free_enrich, wallet_type_cd_enrich, file_name, file_offset, serviceidentifier, serviceproviderid, rat_type, direction_cd, payment_option_cd, is_short_code, otherpartymnprn, roamingposition, otherpartyton, friendsandfamilyindicator, serviceclassid, extra3, original_timestamp_enrich, kamanja_loaded_date, file_mod_date, msg_unique_id_enrich, otherpartymsisdn_enrich, error_flag from recs
    partition by date_key as tbl_dt, service_type_enrich as servicetypeenrich
    with path "tbl_dt="+tbl_dt + "/" + "servicetypeenrich="+servicetypeenrich as partPath
    json config  CCN_CDR_DetailConfig as
      "schemaName": ""
      "connName": "fs:hdfs:Hdfs_con"
      "createHiveTable": false
      "hiveConnectionName": "db:hive:Hive_con"
      "tableName": "flare4_k8.CCN_CDR_Detail"
      "saveDataFolder": "${HDFS_OUTPUT}/CCN_CDR_Detail"
      "filePrefix": "CCN_CDR_Detail"
      "fileSuffix": "dat"
      "formatInfo": {"fmt":"Parquet", "isArchiveFmt": false, addDefaultNullValues: true }
    end
  end

define schema standardRejects as
 origName:String
 origType:String
 pipelineName:String
 subTranId:Long
 sourceName:String
 sourceFullName:String
 sourcePos:String
 numSchemaErrors:Int
 numExceptions:Int
 errorInfo:String
 sourceData:String
sourceDate:Int
end
define hdfs destination CCN_CDR_DSL_0_DefaultReject as 
 use this destination for rejected data
 select    _sys_origName as origName,
           _sys_origType as origType,
           _sys_pipelineName as pipelineName,
           _sys_subTranId as subTranId,
           _sys_sourceName as sourceName,
           _sys_sourcePos as sourcePos,
           _sys_numSchemaErrors as numSchemaErrors,
           _sys_numExceptions as numExceptions,
           _sys_errorInfo as errorInfo,
           _sys_sourceData as sourceData,
           _sys_sourceFullName as sourceFullName,
           _sys_srcDate as sourceDate

partition by pipelineName as pipeline_name, sourceDate as file_date
with path "pipeline_name="+pipelineName + "/" + "file_date="+file_date as rejectPartPath
json config  CCN_CDR_DSL_0_DefaultRejectConfig as
"schemaName": "standardRejects"
"connName": "fs:hdfs:Hdfs_con"
"createHiveTable": false
"hiveConnectionName": "db:hive:Hive_con"
"tableName": "Flare4_k8.rejected"
"saveDataFolder": "${HDFS_OUTPUT}/rejected"
"filePrefix": "CCN_CDR"
"fileSuffix": "dat"
"formatInfo": {"fmt":"Parquet", "isArchiveFmt": false }
end
end

define event pipeline CCN_CDR as
define stages as
origins CCN_CDR_DSL_0_Landing__Zone__CCN__CDR: read from CCN_CDR_DSL_0_Landing__Zone__CCN__CDR
stage CCN_CDR_DSL_0_Attribute__Splitter__da__amount__before__enrich:
split extra3 using delimiter "," AND create da_amount_before_enrich_val@1:String
stage CCN_CDR_DSL_0_Attribute__Splitter__da__amount__enrich:
split extra3 using delimiter "," AND create da_amount_enrich_val@3:String
stage CCN_CDR_DSL_0_Attribute__Splitter__1:
split _fs_fileName using RegExpr ".*([0-9]{8})([0-9]{6})_[0-9]{5}.*.dat.*" AND create part1@0:String
stage CCN_CDR_DSL_0_Attribute__Splitter__ma__amount__used__enirch:
split das using delimiter "~" AND create ma_amount_used_enirch_val@3:String
stage CCN_CDR_DSL_0_Attribute__Splitter__ma__balance__before__enrich:
split das using delimiter "~" AND create ma_balance_before_enrich_val@1:String
stage CCN_CDR_DSL_0_Enrich__1:
file_name = _fs_fileName
base_file_name = _fs_fileName
file_id = ""
kamanja_loaded_date = "0"
processed_timestamp = core.SimpleFuncs.toLong(kamanja_loaded_date)
file_mod_date = (cast _fs_fileModDateTime to String)
fsys_dt_from_flname = (cast part1 to Int)
chargestarttime = _sys_MsgTS
case
  when ((cast core.SimpleFuncs.length(locationmccmnc) to Int) >=  3 ) and ((cast core.SimpleFuncs.length(locationmccmnc) to Int) >=  2 ) and ((cast core.SimpleFuncs.length(locationci) to Int) >=  5) then cgi_enrich =  core.SimpleFuncs.concat(core.SimpleFuncs.concat(core.SimpleFuncs.concat(core.SimpleFuncs.concat(core.SimpleFuncs.concat(core.SimpleFuncs.concat(core.SimpleFuncs.substr(locationmccmnc, 0,3), "-"), core.SimpleFuncs.substr(locationmccmnc, (cast core.SimpleFuncs.length(locationmccmnc) to Int) - 2,(cast core.SimpleFuncs.length(locationmccmnc) to Int))), "-"), locationlac), "-"), core.SimpleFuncs.substr(locationci, (cast core.SimpleFuncs.length(locationci) to Int) - 5,(cast core.SimpleFuncs.length(locationci) to Int))) 
  else cgi_enrich =   "" 
  end 
msisdn_key = CommonUDFs.getStandardNumberMTNRwanda(servedmsisdn_norm)
event_timestamp_enrich = chargestarttime
msg_unique_id_enrich = _sys_MsgId
late_arrival_enrich = 0
business_key_hash_enrich = ""

call_type_enrich = CCNCdrCS18UDFs.getCallType(servicescenario)
otherpartymsisdn_enrich = CommonUDFs.getStandardNumberMTNRwanda(core.SimpleFuncs.replaceAll(core.SimpleFuncs.replaceAll(CommonUDFs.replaceStr(CommonUDFs.replaceStr(otherpartymsisdn,"B",""),"C",""),"^0+",""),"^2500","250"))
ma_amount_used_enirch = (cast ma_amount_used_enirch_val to Double)
case
  when (servedimei  != null) and ((cast core.SimpleFuncs.length(servedimei) to Int) >=  8) then tac_enrich =  core.SimpleFuncs.substr( servedimei, 0,8)  
  else tac_enrich =  "" 
  end 
date_key = CommonUDFs.getDateKey(chargestarttime, true)
locationtype_enrich = CCNCdrCS18UDFs.getLocationType(chargestarttime_SRC)
da_id_enrich = da_id_enrich_val
data_type_enrich = CCNCdrCS18UDFs.getDataType(servicetype,rattype)
service_subtype_enrich = servicesubtype
service_type_enrich = servicetype
hour_enrich = CommonUDFs.getHour(chargestarttime_SRC)
case
  when (servicetype  ==  "VOICE" ) and (serviceduration  !=  "" ) and (serviceduration  != null) then call_duration_enrich =  (cast  serviceduration to Int) 
  else call_duration_enrich =   0 
  end 
chargedmsisdn_enrich = CommonUDFs.getStandardNumberMTNRwanda(chargedmsisdn)
case
  when (totalcharge_money  != null) and (totalcharge_money  !=  "") then amount_enrich =  (cast  totalcharge_money to Double) 
  else amount_enrich =  0.0 
  end 
ma_balance_before_enrich = (cast ma_balance_before_enrich_val to Double)
ma_balance_after_enrich = (cast ma_balance_after_enrich_val to Double)
amount_ucs_enrich = CCNCdrCS18UDFs.getUCsAmount(usagecounters)
amount_uas_enrich = CCNCdrCS18UDFs.getUAsAmount(accumulators)
uccnt = CCNCdrCS18UDFs.getUCsCount(usagecounters)
aucnt = CCNCdrCS18UDFs.getUAsCount(accumulators)
ucs_wallet_enrich = CCNCdrCS18UDFs.getUCIDs(usagecounters)
da_amount_before_enrich = (cast da_amount_before_enrich_val to Double)
da_amount_after_enrich = (cast da_amount_after_enrich_val to Double)
da_amount_enrich = (cast da_amount_enrich_val to Double)
pam_id = pam_id_val
imei_number = servedimei
imsi_number = servedimsi
case
  when (serviceduration_unit  ==  "B") then data_volume_enrich =  (cast serviceduration to Long) 
  else data_volume_enrich =  (cast 0 to Long) 
  end 
das_wallet_enrich = ""
dacnt = 0
remarkcd = 0
remark = ""
offercode = ""
offerdescr = ""
bundlerate = 0.0
bundledescr = ""
is_call_center_enrich = CCNCdrCS18UDFs.isCallCenter(core.SimpleFuncs.toLong(core.SimpleFuncs.replaceAll(core.SimpleFuncs.replaceAll(CommonUDFs.replaceStr(CommonUDFs.replaceStr(otherpartymsisdn,"C",""),"B",""),"^0+",""),"^2500","250")))
call_center_long = core.SimpleFuncs.replaceAll(core.SimpleFuncs.replaceAll(CommonUDFs.replaceStr(CommonUDFs.replaceStr(otherpartymsisdn,"C",""),"B",""),"^0+",""),"^2500","250")
ltz_event_timestamp_enrich = event_timestamp_enrich
file_hash_enrich = ""
case
  when (ma_amount_used_enirch  >  0 ) then bill_type_enrich =   1  
  else bill_type_enrich =   0 
  end 
otherpartymsisdn_enrich_str = (cast otherpartymsisdn_enrich to String)
network_type_enrich = CCNCdrCS18UDFs.getNetworkType(servicetype,roamingposition,otherpartymsisdn_enrich_str,cgi_enrich,servicescenario)

dim_prefix_key = CommonUDFs.getDimNumberPrefixRecStr(otherpartymsisdn_enrich_str)

if dim_prefix_key IN com.ligadata.diexecsvc.Caches.DimNumberPrefix
then
  dim_prefix_rec = select cache object from com.ligadata.diexecsvc.Caches.DimNumberPrefix where Number_prefix_cd == dim_prefix_key
  country_code_enrich = dim_prefix_rec.Country_cd
  operator_enrich = dim_prefix_rec.Network_nm
else
  country_code_enrich = "UNKNOWN"
  operator_enrich = "UNKNOWN"
end
//country_code_enrich = "UNKNOWN"
//operator_enrich = "UNKNOWN"
case
  when (cgi_enrich  != null) and (cgi_enrich  !=  "") then normalizedchargedpartycgi_enrich =  CommonUDFs.replaceStr( cgi_enrich,"-","") 
  else normalizedchargedpartycgi_enrich =   "" 
  end 
is_roaming_enrich = CCNCdrCS18UDFs.isRoaming(service_type_enrich,roamingposition,cgi_enrich)
dim_wallet_rec = select cache object from com.ligadata.diexecsvc.Caches.DimWallet where Wallet_cd == da_id_enrich
case
  when (dim_wallet_rec  != null) and ((dim_wallet_rec.Wallet_type_cd ==  "FREE" ) or (dim_wallet_rec.Wallet_type_cd ==  "BONUS" )) then is_free_enrich =   1  
  else is_free_enrich =   0 
end 
site_id_enrich = CommonUDFs.getSiteId(cgi_enrich)
cell_id_enrich = CommonUDFs.getCellId(cgi_enrich)

if pam_id IN com.ligadata.diexecsvc.Caches.DimPam
then
  dim_pam_rec = select cache object from com.ligadata.diexecsvc.Caches.DimPam where Offer_id == pam_id
  is_free_pam_source_enrich = CCNCdrCS18UDFs.isFreePam(dim_pam_rec.Package_charge_ind)
else
  is_free_pam_source_enrich = 0
end

charge_duration_enrich = call_duration_enrich
is_vas_enrich = CCNCdrCS18UDFs.getIsVas(ratinggroup,core.SimpleFuncs.replaceAll(core.SimpleFuncs.replaceAll(CommonUDFs.replaceStr(CommonUDFs.replaceStr(otherpartymsisdn,"C",""),"B",""),"^0+",""),"^2500","250"),service_type_enrich)
original_timestamp_enrich = chargestarttime_SRC
is_late_arrival_enrich = CommonUDFs.isLateArrival(date_key, fsys_dt_from_flname)
if otherpartymsisdn_enrich_str IN com.ligadata.diexecsvc.Caches.DimAdc
then
  dim_adc_rec = select cache object from com.ligadata.diexecsvc.Caches.DimAdc where Msisdn == otherpartymsisdn_enrich_str
  smartphone_ind_enrich = CCNCdrCS18UDFs.getSmartPhoneInd(dim_adc_rec.Device_category)
  hs_make_enrich = dim_adc_rec.Hs_make
  hs_model_enrich = dim_adc_rec.Hs_mdel
  nw_2g_ind_enrich = dim_adc_rec._2g
  nw_3g_ind_enrich = dim_adc_rec._3g
  _3gp_enrich = dim_adc_rec._3gp
  lte_4g_ind_enrich = dim_adc_rec._lte
  edge_ind_enrich = dim_adc_rec.Edge
  gprs_ind_enrich = dim_adc_rec.Gprs
else
  smartphone_ind_enrich = 0
  hs_make_enrich = "UNKNOWN"
  hs_model_enrich = "UNKNOWN"
  nw_2g_ind_enrich = -1
  nw_3g_ind_enrich = -1
  _3gp_enrich = -1
  lte_4g_ind_enrich = -1
  edge_ind_enrich = -1
  gprs_ind_enrich = -1
end
if normalizedchargedpartycgi_enrich IN com.ligadata.diexecsvc.Caches.DimMaps
then
  dim_map_rec = select cache object from com.ligadata.diexecsvc.Caches.DimMaps where Cgi == normalizedchargedpartycgi_enrich
  latitude_enrich = (cast  dim_map_rec.Latitude to Double)
  longitude_enrich = (cast  dim_map_rec.Longitude to Double)
else
  latitude_enrich = 0.0
  longitude_enrich = 0.0
end


stage CCN_CDR_DSL_0_Attribute__Splitter__pam__id:
split usedoffers using delimiter "#" AND create pam_id_val@1:String
stage CCN_CDR_DSL_0_Attribute__Splitter__da__amount__after__enrich:
split extra3 using delimiter "," AND create da_amount_after_enrich_val@2:String
stage CCN_CDR_DSL_0_Attribute__Splitter__ma__balance__after__enrich:
split das using delimiter "~" AND create ma_balance_after_enrich_val@2:String
stage CCN_CDR_DSL_0_Attribute__Renamer__1:
rename _fs_filePos to file_offset
rename _fs_filePath to path_v
rename _rec_msgRecordNum to line_number
stage CCN_CDR_DSL_0_Attribute__Splitter__da__id__enrich:
split extra3 using delimiter "," AND create da_id_enrich_val@0:String
stage CCN_CDR_DSL_0_Attribute__Remover__1:
remove attributes _fs_fileSize,_fs_isFileCompressed,_fs_fileName 

stage CCN_CDR_DSL_0_DetailsRecords__1:
      ccncdrdetailrecordsinfo = com.mtn.udfs.CCN_CDR_DETAILS_UDFs.getCdrDetailMessages(extra3, usagecounters, accumulators, das, serviceclassid, servicescenario, otherpartymsisdn, date_key)
      select dacnt, uccnt, aucnt, macnt, recs, remarkcd, remark, bill_type_enrich, is_free_enrich, ucs_wallet_enrich, das_wallet_enrich, ma_amount_used_enirch, amount_uas_enrich, amount_ucs_enrich, da_amount_enrich from ccncdrdetailrecordsinfo
      offer_id = usedoffers
      roaming_enrich = is_roaming_enrich
      rat_type = rattype 

destination CCN_CDR: send to destination CCN_CDR 

destination CCN_CDR_Detail: send to destination CCN_CDR_Detail 

destination CCN_CDR_DSL_rejects:
 Send To destination CCN_CDR_DSL_0_DefaultReject
stage final:
end stages
define dag as
define flow control as
pipeline starts @ CCN_CDR_DSL_0_Landing__Zone__CCN__CDR and ends @ final 
CCN_CDR_DSL_0_Landing__Zone__CCN__CDR: -> CCN_CDR_DSL_0_Attribute__Splitter__1
CCN_CDR_DSL_0_Attribute__Splitter__1: -> CCN_CDR_DSL_0_Attribute__Splitter__ma__amount__used__enirch
CCN_CDR_DSL_0_Attribute__Splitter__ma__amount__used__enirch: -> CCN_CDR_DSL_0_Attribute__Splitter__da__id__enrich
CCN_CDR_DSL_0_Attribute__Splitter__da__id__enrich: -> CCN_CDR_DSL_0_Attribute__Splitter__ma__balance__before__enrich
CCN_CDR_DSL_0_Attribute__Splitter__ma__balance__before__enrich: -> CCN_CDR_DSL_0_Attribute__Splitter__ma__balance__after__enrich
CCN_CDR_DSL_0_Attribute__Splitter__ma__balance__after__enrich: -> CCN_CDR_DSL_0_Attribute__Splitter__da__amount__before__enrich
CCN_CDR_DSL_0_Attribute__Splitter__da__amount__before__enrich: -> CCN_CDR_DSL_0_Attribute__Splitter__da__amount__after__enrich
CCN_CDR_DSL_0_Attribute__Splitter__da__amount__after__enrich: -> CCN_CDR_DSL_0_Attribute__Splitter__da__amount__enrich
CCN_CDR_DSL_0_Attribute__Splitter__da__amount__enrich: -> CCN_CDR_DSL_0_Attribute__Splitter__pam__id
CCN_CDR_DSL_0_Attribute__Splitter__pam__id: -> CCN_CDR_DSL_0_Enrich__1
CCN_CDR_DSL_0_Enrich__1: -> CCN_CDR_DSL_0_Attribute__Renamer__1
CCN_CDR_DSL_0_Attribute__Renamer__1: -> CCN_CDR_DSL_0_Attribute__Remover__1
CCN_CDR_DSL_0_Attribute__Remover__1: -> CCN_CDR_DSL_0_DetailsRecords__1
CCN_CDR_DSL_0_DetailsRecords__1: -> CCN_CDR
CCN_CDR_DSL_0_DetailsRecords__1: -> CCN_CDR_Detail
CCN_CDR: -> final
CCN_CDR_DSL_rejects: -> final
end
define exception handling as
when @anyException then ->CCN_CDR_DSL_rejects
end
end dag

end
end
