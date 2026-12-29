# Sessions 2026-12-28 / 29 — AI Fabric: Liga-MLflow and Liga-JupyterHub

Outcome: two new services for the AI Fabric, built from the designs of 2026-12-28 and pushed as
branch `feature/liga-aifabric-mlflow`. **Liga-MLflow** (ML model service) reads MLflow 2.x and 3.x
over one REST client; **Liga-JupyterHub** (pipeline service) publishes the notebook environments.
On `2.1.2-liga.8` the Liga-MLflow Test Connection passes after a class-name fix, and the first
Liga-JupyterHub agent run created the six environments. Environments stay pipelines; Container
was reviewed and rejected.

| | |
|---|---|
| Branch | `feature/liga-aifabric-mlflow` (pushed, no PR), from `feature/liga-di-bsl-pipelines` @ `4391a07` |
| Commits | `c63a02b` feat(aifabric): Liga-MLflow and Liga-JupyterHub services · `1e73bac` fix(aifabric): name the MLflow connection LigaMLflowConnection |
| Images | `2.1.2-liga.7` (has `c63a02b`, Test Connection fails), `2.1.2-liga.8` (has `1e73bac`) |
| Designs | [Liga-MLflow](../plans/2026-12-28-liga-mlflow-design.md) · [AI Fabric / Liga-JupyterHub](../plans/2026-12-28-liga-aifabric-jupyterhub-design.md) |
| Targets | MLflow 2.16.2 (`MLFLOW_API_URL`, basic auth) · JupyterHub 4.1.6 (`AI_FABARIC_URL`, LDAP login) |
| Previous session | [2026-12-24](2026-12-24-liga-bsl-designer.md) |
| Guide | [`docs/liga-local-debug.md`](../liga-local-debug.md) (AI Fabric steps added) |

## Timeline

| # | Topic | Finding | Result |
|---|---|---|---|
| 1 | Plan | MLflow 2.16.2 in production; the mlflow 3.x library adds a prompt filter that returns 0 models on 2.x, and `logged-models` is 404 on 2.x. OpenMetadata 2.1.2 has native LLM entities, so Open WebUI / Ollama connectors were dropped | Two designs: one REST client for both MLflow majors (no `mlflow` package, no version selector); JupyterHub environments as pipelines (§4a); experiments in an auto-created `<service>_experiments` pipeline service so MLflow is configured once |
| 2 | Liga-MLflow | Schema, test-connection definition, `client.py` (api/2.0 → ajax-api fallback for `--static-prefix`), `mapping.py`, `metadata.py` (topology: experiments → runs → data lineage, then models, then environment lineage), shared `liga_aifabric` layer (custom properties `ligaSource` / `ligaImages`, exact data-reference resolver with a bounded cache, SSL helper) | 20 tests on a fake MLflow shaped like 2.x, static-prefix and 3.x |
| 3 | Hub probe (read-only) | `AI_FABARIC_URL` is the spawn page (`…/hub/spawn`), so the first login hit `/hub/spawn/hub/login` (403). Spawn page: plain KubeSpawner markup, 6 profiles. `GET /hub/api/users?state=active` with session + `X-XSRFToken` works for the admin account; 0 active servers | The client keeps the path before `/hub`; a host named `hub…` broke the first version (caught by a test) |
| 4 | Liga-JupyterHub | `hub_client.py` (form login with `_xsrf`, session renewal, `lxml` spawn parser — bs4 is not a declared dependency), `k8s_client.py` (image-puller `profilelist-<N>`, server pods), `mapping.py`, `metadata.py`, `connection.py` | 31 tests on a fake hub with the live profile markup as fixture; live: version, 6 profiles with CPU/memory, user list |
| 5 | Runs of servers | The hub forgets stopped servers | A server start is written Pending; a later agent run closes it (Successful, ended at last activity) by reading back Pending runs of the last 30 days |
| 6 | Server + UI | `sslConfig` (a oneOf) of both connections must be re-typed for masking / secrets | `NestedConfigClassConverter` entries + test; UI icons, display names, loaders, beta list, docs panels; TS regenerated (the four known eventPublisherJob failures left untouched); notebook helper ported to `liga_aifabric/notebook/` |
| 7 | Branch | User asked for a separate branch | `feature/liga-aifabric-mlflow`, commit `c63a02b`, pushed |
| 8 | Test Connection fails on `liga.7` | "Invalid LigaMLflow connection: the connection could not be converted"; server log: `ClassNotFoundException`. The server builds `…connections.mlmodel.<type>Connection` = `LigaMLflowConnection`; the schema produced `LigaMlflowConnection`. Python derives the module `ligaMLflowConnection` the same way | Schema renamed to `ligaMLflowConnection.json` / `LigaMLflowConnection`, everything regenerated; type `LigaMLflow` unchanged. Type → class tests added on both sides — `1e73bac`, pushed. Liga-JupyterHub already matched |
| 9 | First Liga-JupyterHub run | `AIFabric_conn` on `liga.8`: Test Connection passes; agent run successful in 4.5 s — source 12 records, sink 18, 0 errors; log `6 environment(s), 0 active server(s)` | Six pipelines with description, CPU/memory, `ligaSource`. No `ligaImages` (Kubernetes off, no image choices) and no runs. The Pipelines tab showed 0 while the API listed 6 (stale count) |
| 10 | Container instead of pipeline? | An OpenMetadata Container is an object-store path (S3/ADLS/GCS bucket or folder) in a storage service, not a runtime container; environments as Containers would sit under Storage as data assets, lose run history and mix with the Liga-DI landing zones | Kept as pipelines (user agreed); reasoning added to the design §4a |

