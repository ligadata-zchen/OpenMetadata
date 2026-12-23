# Session 2026-12-23 — Liga-DI on real Flare: env name, container lookup, `${VAR}` values

Outcome: running Liga-DI against Flare prod (Flare41_Cato) turned up three connector defects, all
fixed and merged into `feature/liga-di-bsl-pipelines` ([PR #2](https://github.com/ligadata-zchen/OpenMetadata/pull/2),
[PR #3](https://github.com/ligadata-zchen/OpenMetadata/pull/3)). Version `-1` Flare pipelines
turned out to be a Flare limitation, not a connector bug. The `2.1.2-liga.4` images contain
PRs #1–#3 (checked inside both images).

| | |
|---|---|
| Branch | `feature/liga-di-bsl-pipelines` @ `bad9acc` (merge of PR #3) |
| Merged today | PR #2 `42745a1` (3 commits), PR #3 `bad9acc` (1 commit) |
| Images | `ligadatainc/openmetadata-{server,ingestion}:2.1.2-liga.4` |
| Previous session | [2026-12-22](2026-12-22-liga-local-debug.md) |
| Guide | [`docs/liga-local-debug.md`](../liga-local-debug.md) |

## Timeline

| # | Topic | Finding | Result |
|---|---|---|---|
| 1 | Terminal shows Python 3.11.8 with `py312` active | VS Code activates `py312` before `.bashrc`; `pyenv init --path` then puts `~/.pyenv/shims` (global 3.11.8) in front; `conda activate py312` is a no-op because conda thinks it is already active | Explained; options: skip `pyenv init` when `CONDA_PREFIX` is set (recommended), set `python.terminal.activateEnvironment: false`, or drop pyenv. `~/.bashrc` not changed |
| 2 | Connection Details shows the environment UUID | Picker stored the id; the runner already resolves an environment by name or id | Picker stores the name (`prod`); a saved id still shows as selected. Help text updated, form schemas and TS types regenerated — PR #2 |
| 3 | Preview: "CCN_CDR: no deployed version" | 19 of 32 prod pipelines report version `-1`, all deployed by `AutoTest`. Every portal endpoint tried fails for them: `getDeployedDSL` with `-1`/`1`/`0`/`null`/empty, `getPublicDSL/{id}/-1` (works only for published pipelines), `getPendingDSL`, `getLocalDeployedDSL` | Not fixable from Flare's API. The POC never fetched them either: it hides `-1` and refuses its DSL; its `CCN_CDR.dsl`/`DPI_CDR.dsl` were placed by hand. Volume source covers them. User: "only deployed pipelines get a version — OK for now" |
| 4 | Agent run: "Invalid field name columns" | The asset lookup asked containers for `columns`/`tableConstraints`; OpenMetadata refused it, so existing containers were recreated, and the uncaught follow-up lookup aborted the asset stage | Per-type fields (tables: `columns, extension, tableConstraints`; containers: `dataModel, extension`). Test fake now refuses unknown fields; new test runs Liga-DI over `CCN_CDR.dsl` twice and checks the second run patches the containers — PR #2 |
| 5 | Commit + PR | PR #1 had already been merged, so the push could not join it; its description was briefly edited by mistake and restored | [PR #2](https://github.com/ligadata-zchen/OpenMetadata/pull/2) opened (3 commits: container fix, environment name, docs); merged by the user |
| 6 | `RUN airflow db migrate && rm -f /opt/airflow/airflow.db` in the image build | Upstream step (2024, `d8e2187`): creates `airflow.cfg` at build time against a throwaway SQLite file, then deletes it; the real database is migrated at container start | Explained, no change |
| 7 | `${RFS_FS_Live}` left unresolved in container descriptions | This Flare build's `getMasterEnv` lists variables as bare names with no values, which the parser did not read at all. Values live in the portal: `/environments/getEnvironment/{id}` → `parameters[]` | `env_variables()` takes values from the portal parameters, keeps masterEnv values (older builds), reports names with no value, falls back to masterEnv if the portal fails. Checked against Flare prod: all 7 variables resolve — [PR #3](https://github.com/ligadata-zchen/OpenMetadata/pull/3), merged |
| 8 | UI: `vite http proxy error … socket hang up` | The request came 15 s after the server container started, while it was still booting | Harmless; wait for `dev-stack.sh status` → server 200 |
| 9 | Server container "unhealthy" | The compose health check runs `curl`, absent from the busybox-based `liga.4` server image | Check now uses `/busybox/wget`, falling back to `curl`; tested in the running container. **Not committed yet** |

## Decisions

| Decision | Why |
|---|---|
| Store the Flare environment by name | Readable in Connection Details; the runner accepts name or id; pipelines are stored by name. Trade-off: a renamed environment must be picked again |
| Leave version `-1` pipelines to the Volume source | Flare cannot generate their DSL from any portal endpoint; only deployed pipelines get a version |
| Env-var values from the portal environment `parameters` | `getMasterEnv` lists names only on this build; the portal record is where Flare keeps the values |
| Values never logged or returned | Unchanged policy: only resolved paths appear in descriptions and location keys |
| One PR per fix after a merge | Pushing to a merged PR's branch does not reach the base branch |

## Verification

- Python: `ingestion/tests/unit/topology/pipeline/liga/` — 187 passed, 112 skipped (the copied POC suites' own skips); ruff clean. New today: 1 two-run container test, 3 env-var tests.
- UI: picker + browse API — 14 passed (2 new for the environment name); ESLint and Prettier clean.
- Against Flare prod (read-only, from the runner container; names printed, never values): all 7 environment variables resolve with the fixed client.
- `2.1.2-liga.4` images: the ingestion image has the Preview, container-lookup and env-var code; the server UI bundle has the Liga form schemas with the environment-name help text.
- Not yet observed end to end on `liga.4`: an agent run producing resolved paths and patched containers.

## Impact to expect on the next Flare41_Cato run

- Descriptions show real paths instead of `${RFS_FS_Live}`, `${HDFS_OUTPUT}`, …
- `locationId` of the affected tables/containers changes (the key now holds the resolved path). Liga-created entities are patched; entities owned by another connector keep the old value unless **Overwrite locationId** is on.
- The three containers the failed run created are patched, not duplicated.

## State at end of day

- Checkout on `feature/liga-di-bsl-pipelines` @ `bad9acc`.
- Committed with this doc (PR #4): the health-check change, the debug-guide build table and the D13 note. Untracked and deliberately left out: `tests/` (holds a JWT) and the summary PDF.
- Local stack down; `2.1.2-liga.4` images present.

## Open items

- [x] Commit the compose health-check fix (next PR).
- [ ] `dev-stack.sh up` on `liga.4` and rerun the Flare41_Cato agent: confirm resolved paths, patched containers, new `locationId`s, no `Invalid field name` warnings.
- [x] Update the "which build has which fix" table in `docs/liga-local-debug.md` (`liga.4` now has everything).
- [x] Design doc: D13 says env-var values come from `getMasterEnv`; record that they come from the portal environment `parameters` on this Flare build.
- [ ] Version `-1` pipelines: ask the Flare team for an endpoint returning the DSL of API-deployed pipelines, or add a Volume fallback to the Flare source.
- [ ] Carried over: review the 20 machine-written translations of `message.dsl-preview-truncated`; Java IT for Liga service CRUD and `LIGA_SOURCE_BROWSE` authorization; Playwright spec for the form.
