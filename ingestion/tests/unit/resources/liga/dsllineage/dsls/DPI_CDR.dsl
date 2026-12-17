package base is com.ligadata.diexecsvc
Data Integration Package pipelines as
define schema Landing__Zone__1_InLine_Schema as
  ggsn_id: String  
sgsn_id: String  
begin_time: Long  
begin_time_msel: Int  
end_time: Long  
end_time_msel: Int  
protocol_category: Int  
protocol_type: Int  
servedmsisdn: Long  
servedimsi: String  
imei: String  
apn: String  
sgsn_sig_ip: String  
ggsn_sig_ip: String  
sgsn_user_ip: String  
ggsn_user_ip: String  
mcc: Int  
mnc: Int  
rat: Int  
lac: String  
rac: String  
sac: String  
ci: String  
trafficup: String  
trafficdown: String  
host: String  
eci: String  

schema constraint primary key is all attributes
schema constraint event timestamp begin_time *1000
end
define FS origin DPI_CDR_copy_1_copy_0_Landing__Zone__1 as

json config DPI_CDR_copy_1_copy_0_Landing__Zone__1Config as
"schemaName": "Landing__Zone__1_InLine_Schema"
"hasHeader": false
"formatInfo": {"fmt":"CSV", "columnDelim": "\\|", "nonStringNullValue": "null", "stringNullValue": "(null)", "isArchiveFmt": false }
"lzFolders" : ["${RFS_FS_Live}/DPI_CDR"]
"workDir": "${RFS_FS_Processed}/DPI_CDR"
"readOnly": false
"corruptFiles": { "moveTo": "${RFS_FS_Bad}/DPI_CDR", "organize":{ "subFolders": ["date"], "overwrite": true, "addTimeSuffix": true}}
"archiveFiles": { "moveTo": "${RFS_FS_Verified}/DPI_CDR", "organize":{ "pathExpr": "/@1", "basedOn": {"regExpr": ".*_([0-9]{8})([0-9]{2})([0-9]{2}).*$", "on": "fileName" }, "overwrite": true, "addTimeSuffix": true}}
"maintainState": false
"fileDateRegex": ".*_([0-9]{8})([0-9]{2})([0-9]{2}).*$"
"fileDateGroups": "#1"
"maxFilesToSort": 10000
"fileIncludeRegExs": [".*_([0-9]{8})([0-9]{2})([0-9]{2}).*$"]
"partitionsCnt": 20
"feedSrcName": "DPI_CDR_DSL"
end
end

define adls2 destination DPI_CDR_copy_1_copy_0_Azure_Data_Lake_Storage_1 as
select _rec_msgSrcName , msisdn_key , line_number , apn , ggsn_sig_ip_enrich , eci , buket_id , file_mod_date , mcc , sgsn_id_enrich , file_name , ggsn_user_ip , mnc , sgsn_id , _fs_fileName , location_type_enrich , host , end_time_msel , ggsn_id_enrich , imei_derived_enrich , lac , _fs_fileId , original_timestamp_enrich , ggsn_user_ip_enrich , kamanja_loaded_date , _rec_srcDate , _sys_MsgTS , cgi_derived_enrich , sgsn_sig_ip_enrich , _rec_msgSrcPos , begin_time_msel , event_timestamp_enrich , country_enrich , longitude_enrich , late_arrival_enrich , tac_enrich , ci , ggsn_sig_ip , servedimsi , base_file_name , rat , network_type_enrich , hour , end_time , protocol_category , rac , processed_timestamp , fsys_dt_from_flname , normalizedchargedpartycgi_enrich , operator_enrich , sac , sgsn_sig_ip , ltz_event_timestamp_enrich , begin_time , trafficdown , file_id , _fs_fileModDateTime , tac_derived_enrich , latitude_enrich , file_offset , protocol_type_enrich , imei , msg_unique_id_enrich , trafficup , protocol_type , date_key , path , data_type_enrich , protocol_category_enrich , ggsn_id , duration_enrich , part1 , servedmsisdn , _rec_msgSrcId , sgsn_user_ip , sgsn_user_ip_enrich , _sys_MsgId
partition by date_key as tbl_dt, hour as hr
with path "tbl_dt="+tbl_dt + "/" + "hr="+hr as Azure_Data_Lake_Storage_1partPath
json config  DPI_CDR_copy_1_copy_0_Azure_Data_Lake_Storage_1Config as
"schemaName": ""
"connName": "azure:adls2:ADLS_Con"
"saveDataFolder": "dpipoc/DPI_CDR"
"formatInfo": {"fmt":"Parquet", "defaultNullString": "" , "addDefaultNullValues": false , "isArchiveFmt": false }
end
end