## Decisions

| Decision | Why |
|---|---|
| One MLflow REST client for 2.x and 3.x | The library is version-bound (3.x filters away every 2.x model); the REST API is the same on both majors |
| Experiments in an auto-created CustomPipeline service | MLflow URL and credentials are entered once, in the Liga-MLflow service |
| Environments as pipelines, not Containers | Container means stored data; pipelines give a detail page, run history and lineage to experiments (§4a) |
| Never read the hub's Kubernetes secret | Profiles come from the spawn page, images from the image-puller DaemonSet |
| `lxml` for the spawn page | Declared ingestion dependency; BeautifulSoup is not |
| Separate branch `feature/liga-aifabric-mlflow` | User request; not yet merged into `feature/liga-di-bsl-pipelines` |

## Verification

- Python: Liga suites 261 passed, 112 skipped (before the rename); after it the AI Fabric tests 57 passed; ruff clean.
- Java: converter tests (`LigaAiFabricConnectionClassConverterTest`, `NestedConfigClassConverterTest`, `ClassConverterFactoryTest`) 32 passed, run with the JUnit console launcher: `mvn test` stops on an unrelated `ESLineageGraphBuilderTest` compile error against the locally installed shaded Elasticsearch client.
- UI: ESLint and Prettier clean; `tsc` 38 errors, the same with and without the change.
- Live: hub client read-only against JupyterHub 4.1.6; Liga-MLflow Test Connection on `liga.8`; first Liga-JupyterHub agent run.
- **Not done:** a Liga-MLflow agent run; environment and data lineage (needs `ligaImages` and tagged runs); a run with an active user server.

## State at end of day

- Checkout on `feature/liga-aifabric-mlflow` @ `1e73bac` plus this log and the design updates (uncommitted); untracked `tests/` (holds a JWT) and the summary PDF stay out.
- Local stack on `2.1.2-liga.8`; services `AIFabric_MLFlow` (Liga-MLflow, Test Connection passes) and `AIFabric_conn` (Liga-JupyterHub, six environments).

## Open items

- [ ] Run the `AIFabric_MLFlow` agent with Environment Service = `AIFabric_conn`: models, `AIFabric_MLFlow_experiments`, runs, experiment → model lineage.
- [ ] Profile images: enable Kubernetes in `AIFabric_conn` (runner needs read on DaemonSet and pods in `jphub`; mount a kubeconfig for the local Docker runner).
- [ ] Install the notebook helper in the singleuser images (`/opt/aifabric`, `/etc/ipython/ipython_config.py`) so runs carry `aifabric.image` and data references; add it to the deployment guide.
- [ ] Start a notebook server, run the agent (Pending run), stop it, run again (closed run).
- [ ] Optional: make the environment task type and description read "notebook environment".
- [ ] PR `feature/liga-aifabric-mlflow` → `feature/liga-di-bsl-pipelines` when the live runs are done; refresh the local Maven repository so `mvn test` compiles again.
