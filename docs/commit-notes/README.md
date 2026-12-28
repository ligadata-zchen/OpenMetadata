# Commit notes

Per-change notes for work carried on top of an upstream OpenMetadata release: what each commit
changed, why, and how it was verified. Git history records *that* a file changed; these notes record
the intent and the review context.

| Note | Change | Base | Commits |
|---|---|---|---|
| [2026-12-17-liga-server-side.md](2026-12-17-liga-server-side.md) | Liga-DI / Liga-BSL: schemas, Java backend, UI | `2.1.2-release` (`6818e729e4f`) | `ab0123c7c2a`, `b31ee7d8679` |
| [2026-12-17-liga-pipeline-plugin.md](2026-12-17-liga-pipeline-plugin.md) | Liga-DI / Liga-BSL: Python ingestion connectors, runner image | `2.1.2-release` (`6818e729e4f`) | `ab0123c7c2a`, `e4c3971efe9` |

Design: [`docs/plans/2026-12-17-liga-di-bsl-pipeline-connectors-design.md`](../plans/2026-12-17-liga-di-bsl-pipeline-connectors-design.md).
Deployment: [`docs/liga-pipelines-deployment.md`](../liga-pipelines-deployment.md).

## Commit history (branch `feature/liga-di-bsl-pipelines`)

| Commit | Date | Subject | Server-side | Pipeline plugin |
|---|---|---|---|---|
| `b31ee7d8679` | 2026-12-17 15:06 | build: keep Liga grammars out of the Java ANTLR build | `openmetadata-spec/pom.xml` | — |
| `e4c3971efe9` | 2026-12-17 14:49 | build(ingestion): compile Liga grammars in Dockerfile.ci; add deployment guide | — | `ingestion/Dockerfile.ci`, deployment guide |
| `ab0123c7c2a` | 2026-12-17 14:33 | feat(pipeline): Liga-DI and Liga-BSL pipeline services | schemas, Java, UI (254 files total) | connectors, tests, fixtures |
| `6818e729e4f` | 2026-12-16 | fix(security): bump pymongo to 4.20.3 — **base, tag `2.1.2-release`** | | |

`ab0123c7c2a` touches both sides; each note lists only its own files.