define hdfs destination DPI_CDR_copy_1_copy_0_HDFS__1 as
select ggsn_id , sgsn_id , begin_time , begin_time_msel , end_time , end_time_msel , protocol_category , protocol_type , servedmsisdn , servedimsi , imei , apn , sgsn_sig_ip , ggsn_sig_ip , sgsn_user_ip , ggsn_user_ip , mcc , mnc , rat , lac , rac , sac , ci , trafficup , trafficdown , host , eci , file_name , file_offset , kamanja_loaded_date , file_mod_date , msisdn_key , date_key , event_timestamp_enrich , original_timestamp_enrich , sgsn_sig_ip_enrich , ggsn_sig_ip_enrich , sgsn_user_ip_enrich , ggsn_user_ip_enrich , duration_enrich , hour , protocol_type_enrich , protocol_category_enrich , ggsn_id_enrich , sgsn_id_enrich , tac_enrich , network_type_enrich , data_type_enrich , normalizedchargedpartycgi_enrich , latitude_enrich , longitude_enrich , location_type_enrich , imei_derived_enrich , tac_derived_enrich , cgi_derived_enrich , country_enrich , operator_enrich , late_arrival_enrich , msg_unique_id_enrich , base_file_name , path , line_number , file_id , processed_timestamp , ltz_event_timestamp_enrich
enable dedup based on l2 time  clustering with retention of 90 days
partition by date_key as tbl_dt, hour as hr
with path "tbl_dt="+tbl_dt + "/" + "hr="+hr as HDFS_1partPath
json config  DPI_CDR_copy_1_copy_0_HDFS__1Config as
"schemaName": ""
"connName": "fs:hdfs:Hdfs_con"
"createHiveTable": false
"hiveConnectionName": "db:hive:Hive_con"
"tableName": "flare4_k8.DPI_CDR"
"dupTableName": "dup_Flare4_k8.DPI_CDR"
"saveDataFolder": "${HDFS_OUTPUT}/DPI_CDR"
"saveDupDataFolder": "${HDFS_OUTPUT}/Dedup/DPI_CDR"
"filePrefix": "DPI_CDR"
"fileSuffix": "dat"
"formatInfo": {"fmt":"Parquet", "defaultNullString": "" , "addDefaultNullValues": false , "isArchiveFmt": false }
end
end




define hdfs destination DPI_CDR_copy_1_copy_0_HDFS__1_trans_dest as
select _tdm_fsys_event_date , _tdm_fsys_msgtype , _tdm_file_date ,  _tdm_fsys_fileId, _tdm_node_name ,  _tdm_pipeline_name
enable nonpersistent dedup WITH KEY ( _tdm_fsys_event_date , _tdm_fsys_msgtype , _tdm_file_date ,  _tdm_fsys_fileId, _tdm_node_name ,  _tdm_pipeline_name )
partition by _tdm_file_date  as file_date
with path "file_date="+file_date as HDFS_1_trans_destTransPartPath
json config  DPI_CDR_copy_1_copy_0_HDFS__1_trans_dest_transaction_date_destConfig as
"schemaName": ""
"connName": "fs:hdfs:Hdfs_con"
"createHiveTable": false
"hiveConnectionName": "db:hive:Hive_con"
"tableName": "flare4_k8.transdate"
"saveDataFolder": "${HDFS_OUTPUT}/TRANSDATE"
"filePrefix": "Transdate"
"fileSuffix": "dat"
"formatInfo": {"fmt":"Parquet", "isArchiveFmt": false }
end
end


