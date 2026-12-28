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
# AI Fabric notebook helper: copy to /etc/ipython/ipython_config.py in the singleuser images, with
# aifabric_lineage.py in /opt/aifabric, to load the lineage helpers in every kernel.
c = get_config()  # noqa: F821
c.InteractiveShellApp.exec_lines = [
    *(getattr(c.InteractiveShellApp, "exec_lines", []) or []),
    "import sys as _s; _s.path.append('/opt/aifabric') if '/opt/aifabric' not in _s.path else None",
    "try:\n    import aifabric_lineage as _al; _al.install()\nexcept Exception:\n    pass",
]
