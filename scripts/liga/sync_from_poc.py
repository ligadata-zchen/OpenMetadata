#  Copyright 2026 Collate
#  Licensed under the Collate Community License, Version 1.0 (the "License");
#  you may not use this file except in compliance with the License.
#  You may obtain a copy of the License at
#  https://github.com/open-metadata/OpenMetadata/blob/main/ingestion/LICENSE
#  Unless required by applicable law or agreed to in writing, software
#  distributed under the License is distributed on an "AS IS" BASIS,
#  WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
#  See the License for the specific language governing permissions and
#  limitations under the License.

"""Copy the Liga DI DSL / BSL lineage engines from the ligameta-poc tree.

The engines are owned by ligameta-poc; this repo keeps verbatim copies. The only
edits applied on copy are the ingestion license header, a provenance line and the
import path of the generated ANTLR parser. Fix logic in the POC, then re-sync.

    python scripts/liga/sync_from_poc.py --poc /path/to/ligameta-poc          # write
    python scripts/liga/sync_from_poc.py --poc /path/to/ligameta-poc --check  # fail on drift
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PIPELINE_SOURCES = ROOT / "ingestion/src/metadata/ingestion/source/pipeline"
GRAMMAR_ROOT = ROOT / "openmetadata-spec/src/main/antlr4/com/ligadata"
PROVENANCE = PIPELINE_SOURCES / "liga_common/PROVENANCE.md"
TEST_ROOT = ROOT / "ingestion/tests/unit/topology/pipeline/liga"
RESOURCE_ROOT = ROOT / "ingestion/tests/unit/resources/liga"
GOLDEN_ROOT = RESOURCE_ROOT / "golden"

# POC suites that exercise the engines. test_omclient covers the POC REST client,
# which is replaced by the ingestion sink and not copied.
DI_TESTS = (
    "conftest.py",
    "test_corpus.py",
    "test_definitions.py",
    "test_emit.py",
    "test_envvars.py",
    "test_lineage.py",
    "test_parse.py",
)
BSL_TESTS = (*DI_TESTS, "test_bsl.py", "test_bsl_project.py")
# Corpora the copied tests and the golden plans read.
FIXTURE_DIRS = (
    ("dsllineage/dsls", "*.dsl"),
    ("dsllineage/envVars", "*.json"),
    ("bsllineage/bsls", "*.dsl"),
    ("bsllineage/envVars", "*.json"),
)
POC_TEST_ROOT_LINE = (
    'ROOT = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "{project}")'
)
COPIED_TEST_ROOT_LINE = (
    'ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "..", "resources", "liga", '
    '"{project}")'
)

ENGINE_FILES = (
    "parse.py",
    "definitions.py",
    "lineage.py",
    "entities.py",
    "exprs.py",
    "model.py",
    "build.py",
    "emit.py",
    "envvars.py",
    "location_identity.py",
)
GRAMMAR_FILES = ("DIDSL.g4", "DIDSLLex.g4")

HEADER = """#  Copyright 2026 Collate
#  Licensed under the Collate Community License, Version 1.0 (the "License");
#  you may not use this file except in compliance with the License.
#  You may obtain a copy of the License at
#  https://github.com/open-metadata/OpenMetadata/blob/main/ingestion/LICENSE
#  Unless required by applicable law or agreed to in writing, software
#  distributed under the License is distributed on an "AS IS" BASIS,
#  WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
#  See the License for the specific language governing permissions and
#  limitations under the License.
#  Copied from ligameta-poc/{source} by scripts/liga/sync_from_poc.py; edit the POC and re-sync.
"""


@dataclass(frozen=True)
class Engine:
    project: str
    target: str
    grammar_dir: str
    tests: tuple[str, ...]

    @property
    def poc_package(self) -> str:
        return f"{self.project}/{self.project}"

    @property
    def target_package(self) -> str:
        return f"{self.target}/engine"

    @property
    def generated_module(self) -> str:
        return f"metadata.generated.antlr.liga.{self.grammar_dir}"

    @property
    def engine_module(self) -> str:
        return f"metadata.ingestion.source.pipeline.{self.target}.engine"


ENGINES = (
    Engine("dsllineage", "ligadi", "didsl", DI_TESTS),
    Engine("bsllineage", "ligabsl", "bsl", BSL_TESTS),
)


def render_engine_file(engine: Engine, name: str, text: str) -> str:
    body = text.replace("from ._antlr.", f"from {engine.generated_module}.")
    return HEADER.format(source=f"{engine.poc_package}/{name}") + body


def render_test_file(engine: Engine, name: str, text: str) -> str:
    body = text.replace(f"from {engine.project}.", f"from {engine.engine_module}.")
    body = body.replace(
        POC_TEST_ROOT_LINE.format(project=engine.project), COPIED_TEST_ROOT_LINE.format(project=engine.project)
    )
    return HEADER.format(source=f"tests/{engine.project}/{name}") + body


def planned_files(poc: Path) -> dict[Path, tuple[str, str]]:
    """Target path -> (rendered content, POC-relative source path)."""
    out: dict[Path, tuple[str, str]] = {}
    for engine in ENGINES:
        for name in ENGINE_FILES:
            source = f"{engine.poc_package}/{name}"
            text = (poc / source).read_text(encoding="utf-8")
            out[PIPELINE_SOURCES / engine.target_package / name] = (render_engine_file(engine, name, text), source)
        for name in GRAMMAR_FILES:
            source = f"{engine.project}/grammar/{name}"
            out[GRAMMAR_ROOT / engine.grammar_dir / name] = ((poc / source).read_text(encoding="utf-8"), source)
        for name in engine.tests:
            source = f"tests/{engine.project}/{name}"
            text = (poc / source).read_text(encoding="utf-8")
            out[TEST_ROOT / engine.target / name] = (render_test_file(engine, name, text), source)
    for directory, pattern in FIXTURE_DIRS:
        for path in sorted((poc / directory).rglob(pattern)):
            source = str(path.relative_to(poc))
            out[RESOURCE_ROOT / source] = (path.read_text(encoding="utf-8"), source)
    return out


def golden_plans(poc: Path) -> dict[Path, str]:
    """Run the POC itself (engine + omclient.build_plan) to record the reference plans
    the connector must reproduce. Uses the POC's own generated parser."""
    from importlib import import_module

    cases = (
        ("dsllineage", "dsls", False, "ligadi.plan.json"),
        ("bsllineage", "bsls/vas", True, "ligabsl_vas.plan.json"),
    )
    out: dict[Path, str] = {}
    # importing the POC must not leave bytecode behind in its tree
    sys.dont_write_bytecode = True
    for project, corpus, include_dsl_objects, golden_name in cases:
        sys.path.insert(0, str(poc / project))
        try:
            build = import_module(f"{project}.build")
            emit = import_module(f"{project}.emit")
            envvars = import_module(f"{project}.envvars")
            omclient = import_module(f"{project}.omclient")
            env = envvars.load_env_dir(str(poc / project / "envVars"))
            sources = []
            for path in sorted((poc / project / corpus).rglob("*.dsl")):
                text, _ = envvars.substitute(path.read_text(encoding="utf-8"), env)
                sources.append((str(path.relative_to(poc / project)), text))
            catalog = emit.collapse_stage_lineage(build.build_catalog_from_text(sources))
            config = emit.ServiceConfig(**golden_service_config(include_dsl_objects))
            plan = omclient.build_plan(emit.to_openmetadata(catalog, config=config))
            out[GOLDEN_ROOT / golden_name] = json.dumps(plan.as_dict(), indent=1, sort_keys=True) + "\n"
        finally:
            sys.path.remove(str(poc / project))
            for module in [m for m in sys.modules if m == project or m.startswith(f"{project}.")]:
                del sys.modules[module]
    return out


