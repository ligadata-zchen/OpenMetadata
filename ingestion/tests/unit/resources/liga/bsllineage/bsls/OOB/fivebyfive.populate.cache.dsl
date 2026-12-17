package base is com.mtn.fivebyfive

Data Aggregation Package FiveByFiveCachesPl as

  define schema DimUc18DataRevProductSchema as
    product_id: String
  end

  define fs origin DimUc18DataRevProductLz as
    json config DimUc18DataRevProductConfig as
      "schemaName": "DimUc18DataRevProductSchema"
      "hasHeader": true,
      "formatInfo": {"fmt":"CSV", columnDelim:"," }
      "dataFolders" : ["/nas/share05/tools/DSL_Engine/Input/FiveByFive/DimUc18DataRevProduct"]
    end
  end

  POPULATE CACHE com.mtn.fivebyfive.CachesPackage.DimUc18DataRevProduct FROM ORIGIN DimUc18DataRevProductLz

end
