# Clemlab ODP / Ranger OpenMetadata TagSync: source investigation
Checked 2026-12-29 using public documentation and upstream source references.

## Findings (verified public records, not runtime verification)

| Evidence | Finding |
|---|---|
| https://www.clemlab.com/roadmap | ODP 1.3.2.0 lists Ranger 2.8.0 and OM tag synchronization. |
| https://www.clemlab.com/docs/1.3.2.0/release-notes/component-versions/ | Ranger package 2.8.0.1.3.2.0 and Ambari 2.8.2.0 or later. |
| https://www.clemlab.com/docs/1.3.2.0/release-notes/descriptions-new-features/ | Kubernetes Manager tech preview with OM, Kerberos/Ranger/SSO wiring; OM catalog version 1.12.6. |
| https://issues.apache.org/jira/browse/RANGER-4978 | Upstream OM-table TagSync feature proposal; open/unresolved, no fix version in retrieved record; Java attachments exist. |
| https://github.com/apache/ranger/pull/544 | Five-commit proposed implementation; closed March 31, 2026 after head repository deletion, not shown as merged. |
| https://docs.fptcloud.com/docs/fpt-data-platform/ranger/tag-sync/ | Separate vendor documents OM JWT and OM-to-Trino/Ranger service mapping; not evidence of Clemlab code. |

Important: upstream PR #544 is a concrete public source lead, NOT evidence that
Clemlab adopted it. The proposal described the package
tagsync/src/main/java/org/apache/ranger/tagsync/source/openmetadatarest, with
OpenmetadataRESTTagSource.java, OpenmetadataTableMapper.java, resource mapper
and entity payload classes, changes to TagSyncConfig and install XML mappings.
Its author reported OM Java client/spec 1.6.4 requiring JDK 17 rather than JDK
8/11, and discussed a REST proxy alternative. These are the author's reported
design constraints, not our compatibility certification. Inspect the linked
PR files/commits and Jira attachments for source availability and licensing;
we do not bundle or build that proposal.

Public searches did not establish an exact Clemlab fork, commit, package
source RPM, source class or final configuration schema. The older roadmap
for ODP 1.3.2.0 mentioned Ranger 2.7.0, but current component list names 2.8.0;
prefer current release docs. No access to an installed ODP distribution was
provided. It would be inaccurate to conclude no implementation exists or
that it uses the upstream proposal. Clemlab release notes say ODP applies
interoperability patches and its public FAQ describes an open-source stack;
request exact source references and patch list rather than infer them.

## Inspect a real ODP installation (no changes)
Run scripts/inspect-tagsync.sh. It prints package names, candidate JAR class
names and config filenames only. Use rpm -qi on discovered installed package
and rpm -ql to identify layout; rpm -q --qf '%{SOURCERPM}\n' PACKAGE to obtain
source RPM identity. Ask Clemlab for source RPM repository, spec, patch
series, source commit, and OM 2.0.1 compatibility. If approved repository
offers SRPM, download locally with distro tools and inspect without installing.
Use jar tf on tagsync JAR and search OpenmetadataRESTTagSource and
openmetadatarest package; compare manifest/build metadata and config keys.
Inspect ranger-tagsync-site through privileged Ambari UI without exporting JWT.

Test OM→Ranger tag additions/removals/renames/restarts, Atlas coexistence,
resource/name mapping, stale tag fail-safe, tag policy masking on supported
Hive/Trino access paths, rollback and source outage in staging. Never treat
empty/failed OM fetch as authority to remove security tags. Spark direct
HDFS read is a separate enforcement path.

## Do not conflate integrations
TagSync brings classification→resource associations into Ranger for existing
tag policies to evaluate. This repository's collectors only read Ranger
policies/audits and publish descriptive context to OM. TagSync is optional,
not a prerequisite, and no reverse direction is enabled in delivered code.

## Additional source references
- Apache Ranger public REST: https://ranger.apache.org/apidocs/resource_PublicAPIsv2.html
- Upstream REST implementation: https://github.com/apache/ranger/blob/master/security-admin/src/main/java/org/apache/ranger/rest/PublicAPIsv2.java
- Ranger policy shape: https://ranger.apache.org/apidocs/json_RangerPolicyList.html
- Solr cursor pagination: https://solr.apache.org/guide/solr/latest/query-guide/pagination-of-results.html
- ODP Ranger audit reference: https://www.clemlab.com/docs/1.3.2.0/security-reference/ranger-reference
- OM custom properties (2.1.x documentation, verify 2.0.1): https://docs.open-metadata.org/v2.1.x/how-to-guides/guide-for-data-users/custom
