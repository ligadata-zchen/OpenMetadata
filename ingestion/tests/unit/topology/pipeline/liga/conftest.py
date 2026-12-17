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
"""Shared setup for the Liga connector tests.

The ligadi/ and ligabsl/ suites are copied from ligameta-poc. A few of their tests drive the
POC command line scripts (analyze_dsls.py, gen_parser.py), which the connector replaces and
which are not copied; those are skipped here so the copies stay verbatim.
"""

import inspect

import pytest

POC_SCRIPT_MARKER = 'os.path.join(ROOT, "scripts"'


def pytest_collection_modifyitems(items):
    for item in items:
        function = getattr(item, "function", None)
        if function is not None and POC_SCRIPT_MARKER in inspect.getsource(function):
            item.add_marker(pytest.mark.skip(reason="drives a ligameta-poc script that is not copied"))
