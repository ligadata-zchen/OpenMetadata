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
#  Copied from ligameta-poc/tests/bsllineage/test_parse.py by scripts/liga/sync_from_poc.py; edit the POC and re-sync.
"""Parser-level behaviour: the grammar copies, error reporting and includes."""
import os
import subprocess
import sys

import pytest

from .conftest import CORPUS, ROOT, VALID_CORPUS
from metadata.ingestion.source.pipeline.ligabsl.engine.parse import parse_file, parse_text


@pytest.mark.parametrize("name", VALID_CORPUS)
def test_valid_corpus_parses_without_errors(name):
    result = parse_file(os.path.join(CORPUS, *name.split("/")))
    assert result.errors == [], "\n".join(
        f"{d.location.file}:{d.location.line}: {d.message}" for d in result.errors)
    assert result.tree is not None


def test_aspirational_files_are_rejected():
    """Design sketches must not silently look valid."""
    for name in ("demo.dims.dsl", "demo.entitity.subscriber.dsl", "demo.eventsl.dsl"):
        result = parse_file(os.path.join(CORPUS, name))
        assert result.errors, f"expected {name} to fail parsing"


def test_trailing_garbage_is_reported():
    text = """
package base is com.example
define schema S as
  a: String
end
this is not dsl at all
"""
    result = parse_text(text, "garbage.dsl")
    assert result.errors


def test_input_the_parser_stops_early_on_is_reported():
    """didslStart has no EOF: ANTLR stops at the first construct it cannot parse
    and still reports success, so unconsumed input is checked by hand.
    demo.dims.dsl is exactly that case - it stops on line 1."""
    result = parse_file(os.path.join(CORPUS, "demo.dims.dsl"))
    assert any("unparsed input" in d.message for d in result.errors), result.errors


def test_syntax_error_carries_file_and_line():
    result = parse_text("define schema S as\n  a: String\n", "broken.dsl")
    assert result.errors
    assert result.errors[0].location.file == "broken.dsl"
    assert result.errors[0].location.line >= 1


def test_include_splices_the_other_file(tmp_path):
    (tmp_path / "included.dsl").write_text(
        "define schema Included as\n  a: String\nend\n", encoding="utf-8")
    main = tmp_path / "main.dsl"
    main.write_text(
        'package base is com.example\n'
        'Data Integration Package Demo as\n'
        '  include "included.dsl"\n'
        'end\n', encoding="utf-8")

    result = parse_file(str(main))
    assert result.errors == [], result.errors
    assert result.included_files and result.included_files[0].endswith("included.dsl")


def test_included_tokens_keep_their_own_filename(tmp_path):
    (tmp_path / "inc.dsl").write_text(
        "define schema Inc as\n  a: String\nend\n", encoding="utf-8")
    main = tmp_path / "main.dsl"
    main.write_text(
        'package base is com.example\n'
        'Data Integration Package Demo as\n'
        '  include "inc.dsl"\n'
        '  define schema Main as\n    b: NotAType[[\n  end\n'
        'end\n', encoding="utf-8")

    result = parse_file(str(main))
    # the error is in main.dsl, not in the included file
    assert all(d.location.file.endswith("main.dsl") for d in result.errors), result.errors


def test_generated_grammar_matches_upstream():
    """Fails when Compiler/src/main/antlr4 changed without regenerating here."""
    proc = subprocess.run(
        [sys.executable, os.path.join(ROOT, "scripts", "gen_parser.py"), "--check"],
        capture_output=True, text=True)
    assert proc.returncode == 0, proc.stdout + proc.stderr
