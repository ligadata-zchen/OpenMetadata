# OpenLineage jobs become pipelines only with autoCreatePipelines, named `<namespace>-<job>`

- **Status:** Accepted
- **Revisions:** v1 2026-12-29 (initial)
- **Deciders:** ligadata-zchen
- **Guard:** `OpenLineageEntityResolverTest#resolvePipeline_missingJobWithAutoCreatePipelines_createsItsPipelineInTheDefaultService`, `OpenLineageEntityResolverTest#resolvePipeline_autoCreateEntitiesAlone_createsNoPipeline`, `OpenLineageEntityCreatorTest#createPipeline_existingPipeline_isReturnedUnchanged`, `OpenLineageLineageResolutionIT#jobWithoutPipeline_writesTheEdgeWithoutOneAndReportsTheJob`
- **Related:** docs/plans/2026-12-29-liga-hadoop-integration-design.md (H2), openLineageSettings.json

## Context
OpenMetadata never created a pipeline from an OpenLineage event: a job without one was reported and
its edges carried no pipeline, so Spark lineage on LDP showed table → container with no Spark job in
between unless every job was registered by hand. `autoCreateEntities` already means "create missing
tables" and existing deployments rely on jobs not becoming pipelines.

## Decision
A new setting, `autoCreatePipelines` (default `false`), lets the endpoint create the pipeline of a
job that has none, independent of `autoCreateEntities`. The job is the parent run's job when the event
has one (a Spark application rather than each action). The pipeline goes to `defaultPipelineService`,
created as a Spark pipeline service when missing, and is named `<namespace>-<job name>` with the
namespace reduced to `[A-Za-z0-9_-]` (the name lookups already used), `::` in the job name replaced,
and a name over 256 characters cut with an 8-character SHA-256 suffix of the whole. Its display name is
the job name. The FQN is built quoted, so a job name with dots is one name part. An existing pipeline of
that name is reused and never changed; creation is authorized like a REST create and needs a caller.

## Consequences
One job name in two namespaces (two clusters) gives two pipelines; the same application name reused in
one namespace shares one pipeline, which is OpenLineage's own job identity (set distinct
`spark.app.name` or `spark.openlineage.parentJobName` to separate them). Turning the setting on creates
a pipeline for every job that reports events, so it is meant for deployments that want every job
cataloged.
