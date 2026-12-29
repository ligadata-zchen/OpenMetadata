# Session 2026-12-24 — Liga-BSL from the BSL Designer

Outcome: Liga-BSL can now read BSLs online from the BSL Designer: list, preview and select them
in the service form, and ingest them, as with module folders on a volume
([PR #5](https://github.com/ligadata-zchen/OpenMetadata/pull/5)). Running it on `2.1.2-liga.5`
turned up a Test Connection timeout and colliding sub-BSL destinations, both fixed in
[PR #6](https://github.com/ligadata-zchen/OpenMetadata/pull/6). The first BSL Designer agent run
succeeded; the idempotency rerun with the second fix is still to do.

| | |
|---|---|
| Branch | `feature/liga-di-bsl-pipelines` @ `4391a07` (merge of PR #6) |
| Merged today | PR #5 `1e86cd4` (2 commits), PR #6 `4391a07` (2 commits) |
| Images | `2.1.2-liga.5` (has #5); `liga.6` ingestion image needed for #6 |
| BSL Designer | `https://<host>:3955`, API under `/api`, OpenAPI at `/api/v3/api-docs` |
| Previous session | [2026-12-23](2026-12-23-liga-flare-fixes.md) |
| Guide | [`docs/liga-local-debug.md`](../liga-local-debug.md) |

## Timeline

| # | Topic | Finding | Result |
|---|---|---|---|
| 1 | BSL Designer API | OpenAPI spec read; reachable from WSL and containers over HTTPS with a self-signed certificate. Read-only calls needed: `POST /auth/login` (Bearer `data.token`; cookie or raw-token auth gives 401), `GET /bsl/all/latest`, `GET /bsl/{id}/{version}/dsl`. 12 top-level BSLs, 28 with sub-BSLs. A BSL's DSL is a tree: its files (`ENTITY`, `UPDATER_AND_SNAPSHOT`, `CACHE`, `POPULATE_CACHE`) plus its sub-BSLs; no file names | Design proposed; user chose **one pipeline per top-level BSL** and **always the latest version** |
| 2 | Implementation | Schema `liga/bslApiSource.json` (was a reserved stub): URL, username, password (encrypted), `bsls`, timeout, SSL. Browse `LIST_BSLS` + `bsl` kind; preview by name. `bsl_client.py`, real `BslApiFetcher`, file naming like volume module files, test-connection messages, UI picker on **BSLs**, docs panel | Against the real Designer: `DLH_DIM_SBSCRPTN` → 18 files, 0 errors, 39 tables, 28 containers, 76 edges; `ATHRZD_PRSN` → 4 files, 10/6/24 — [PR #5](https://github.com/ligadata-zchen/OpenMetadata/pull/5), merged |
| 3 | Java check confusion | Local `openmetadata-spec/target` kept a stale `LigaSourceBrowseAction` without `LIST_BSLS`: the VS Code Java language server compiles into the same folder | An isolated copy generated it correctly; image builds run `clean` and are unaffected |
| 4 | Test Connection fails on `liga.5` | Dialog stuck at "Establish connection"; runner log: CheckAccess and GetModules passed, **ParseDsl `[SIGNUM 14] Timer expired`** after the fixed 60 s step budget. Fetch is fast (0.1–0.8 s); Python ANTLR needs **~21 s** for `ATHRZD_PRSN.entity.dsl` (5 KB), while the 21 KB `entity.upd.state1.dsl` parses cold in 1.9 s | ParseDsl parses only the smallest file of the first unit with files: 0.7 s. One BSL (`e0a9679b…`) gets HTTP 500 from the Designer itself; it is skipped/reported |
| 5 | First agent run | `BSL_Cato` → `DLH_DIM_SBSCRPTN`: 100 % success, 164 records, 0 errors, 3 min 41 s; pipeline with 18 tasks | 10 warnings: `locationId` conflicts on `Flare4_LZ.CustomerEntityDest1` and `Flare4_LZ.retainZ` (each logged twice) |
| 6 | Second run (idempotency) | Pipeline, all 39 tables and 21/23 containers stay v0.1; the two warned containers bump to **v1.1** each run | Cause: sub-BSLs reuse destination names for different paths (`CustomerEntityDest1` ×4, `retainZ` ×3); the engine keys them by name, so each set collapses into one container rewritten every run. Edges carry no source, so renaming in the mapper alone would misattribute lineage |
| 7 | Sub-BSL fix | Analysing each sub-BSL on its own gives the same totals as the whole tree (0 errors, 39/28/76), so sub-BSLs are self-contained | Files carry their sub-BSL; `plan_unit` analyses per sub-BSL, renames a name used for different locations to `<sub-BSL>_<name>` (display name unchanged), merges into one pipeline. Real data: 28 distinct containers (was 23), 7 renamed. Also fixed: `ligaVersion` was never set on module pipelines — [PR #6](https://github.com/ligadata-zchen/OpenMetadata/pull/6), merged |

## Decisions

| Decision | Why |
|---|---|
| One pipeline per top-level BSL, sub-BSLs included | User choice; matches "BSL = module" of the volume source |
| Read the latest version; store the BSL by name | User choice; like Flare's latest deployed version; recorded as `ligaVersion` |
| Use `GET /bsl/{id}/{version}/dsl`, not `POST /bsl/convertToDsl` | Same tree from id + version; convertToDsl needs the whole BSL model posted |
| Name fetched files like volume module files | The API returns no names; the engine reads contents, names only appear in "defined in" |
| Read-only client | Only login and GET calls; the Designer also exposes create/save/delete/publish/compile |
| ParseDsl parses one small file | Proves fetch + grammar inside the fixed 60 s step budget; the agent run parses everything |
| Analyse a BSL Designer unit per sub-BSL; rename only colliding names | Keeps destinations and their lineage distinct without touching the copied engine; unchanged names for everything else |
| Leave the 4 un-regenerable TS files alone | quicktype fails on an unrelated `eventPublisherJob.json` error; generated output is not hand-edited (the 2026-12-23 comment edit in them was against that rule) |

## Verification

- Python: `ingestion/tests/unit/topology/pipeline/liga/` — 206 passed, 112 skipped; ruff clean. New today: 13 BSL Designer tests (client, fetcher, browse, preview, real `vas` files through the engine), 2 ParseDsl tests, 4 sub-BSL destination tests.
- UI: picker + browse API — 16 passed; ESLint and Prettier clean; `tsc` reports 38 errors, the same as the base branch.
- Java: `LigaSourceBrowseRequestClassConverterTest` — 5 passed (BSL Designer password typed for encryption/masking).
- Live: Test Connection steps against the Designer (0.6 / 0.1 / 0.7 s); first agent run on `liga.5` successful; per-sub-BSL plan on real `DLH_DIM_SBSCRPTN` checked.
- **Not done:** an agent run with PR #6, and the unchanged-DSL rerun that should show no new versions (the local stack was shut down).

## State at end of day

- Checkout on `feature/liga-di-bsl-pipelines` @ `4391a07`; untracked `tests/` (holds a JWT) and the summary PDF stay out.
- Local stack down. Images present up to `2.1.2-liga.5`.
- Service `BSL_Cato` (Liga-BSL, BSL Designer source, `bsls: [DLH_DIM_SBSCRPTN]`) with one metadata agent.

## Open items

- [ ] Build the `2.1.2-liga.6` ingestion image (PR #6); the server image is unchanged.
- [ ] Run the `BSL_Cato` agent twice on `liga.6`: renamed containers created, second run creates no new versions, no `locationId` conflict warnings.
- [ ] Delete the obsolete `Flare4_LZ.CustomerEntityDest1` and `Flare4_LZ.retainZ` if nothing else uses them (the connector never deletes containers).
- [ ] Update the "which build has which fix" table in `docs/liga-local-debug.md` (BSL Designer: PR #5 in `liga.5`; ParseDsl and sub-BSL fixes: PR #6, `liga.6`).
- [ ] BSL `e0a9679b…` returns HTTP 500 from the Designer's `/dsl` endpoint — report to the BSL Designer team.
- [ ] Python ANTLR is slow on some BSL entity files (~20 s each): agent runs take minutes per BSL. Investigate the grammar decision that falls back to full-context prediction (engine change → POC first, then re-sync).
- [ ] Each `locationId` conflict is logged twice per run (lookup and follow-up); log it once.
- [ ] Carried over: review the 20 machine-written translations of `message.dsl-preview-truncated`; Java IT for Liga service CRUD and `LIGA_SOURCE_BROWSE` authorization; Playwright spec for the form; version `-1` Flare pipelines.