define schema standardRejects as
recNum:Long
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

define hdfs destination DPI_CDR_copy_1_copy_0_DefaultReject as
use this destination for rejected data
select _sys_origName as origName,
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
_sys_srcDate as sourceDate,
_sys_recNum as recNum


partition by pipelineName as pipeline_name, sourceDate as file_date
with path "pipeline_name="+pipeline_name + "/" + "file_date="+file_date as HDFS_2RejectPartPath
json config  DPI_CDR_copy_1_copy_0_DefaultRejectConfig as
"schemaName": "standardRejects"
"connName": "fs:hdfs:Hdfs_con"
"createHiveTable": false
"saveDataFolder": "${HDFS_OUTPUT}/rejected"
"filePrefix": "Data"
"fileSuffix": "DPI_CDR"
"formatInfo": {"fmt":"Parquet", "defaultNullString": "" , "addDefaultNullValues": false , "isArchiveFmt": false }
end
end

define event pipeline DPI_CDR as
define stages as
origins DPI_CDR_copy_1_copy_0_Landing__Zone__1: read from DPI_CDR_copy_1_copy_0_Landing__Zone__1
stage DPI_CDR_copy_1_copy_0_Attribute__Renamer__1:
rename _fs_filePos to file_offset
rename _fs_filePath to path
rename _rec_msgRecordNum to line_number
stage DPI_CDR_copy_1_copy_0_Attribute__Remover__1:
remove attributes _fs_fileSize, _fs_isFileCompressed
stage DPI_CDR_copy_1_copy_0_Attribute__Splitter__1:
split _fs_fileName using RegExpr ".*_([0-9]{8})([0-9]{2})([0-9]{2}).*$" AND create part1@1:String
stage DPI_CDR_copy_1_copy_0_Enrich__1:
file_name = core.SimpleFuncs.concat(_fs_filePath ,"/" , _fs_fileName)
base_file_name = _fs_fileName
file_id = (cast _rec_msgSrcId to String)
kamanja_loaded_date = (cast _rec_msgProcessedTime/1000 to String)
processed_timestamp = core.SimpleFuncs.toLong(kamanja_loaded_date)
file_mod_date = (cast _fs_fileModDateTime to String)
fsys_dt_from_flname = (cast part1 to Int)
date_key = DPI_UDFs.getDateKey((cast begin_time to String))
original_timestamp_enrich = (cast begin_time to string)
hour = DPI_UDFs.extractHour((cast begin_time to String))
duration_enrich = DPI_UDFs.getDuration((cast end_time to Long), (cast  begin_time to Long))
msisdn_key = com.gh.udfs.CommonUDFs.getStandardNumber(servedmsisdn)
sgsn_sig_ip_enrich = CommonUDFs.ipv4ToLong(sgsn_sig_ip)
ggsn_sig_ip_enrich = CommonUDFs.ipv4ToLong(ggsn_sig_ip)
sgsn_user_ip_enrich = CommonUDFs.ipv4ToLong(sgsn_user_ip)
ggsn_user_ip_enrich = CommonUDFs.ipv4ToLong(ggsn_user_ip)
//protocol_type_enrich = CommonUDFs.getProtocolType((cast protocol_type to String))
//protocol_category_enrich = CommonUDFs.getProtocolCategory((cast protocol_category to String))
protocol_type_enrich = ""
protocol_category_enrich = ""
case
  //when (((cast core.SimpleFuncs.length(core.SimpleFuncs.trim(ggsn_id)) to Int) > 0 ) and (core.SimpleFuncs.lower(ggsn_id) != "null")) then ggsn_id_enrich =   com.gh.udfs.CommonUDFs.getGGSN(ggsn_id)  
  when (((cast core.SimpleFuncs.length(core.SimpleFuncs.trim(ggsn_id)) to Int) > 0 ) and (core.SimpleFuncs.lower(ggsn_id) != "null")) then ggsn_id_enrich = ""
  else ggsn_id_enrich = "UNKNOWN"
  end
