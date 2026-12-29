# OM 2.0.1 custom properties checklist
Create under Settings / Custom Properties for each asset type used. Names and
case must match exactly. Confirm types against your UI/schema; use String for
the UTC ISO strings to avoid version-specific DateTime encoding.

| Field | Type | Meaning |
|---|---|---|
| rangerServiceName | String | Ranger service name |
| rangerPolicyIds | String | Comma-separated enabled candidate IDs |
| rangerPolicyCount | Integer | Enabled candidate definitions |
| rangerPolicyUnresolvedCount | Integer | Unsupported definitions for this service |
| rangerMaskingCandidateCount | Integer | Candidate policyType 1 |
| rangerRowFilterCandidateCount | Integer | Candidate policyType 2 |
| rangerPolicyAsOf | String | Observed snapshot UTC timestamp |
| rangerAccessEvents24h | Integer | Weighted auth events, allowed plus denied |
| rangerDeniedEvents24h | Integer | Weighted denied authorization events |
| rangerUniqueUsers7d | Integer | Distinct pseudonymous audit user keys |
| rangerAuditAsOf | String | Durable collection watermark (UTC) |
| rangerAuditCoverageNote | String | Explicit coverage qualification |

Verify integer range: audit counts use bigint in PostgreSQL; OM's Integer type
may have a smaller max. If exceeded, choose a supported larger type or omit
publishing rather than truncating. No raw user names, SQL, IPs, ACLs, row filter
expressions or policy JSON should be put in broadly visible OM custom properties.
