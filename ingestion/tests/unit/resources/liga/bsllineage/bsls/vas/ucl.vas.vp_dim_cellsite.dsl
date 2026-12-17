package base is com.mtn.ucl.vas

Data Aggregation Package UsageClusterPackage as
  define cache vp_dim_cellsite as
    Attributes are
      cdr_cgi : String,
      state : String,
      region : String
    cache KEY IS cdr_cgi
  end
end
