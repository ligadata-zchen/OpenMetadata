# Session 2026-12-22 — Liga-DI / Liga-BSL local debug stack, form fixes, DSL preview

Outcome: the Liga connectors can now be tested from the UI on a workstation. Two service-form bugs
were found and fixed, a DSL **Preview** was added, and everything is in
[PR #1](https://github.com/ligadata-zchen/OpenMetadata/pull/1)
(`feature/liga-preview-dev-stack` → `feature/liga-di-bsl-pipelines`). Preview still needs new
images to run end to end.

| | |
|---|---|
| Base | `feature/liga-di-bsl-pipelines` @ `b31ee7d` (OpenMetadata `2.1.2-release` + Liga commits) |
| Branch / PR | `feature/liga-preview-dev-stack`, [PR #1](https://github.com/ligadata-zchen/OpenMetadata/pull/1) — 4 commits, 51 files |
| Guide | [`docs/liga-local-debug.md`](../liga-local-debug.md) |
| Images used | `ligadatainc/openmetadata-{server,ingestion}:2.1.2-liga.1` (prebuilt, without today's fixes) |

## Timeline

| # | Topic | What happened | Result |
|---|---|---|---|
| 1 | Where to run | `.env.local` pointed at the live deployment (Postgres `ometadata`, `opensearch-om`, `airflow-om`). A local server there would migrate the live DB, double-run scheduled apps and write the live indexes | Local Postgres DB `ometadata` set up; everything else local |
| 2 | Env mapping + VS Code | `scripts/liga/dev-stack.sh` maps `.env.local` onto the server/runner variables without shell expansion; `.vscode/launch.json` + `tasks.json` (git-ignored) | Containers reach WSL through `host.docker.internal` (tested); the WSL IP is **not** reachable. `airflow_dev` DB created |
| 3 | OpenSearch | The shared OpenSearch API is not reachable (9200 times out; 8686 is the Dashboards ingress) | Local OpenSearch container |
| 4 | Prebuilt images | Building the jar and images locally was too slow; switched the compose file to the `2.1.2-liga.1` images, with a one-shot `migrate` service, JDWP :5005, and an optional live-code overlay for the Liga Python | `dev-stack.sh up` verified: server revision `b31ee7d`, server sees Airflow `2.1.2.0`, runner reaches the server |
| 5 | Debug guide | Wrote `docs/liga-local-debug.md` | Indexed in `docs/index.md` |
| 6 | UI dev server :3000 | `/usr/bin/yarn` is Ubuntu's `cmdtest`; the UI requires Node ≥ 22.23.5 (`.nvmrc`), default was 22.23.2 | `nvm install 22.23.5`, Yarn 1.22.22 for it; `dev-stack.sh ui` now picks both. Browser debug configs added |
| 7 | Bug: empty service form | Connect step had no fields; "No filter patterns are available". `public/jsons/connectionSchemas/.../ligaDIConnection.json` was missing (404) — the Liga commit never ran `yarn parse-schema` | Regenerated (additions only); Vite restarted (it lists `public/` only at startup) |
| 8 | Bug: Load environments 400 | Runner validates the browse request against the full connection schema, which requires `dslSource.environment` and the publish targets — the environment is what browsing picks | `browsableConfig` in `rest/ligaSourceAPI.ts` sends blanks for those fields; verified against the running runner (now reaches Flare: "needs Username and Password") |
| 9 | Bug: `EntityLinkParser.js` has no default export | The ANTLR JS parsers were regenerated at 16:09 while Vite ran; Vite cached the half-written empty file | `touch src/generated/antlr/*.js`; added to troubleshooting |
| 10 | Feature: DSL Preview | Decided: full schema + runner + UI change (rebuild accepted); raw text, `${VAR}` unresolved | New `PREVIEW` browse action + `content` field; runner preview for volume (`*.dsl` only, inside Root Path) and Flare (deployed DSL); 100,000-char cap; `LigaDslPreviewDialog` reusing `Dialog` + `TextRenderer`; key translated in 20 locales |
| 11 | PR | Committed in 4 logical commits, pushed, PR opened. Before pushing: the compose file held the real OpenSearch admin password (same as `.env.local`) — replaced with `${OPENSEARCH_ADMIN_PASSWORD}`. `tests/` (has `jwt_token`) and the summary PDF left out | [PR #1](https://github.com/ligadata-zchen/OpenMetadata/pull/1) |
| 12 | Debug guide update | Added the build/fix matrix, `OPENSEARCH_ADMIN_PASSWORD`, UI stop/restart, new symptoms | This doc linked from the guide |

## Decisions

| Decision | Why |
|---|---|
| Local database, local OpenSearch, local runner | The live DB would be migrated; the live OpenSearch API is unreachable; the live Airflow cannot call back to a laptop and lacks the branch code |
| Prebuilt images instead of local builds | Jar + image builds took too long for a debug loop; Python fixes use the live-code overlay, UI fixes use the :3000 dev server |
| Fix browse in the UI, not the schema | No image rebuild needed; the runner already rejects listing pipelines without an environment |
| Preview through a new `PREVIEW` action | Only the runner can read Flare and the volume; a schema change forces new server and ingestion images (accepted) |
| Preview shows raw DSL | Resolving `${VAR}` would put Flare masterEnv values (possibly secrets) into the browser |
| Volume preview limited to `*.dsl` inside Root Path | `envVars.json` under the root holds env-var values |
| Preview cap 100,000 characters | Same as the UI `TextRenderer` (`MAX_PREVIEW_TEXT_CHARS`), so its "download the file" message never shows |
| No secrets in tracked files | The fork is public |

## Verification

- Python: `ingestion/tests/unit/topology/pipeline/liga/` — 183 passed, 112 skipped (copied POC suites); ruff clean.
- UI: picker + browse API — 13 passed; ESLint 0 errors (2 sequential-call warnings that were already there); Prettier clean; `tsc` reports 38 errors, the same as the base branch, none in Liga files.
- Java: regenerated `LigaSourceBrowseAction` has `PREVIEW`; `LigaSourceBrowseResponse` has `content`.
- Live stack: form renders on :3000; half-filled browse passes validation. **Preview not yet run end to end.**

## State of the workstation at end of day

- Containers `liga_dev_{opensearch,ingestion,server}` running from `2.1.2-liga.1`; `liga_dev_migrate` exited 0.
- Postgres (`ligameta-db`, :5432): databases `ometadata` and `airflow_dev`.
- nvm Node 22.23.5 + Yarn 1.22.22 installed; default Node unchanged.
- UI dev server stopped (process killed, exit 137); restart with `scripts/liga/dev-stack.sh ui`.
- Checkout on `feature/liga-preview-dev-stack`; untracked `tests/` and the summary PDF are not committed.

## Open items

- [ ] Build `2.1.2-liga.2` server and ingestion images from PR #1 ([deployment guide](../liga-pipelines-deployment.md) §3–4); set `OM_SERVER_IMAGE` / `OM_INGESTION_IMAGE` in `.env.local`.
- [ ] Run Preview end to end (volume file and Flare pipeline).
- [ ] Load environments / pipelines with real Flare credentials; Test Connection; run both agents twice (the second run must create no new versions).
- [ ] Review the 20 machine-written translations of `message.dsl-preview-truncated`.
- [ ] Java IT for Liga service CRUD and `LIGA_SOURCE_BROWSE` authorization; Playwright spec for the form (carried over from the design doc).
- [ ] Merge PR #1.
