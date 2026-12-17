package base is com.ligadata.diexecsvc

Data Integration Package Caches as

define schema DimAdc as
    Hs_make: String  
    Hs_mdel: String  
    _2g: Int  
    _3g: Int  
    _3gp: Int  
    _lte: Int  
    Gprs: Int  
    Edge: Int  
    Device_category: Int  
    Msisdn: String  
    
    schema constraint primary key is all attributes
end

define FS origin DimAdc_Landing_Zone_1 as 
    json config DimAdc_Landing_Zone_1Config as
        "schemaName": "DimAdc"
        "hasHeader": false
        "formatInfo": {"fmt":"CSV", "columnDelim": ",", "nonStringNullValue": "", "stringNullValue": "(null)", "isArchiveFmt": false, "encoding": "UTF-8", "parserName": "simpleCSV" }
        "lzFolders" : ["${RFS_FS_Live}/DimAdc"]
        "workDir": "${RFS_FS_Processed}/DimAdc"
        "readOnly": true
        "maintainState": true
        "canCollectJobDoneInfo": true
        "originStateMaintenance": { "TTL": "30 days", "storageType": "InMemory"}
        "partitionsCnt": 10
        "feedSrcName": "DimAdc"
    end
end

define cache destination DimAdc_DimAdc based on cache definition com.ligadata.diexecsvc.Caches.DimAdc


define cache pipeline DimAdc as
    define stages as
        origins DimAdc_Landing_Zone_1: read from DimAdc_Landing_Zone_1
        destination DimAdc_DimAdc: send to destination DimAdc_DimAdc 
        destination DimAdc_rejects:
             Send To destination null
        stage final:
    end stages

    define dag as
        define flow control as
            pipeline starts @ DimAdc_Landing_Zone_1 and ends @ final 
            DimAdc_Landing_Zone_1: -> DimAdc_DimAdc
            DimAdc_DimAdc: -> final
            DimAdc_rejects: -> final
        end
        define exception handling as
            when @anyException then ->DimAdc_rejects
        end
    end dag
end

end
