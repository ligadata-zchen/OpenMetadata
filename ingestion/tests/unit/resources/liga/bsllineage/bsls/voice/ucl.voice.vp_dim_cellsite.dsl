package base is com.mtn.ucl.voice

Data Aggregation Package UsageClusterPackage as
  define cache vp_dim_cellsite as
    Attributes are
      state : String,
      cdr_cgi : String
    cache KEY IS cdr_cgi
  end
end
