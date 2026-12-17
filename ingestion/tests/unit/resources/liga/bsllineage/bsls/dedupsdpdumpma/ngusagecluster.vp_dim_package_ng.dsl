package base is com.mtn.ngusagecluster

Data Aggregation Package UsageClusterBasePackage as
  define cache vp_dim_package_ng as
    Attributes are
      package_cd: String,
      package_group: String
      #package_descr_txt: String,
      #service_class_category: String,
      #eb_service_category: String,
      #eb_svc_category: String,
      #eb_ga_split: String,
      #eb_product_flag: String
    cache KEY IS package_cd
  end
end