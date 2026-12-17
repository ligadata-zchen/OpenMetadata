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
"""
The engine copies, grammars, fixtures and golden plans match ligameta-poc. Runs only
where a POC checkout is available (LIGA_POC_ROOT); CI has none.
"""

import os
import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[6]
POC = os.environ.get("LIGA_POC_ROOT")


@pytest.mark.skipif(not POC, reason="set LIGA_POC_ROOT to a ligameta-poc checkout")
def test_copies_match_the_poc():
    result = subprocess.run(
        [sys.executable, "-I", str(REPO / "scripts/liga/sync_from_poc.py"), "--poc", POC, "--check"],
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 0, result.stderr
