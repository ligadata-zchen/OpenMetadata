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

"""Generate ingestion models and parsers, then record their freshness manifest."""

from __future__ import annotations

import argparse
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GENERATED_ROOT = ROOT / "ingestion/src/metadata/generated"
ANTLR_GRAMMAR = ROOT / "openmetadata-spec/src/main/antlr4/org/openmetadata/schema"
JS_GENERATED_ROOT = ROOT / "openmetadata-ui/src/main/resources/ui/src/generated/antlr"
# Both Liga grammars are named DIDSL (BSL forked the DI DSL), so each gets its own package.
LIGA_GRAMMAR_ROOT = ROOT / "openmetadata-spec/src/main/antlr4/com/ligadata"
LIGA_GRAMMARS = ("didsl", "bsl")


def run(command: list[str]) -> None:
    subprocess.run(command, cwd=ROOT, check=True)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Generate ingestion models and ANTLR parsers.")
    parser.add_argument(
        "--python-only",
        action="store_true",
        help="Skip generating the UI JavaScript ANTLR parser.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    pins = re.findall(
        r"^ANTLR_VERSION\s*:?=\s*(\S+)\s*$",
        (ROOT / "Makefile").read_text(),
        re.MULTILINE,
    )
    if len(pins) != 1:
        raise RuntimeError("Expected one ANTLR_VERSION pin in Makefile")
    antlr = shutil.which("antlr4")
    if not antlr:
        raise RuntimeError(f"ANTLR {pins[0]} is required; run make install_antlr_cli")
    result = subprocess.run([antlr], cwd=ROOT, capture_output=True, text=True, check=True)
    version = re.search(r"ANTLR Parser Generator\s+Version\s+(\S+)", result.stdout + result.stderr)
    if not version or version.group(1) != pins[0]:
        found = version.group(1) if version else "unknown"
        raise RuntimeError(f"ANTLR {pins[0]} is required; found {found}. Run make install_antlr_cli")
    sys.stdout.write("Running Datamodel Code Generator\n")

    shutil.rmtree(GENERATED_ROOT, ignore_errors=True)
    GENERATED_ROOT.mkdir(parents=True)

    run([sys.executable, "scripts/datamodel_generation.py"])

    grammar_files = sorted(str(path) for path in ANTLR_GRAMMAR.glob("*.g4"))
    run(
        [
            antlr,
            "-Dlanguage=Python3",
            "-Xexact-output-dir",
            "-o",
            str(GENERATED_ROOT / "antlr"),
            *[str(Path(path).relative_to(ROOT)) for path in grammar_files],
        ]
    )
    for grammar in LIGA_GRAMMARS:
        output = GENERATED_ROOT / "antlr" / "liga" / grammar
        grammar_dir = (LIGA_GRAMMAR_ROOT / grammar).relative_to(ROOT)
        # DIDSL.g4 imports the DIDSLLex lexer grammar from the same directory
        run(
            [
                antlr,
                "-Dlanguage=Python3",
                "-visitor",
                "-no-listener",
                "-Xexact-output-dir",
                "-o",
                str(output),
                "-lib",
                str(grammar_dir),
                str(grammar_dir / "DIDSL.g4"),
            ]
        )
        (output / "__init__.py").touch()
    if not args.python_only:
        run(
            [
                antlr,
                "-Dlanguage=JavaScript",
                "-o",
                str(JS_GENERATED_ROOT),
                *grammar_files,
            ]
        )

    run(
        [
            "ruff",
            "check",
            "--isolated",
            "--no-respect-gitignore",
            "--fix",
            "--select",
            "F401,UP006,UP007,UP035,UP045",
            "--target-version",
            "py310",
            str(GENERATED_ROOT),
        ]
    )
    run([sys.executable, "scripts/check_generated_models.py", "--write"])


if __name__ == "__main__":
    main()