def golden_service_config(include_dsl_objects: bool) -> dict:
    """Service names shared by the golden plans and the parity test."""
    return {
        "database_service": "liga_db",
        "storage_service": "liga_lz",
        "pipeline_service": "liga_pipelines",
        "database": "dsl",
        "default_schema": "dsl",
        "include_dsl_objects": include_dsl_objects,
    }


def poc_revision(poc: Path) -> str:
    result = subprocess.run(
        ["git", "-C", str(poc), "rev-parse", "--short", "HEAD"], capture_output=True, text=True, check=False
    )
    return result.stdout.strip() or "unknown"


def tracked(poc: Path, source: str) -> bool:
    result = subprocess.run(
        ["git", "-C", str(poc), "ls-files", "--error-unmatch", source], capture_output=True, check=False
    )
    return result.returncode == 0


def render_provenance(poc: Path, files: dict[Path, tuple[str, str]]) -> str:
    rows = []
    for target, (_, source) in sorted(files.items(), key=lambda item: str(item[0])):
        if target.is_relative_to(RESOURCE_ROOT):
            continue
        digest = hashlib.sha256((poc / source).read_bytes()).hexdigest()[:16]
        state = "tracked" if tracked(poc, source) else "untracked"
        rows.append(f"| `{source}` | `{target.relative_to(ROOT)}` | `{digest}` | {state} |")
    return "\n".join(
        [
            "# Liga engine provenance",
            "",
            f"Copied from the `ligameta-poc` working tree (HEAD `{poc_revision(poc)}`) by",
            "`scripts/liga/sync_from_poc.py`. Files untracked in the POC repository are identified by their",
            "sha256 only. Edits on copy: license header, provenance line, generated ANTLR import path (engines),",
            "engine import path and fixture root (tests). Logic changes go to the POC first; then run the script",
            "again (`--check` reports drift). Test fixtures and golden plans go to",
            "`ingestion/tests/unit/resources/liga/`.",
            "",
            "| POC source | Copy | sha256 (16) | POC git |",
            "|---|---|---|---|",
            *rows,
            "",
        ]
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--poc", type=Path, default=Path(os.environ.get("LIGA_POC_ROOT", "../ligameta-poc")))
    parser.add_argument("--check", action="store_true", help="Report copies that differ from the POC.")
    args = parser.parse_args()
    poc = args.poc.resolve()
    if not (poc / ENGINES[0].poc_package).is_dir():
        parser.error(f"not a ligameta-poc checkout: {poc}")

    files = planned_files(poc)
    golden = golden_plans(poc)
    files.update({path: (content, "golden plan") for path, content in golden.items()})
    if args.check:
        stale = [
            str(target.relative_to(ROOT))
            for target, (content, _) in files.items()
            if not target.is_file() or target.read_text(encoding="utf-8") != content
        ]
        if stale:
            sys.stderr.write("Liga engine copies differ from the POC:\n  " + "\n  ".join(stale) + "\n")
            return 1
        sys.stdout.write(f"{len(files)} Liga engine files match {poc}\n")
        return 0

    for target, (content, _) in files.items():
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")
    PROVENANCE.parent.mkdir(parents=True, exist_ok=True)
    PROVENANCE.write_text(render_provenance(poc, files), encoding="utf-8")
    sys.stdout.write(f"wrote {len(files)} files and {PROVENANCE.relative_to(ROOT)}\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
