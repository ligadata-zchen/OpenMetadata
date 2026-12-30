# OpenLineage HDFS paths resolve to a container by folder path, walking up to the cataloged dataset

- **Status:** Accepted
- **Revisions:** v1 2026-12-29 (initial)
- **Deciders:** ligadata-zchen
- **Guard:** `OpenLineageEntityResolverTest#resolveContainer_hdfsPartFile_resolvesTheDatasetContainerByPath`, `OpenLineageEntityResolverTest#resolveContainer_hdfsPath_ignoresNonHdfsContainersWithTheSamePrefix`, `OpenLineageDatasetNameNormalizerTest#extractCandidates_hdfsFolder_isNoTableName`
- **Related:** docs/plans/2026-12-29-liga-hadoop-integration-design.md (H2)

## Context
Spark's OpenLineage listener names a file dataset `hdfs://<authority>` plus a path. The HTTP endpoint
treated `hdfs://` as no storage scheme, so such a dataset never reached container matching and its
edge was lost; a short path such as `/user/ldprod` even became the table guess `user.ldprod`. The
authority is often a NameNode host (`hdfs://nn1:8020`) while the catalog records the HA nameservice
(`hdfs://ldpns`), and a job writes partition folders and part files below the dataset folder that
Liga-HDFS catalogs as one container.

## Decision
`hdfs://` and `viewfs://` are storage namespaces, so their dataset names are never table candidates
(except a Hive warehouse path `…/<db>.db/<table>`, which still resolves to the Hive table first).
An HDFS dataset resolves to a container by trying its path and then each ancestor, nearest first, at
most 8 levels up and never the root; at each level by `fullPath` (`<authority><path>`) and then by the
folder path alone, matched against the container's `prefix` and accepted only for a container whose
`fullPath` is on an HDFS-compatible file system. Containers are never created.

## Consequences
Spark lineage lands on Liga-HDFS dataset containers with no pre-registration, whatever NameNode the
job addressed. Two HDFS clusters cataloged with the same folder paths could match each other's
container through the path-only step; one catalog per cluster path layout is assumed (true for an
LDP / ODP deployment). The walk costs at most 18 lookups for an unknown path, once per event.