case
  //when (((cast core.SimpleFuncs.length(core.SimpleFuncs.trim(sgsn_id)) to Int) > 0 ) and (core.SimpleFuncs.lower(sgsn_id) != "null")) then sgsn_id_enrich =   com.gh.udfs.CommonUDFs.getSGSN(sgsn_id)
  when (((cast core.SimpleFuncs.length(core.SimpleFuncs.trim(sgsn_id)) to Int) > 0 ) and (core.SimpleFuncs.lower(sgsn_id) != "null")) then sgsn_id_enrich = "TestTest"
  else sgsn_id_enrich = "UNKNOWN"
  end
tac_enrich = com.gh.udfs.CommonUDFs.getTAC(imei)
network_type_enrich = DPI_UDFs.getNetworkType((cast mcc to String))
data_type_enrich = DPI_UDFs.getDataType((cast rat to String))
normalizedchargedpartycgi_enrich = DPI_UDFs.getNormalizedChargedPartyCGI((cast rat to String), (cast mcc to String), (cast  mnc to String), (cast  lac to String), (cast  ci to String))
location_type_enrich = com.gh.udfs.CommonUDFs.getLocationType(begin_time)
imei_derived_enrich = DPI_UDFs.getDerivedImei(imei)
case
  when (((cast core.SimpleFuncs.length(core.SimpleFuncs.trim((cast mcc to String))) to Int) == 0 ) or ((cast core.SimpleFuncs.length(core.SimpleFuncs.trim((cast mnc to String))) to Int) == 0 ) or ((cast core.SimpleFuncs.length(core.SimpleFuncs.trim(lac)) to Int) == 0 ) or ((cast core.SimpleFuncs.length(core.SimpleFuncs.trim(ci)) to Int) == 0 )) then cgi_derived_enrich =   ""  
  else cgi_derived_enrich =   mcc+mnc+lac+ci
  end
//country_enrich = com.gh.udfs.CommonUDFs.getMCCCountry((cast mcc to String), (cast mnc to String))
country_enrich = ""
//operator_enrich = com.gh.udfs.CommonUDFs.getRoamingPartners((cast mcc to String), (cast mnc to String))
operator_enrich = ""
msg_unique_id_enrich = _sys_MsgId
event_timestamp_enrich = _sys_MsgTS
//latitude_enrich = com.gh.udfs.CommonUDFs.getLatitude(normalizedchargedpartycgi_enrich)
latitude_enrich = 0.0
//longitude_enrich = com.gh.udfs.CommonUDFs.getLongitude(normalizedchargedpartycgi_enrich)
longitude_enrich = 0.0
case
  when ((cast core.SimpleFuncs.length(core.SimpleFuncs.trim(imei_derived_enrich)) to Int) >= 8) then tac_derived_enrich =  core.SimpleFuncs.substr(core.SimpleFuncs.trim( imei_derived_enrich), 1, 8)  
  else tac_derived_enrich =   ""
  end
late_arrival_enrich = com.gh.udfs.CommonUDFs.isLateArrival(date_key, fsys_dt_from_flname)
msg_unique_id_enrich = _sys_MsgId
base_file_name = _fs_fileName
file_id = (cast _rec_msgSrcId to String)
processed_timestamp = core.SimpleFuncs.toLong(kamanja_loaded_date)
ltz_event_timestamp_enrich = com.gh.udfs.CommonUDFs.getEventTimestampEnrich(core.SimpleFuncs.concat((cast date_key to String), "000000"), "yyyyMMddHHmmss","ZoneId.systemDefault")
buket_id = (msisdn_key%8)
//stage DPI_CDR_copy_1_copy_0_Azure_Data_Lake_Storage_1_trans_enrich:
//  case
//     when _rec_srcDate == 0 then _tdm_file_date = 19700101
//     else _tdm_file_date = _rec_srcDate
//  end
//    _tdm_fsys_event_date = _tdm_file_date
//  _tdm_fsys_msgtype = _sys_feedName
//  _tdm_node_name = _sys_nodeName
//  _tdm_fsys_fileId = _rec_msgSrcId
//  _tdm_pipeline_name = _sys_pipelineName
stage DPI_CDR_copy_1_copy_0_HDFS__1_trans_enrich:
  case
     when _rec_srcDate == 0 then _tdm_file_date = 19700101
     else _tdm_file_date = _rec_srcDate
  end
    _tdm_fsys_event_date = date_key
  _tdm_fsys_msgtype = _sys_feedName
  _tdm_node_name = _sys_nodeName
  _tdm_fsys_fileId = _rec_msgSrcId
  _tdm_pipeline_name = _sys_pipelineName
