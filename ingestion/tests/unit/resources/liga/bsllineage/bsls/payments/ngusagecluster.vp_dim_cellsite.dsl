package base is com.mtn.ngusageclusterpayments

Data Aggregation Package UsageClusterpaymentsCachesPackage as
  define cache vp_dim_cellsite as
    Attributes are
      state : String,
      region : String,
      cdr_cgi : String
    cache KEY IS cdr_cgi
  end
end