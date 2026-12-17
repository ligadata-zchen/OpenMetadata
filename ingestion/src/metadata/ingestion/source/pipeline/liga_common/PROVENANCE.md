# Liga engine provenance

Copied from the `ligameta-poc` working tree (HEAD `4b9db3b`) by
`scripts/liga/sync_from_poc.py`. Files untracked in the POC repository are identified by their
sha256 only. Edits on copy: license header, provenance line, generated ANTLR import path (engines),
engine import path and fixture root (tests). Logic changes go to the POC first; then run the script
again (`--check` reports drift). Test fixtures and golden plans go to
`ingestion/tests/unit/resources/liga/`.

| POC source | Copy | sha256 (16) | POC git |
|---|---|---|---|
| `bsllineage/bsllineage/build.py` | `ingestion/src/metadata/ingestion/source/pipeline/ligabsl/engine/build.py` | `2d9ff8e1914dd8ae` | untracked |
| `bsllineage/bsllineage/definitions.py` | `ingestion/src/metadata/ingestion/source/pipeline/ligabsl/engine/definitions.py` | `4b838ae535092ad6` | untracked |
| `bsllineage/bsllineage/emit.py` | `ingestion/src/metadata/ingestion/source/pipeline/ligabsl/engine/emit.py` | `686e1643b67eb32e` | untracked |
| `bsllineage/bsllineage/entities.py` | `ingestion/src/metadata/ingestion/source/pipeline/ligabsl/engine/entities.py` | `e9f75157ee1b34c2` | untracked |
| `bsllineage/bsllineage/envvars.py` | `ingestion/src/metadata/ingestion/source/pipeline/ligabsl/engine/envvars.py` | `47b897900bae7b8c` | untracked |
| `bsllineage/bsllineage/exprs.py` | `ingestion/src/metadata/ingestion/source/pipeline/ligabsl/engine/exprs.py` | `96ba46ea3b71123a` | untracked |
| `bsllineage/bsllineage/lineage.py` | `ingestion/src/metadata/ingestion/source/pipeline/ligabsl/engine/lineage.py` | `b62a8e55b70c81e4` | untracked |
| `bsllineage/bsllineage/location_identity.py` | `ingestion/src/metadata/ingestion/source/pipeline/ligabsl/engine/location_identity.py` | `11415191ac989fbb` | untracked |
| `bsllineage/bsllineage/model.py` | `ingestion/src/metadata/ingestion/source/pipeline/ligabsl/engine/model.py` | `c60596aaf20f7f19` | untracked |
| `bsllineage/bsllineage/parse.py` | `ingestion/src/metadata/ingestion/source/pipeline/ligabsl/engine/parse.py` | `153582693efaf416` | untracked |
| `dsllineage/dsllineage/build.py` | `ingestion/src/metadata/ingestion/source/pipeline/ligadi/engine/build.py` | `2d9ff8e1914dd8ae` | untracked |
| `dsllineage/dsllineage/definitions.py` | `ingestion/src/metadata/ingestion/source/pipeline/ligadi/engine/definitions.py` | `add3ca205ac99aea` | untracked |
| `dsllineage/dsllineage/emit.py` | `ingestion/src/metadata/ingestion/source/pipeline/ligadi/engine/emit.py` | `e8c69d47cff2e57a` | untracked |
| `dsllineage/dsllineage/entities.py` | `ingestion/src/metadata/ingestion/source/pipeline/ligadi/engine/entities.py` | `553b8a689cca2280` | untracked |
| `dsllineage/dsllineage/envvars.py` | `ingestion/src/metadata/ingestion/source/pipeline/ligadi/engine/envvars.py` | `47b897900bae7b8c` | untracked |
| `dsllineage/dsllineage/exprs.py` | `ingestion/src/metadata/ingestion/source/pipeline/ligadi/engine/exprs.py` | `0858a1a9b5c78bcb` | untracked |
| `dsllineage/dsllineage/lineage.py` | `ingestion/src/metadata/ingestion/source/pipeline/ligadi/engine/lineage.py` | `feda47567d05ad43` | untracked |
| `dsllineage/dsllineage/location_identity.py` | `ingestion/src/metadata/ingestion/source/pipeline/ligadi/engine/location_identity.py` | `11415191ac989fbb` | untracked |
| `dsllineage/dsllineage/model.py` | `ingestion/src/metadata/ingestion/source/pipeline/ligadi/engine/model.py` | `ed3bb221ddfc3d4f` | untracked |
| `dsllineage/dsllineage/parse.py` | `ingestion/src/metadata/ingestion/source/pipeline/ligadi/engine/parse.py` | `15d88430257ab1f6` | untracked |
| `tests/bsllineage/conftest.py` | `ingestion/tests/unit/topology/pipeline/liga/ligabsl/conftest.py` | `9a0f1cfbe7015782` | untracked |
| `tests/bsllineage/test_bsl.py` | `ingestion/tests/unit/topology/pipeline/liga/ligabsl/test_bsl.py` | `0f87d485bee2f7b9` | untracked |
| `tests/bsllineage/test_bsl_project.py` | `ingestion/tests/unit/topology/pipeline/liga/ligabsl/test_bsl_project.py` | `c4f5b21d3825681e` | untracked |
| `tests/bsllineage/test_corpus.py` | `ingestion/tests/unit/topology/pipeline/liga/ligabsl/test_corpus.py` | `d5cc885b23771d76` | untracked |
| `tests/bsllineage/test_definitions.py` | `ingestion/tests/unit/topology/pipeline/liga/ligabsl/test_definitions.py` | `a6e40a8275ca3fb9` | untracked |
| `tests/bsllineage/test_emit.py` | `ingestion/tests/unit/topology/pipeline/liga/ligabsl/test_emit.py` | `86890d0d6168f697` | untracked |
| `tests/bsllineage/test_envvars.py` | `ingestion/tests/unit/topology/pipeline/liga/ligabsl/test_envvars.py` | `d77e36a9a4ee9efd` | untracked |
| `tests/bsllineage/test_lineage.py` | `ingestion/tests/unit/topology/pipeline/liga/ligabsl/test_lineage.py` | `311182b72bc94990` | untracked |
| `tests/bsllineage/test_parse.py` | `ingestion/tests/unit/topology/pipeline/liga/ligabsl/test_parse.py` | `4f5515bb592136a2` | untracked |
| `tests/dsllineage/conftest.py` | `ingestion/tests/unit/topology/pipeline/liga/ligadi/conftest.py` | `7f47ef9aca802b68` | untracked |
| `tests/dsllineage/test_corpus.py` | `ingestion/tests/unit/topology/pipeline/liga/ligadi/test_corpus.py` | `c51663e46b50a506` | untracked |
| `tests/dsllineage/test_definitions.py` | `ingestion/tests/unit/topology/pipeline/liga/ligadi/test_definitions.py` | `d4ed8f5d424e5960` | untracked |
| `tests/dsllineage/test_emit.py` | `ingestion/tests/unit/topology/pipeline/liga/ligadi/test_emit.py` | `b9153d5c2acb60ba` | untracked |
| `tests/dsllineage/test_envvars.py` | `ingestion/tests/unit/topology/pipeline/liga/ligadi/test_envvars.py` | `8669d272d6b3f874` | untracked |
| `tests/dsllineage/test_lineage.py` | `ingestion/tests/unit/topology/pipeline/liga/ligadi/test_lineage.py` | `b1c83ae972338c63` | untracked |
| `tests/dsllineage/test_parse.py` | `ingestion/tests/unit/topology/pipeline/liga/ligadi/test_parse.py` | `7c39f3f051805ce3` | untracked |
| `bsllineage/grammar/DIDSL.g4` | `openmetadata-spec/src/main/antlr4/com/ligadata/bsl/DIDSL.g4` | `a036454cea71008c` | untracked |
| `bsllineage/grammar/DIDSLLex.g4` | `openmetadata-spec/src/main/antlr4/com/ligadata/bsl/DIDSLLex.g4` | `63b5aafd424ec016` | untracked |
| `dsllineage/grammar/DIDSL.g4` | `openmetadata-spec/src/main/antlr4/com/ligadata/didsl/DIDSL.g4` | `5ad58805c0d2abe3` | untracked |
| `dsllineage/grammar/DIDSLLex.g4` | `openmetadata-spec/src/main/antlr4/com/ligadata/didsl/DIDSLLex.g4` | `3ce22672e38f612c` | untracked |