//destination DPI_CDR_copy_1_copy_0_Azure_Data_Lake_Storage_1_trans_dest: send to destination DPI_CDR_copy_1_copy_0_Azure_Data_Lake_Storage_1_trans_dest
destination DPI_CDR_copy_1_copy_0_HDFS__1_trans_dest: send to destination DPI_CDR_copy_1_copy_0_HDFS__1_trans_dest
destination DPI_CDR_copy_1_copy_0_Azure_Data_Lake_Storage_1: send to destination DPI_CDR_copy_1_copy_0_Azure_Data_Lake_Storage_1
destination DPI_CDR_copy_1_copy_0_HDFS__1: send to destination DPI_CDR_copy_1_copy_0_HDFS__1
destination DPI_CDR_copy_1_copy_rejects:
Send To destination DPI_CDR_copy_1_copy_0_DefaultReject
stage final:
end stages
define dag as
define flow control as
pipeline starts @ DPI_CDR_copy_1_copy_0_Landing__Zone__1 and ends @ final
//DPI_CDR_copy_1_copy_0_Attribute__Remover__1: -> DPI_CDR_copy_1_copy_0_Azure_Data_Lake_Storage_1_trans_enrich
//DPI_CDR_copy_1_copy_0_Azure_Data_Lake_Storage_1_trans_enrich: -> DPI_CDR_copy_1_copy_0_Azure_Data_Lake_Storage_1_trans_dest
//DPI_CDR_copy_1_copy_0_Azure_Data_Lake_Storage_1_trans_dest: -> final
DPI_CDR_copy_1_copy_0_Attribute__Remover__1: -> DPI_CDR_copy_1_copy_0_HDFS__1_trans_enrich
DPI_CDR_copy_1_copy_0_HDFS__1_trans_enrich: -> DPI_CDR_copy_1_copy_0_HDFS__1_trans_dest
DPI_CDR_copy_1_copy_0_HDFS__1_trans_dest: -> final

DPI_CDR_copy_1_copy_0_Landing__Zone__1: -> DPI_CDR_copy_1_copy_0_Attribute__Splitter__1
DPI_CDR_copy_1_copy_0_Attribute__Splitter__1: -> DPI_CDR_copy_1_copy_0_Enrich__1
DPI_CDR_copy_1_copy_0_Enrich__1: -> DPI_CDR_copy_1_copy_0_Attribute__Renamer__1
DPI_CDR_copy_1_copy_0_Attribute__Renamer__1: -> DPI_CDR_copy_1_copy_0_Attribute__Remover__1
DPI_CDR_copy_1_copy_0_Attribute__Remover__1: -> DPI_CDR_copy_1_copy_0_Azure_Data_Lake_Storage_1
DPI_CDR_copy_1_copy_0_Attribute__Remover__1: -> DPI_CDR_copy_1_copy_0_HDFS__1
DPI_CDR_copy_1_copy_0_HDFS__1: -> final
DPI_CDR_copy_1_copy_0_Azure_Data_Lake_Storage_1: -> final
DPI_CDR_copy_1_copy_rejects: -> final
end
define exception handling as
when @anyException then ->DPI_CDR_copy_1_copy_rejects
end
end dag

end
end
