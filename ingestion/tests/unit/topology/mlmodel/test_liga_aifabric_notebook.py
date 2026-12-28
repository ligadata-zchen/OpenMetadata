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
"""AI Fabric notebook helper: the references and context tags Liga-MLflow reads back from runs."""

import pytest

from metadata.ingestion.source.liga_aifabric.datasets import refs_from_run
from metadata.ingestion.source.liga_aifabric.notebook import aifabric_lineage as al


class TestNotebookHelper:
    def test_short_references_are_normalized(self):
        assert al.normalize(["flare4.subscribers", "/data/x", "hbase:ns:events, om:svc.db.s.t"]) == [
            "hive:flare4.subscribers",
            "hdfs:/data/x",
            "hbase:ns:events",
            "om:svc.db.s.t",
        ]

    def test_an_unknown_reference_is_refused(self):
        with pytest.raises(ValueError, match="aifabric reference"):
            al.normalize("just-a-name")

    def test_the_server_environment_becomes_run_tags(self, monkeypatch):
        monkeypatch.setenv("JUPYTER_IMAGE_SPEC", "ligadatainc/dismain:datasciencel4")
        monkeypatch.setenv("JUPYTERHUB_USER", "alice")
        monkeypatch.setenv("JUPYTERHUB_SERVER_NAME", "")

        assert al.context_tags() == {
            "aifabric.image": "ligadatainc/dismain:datasciencel4",
            "aifabric.user": "alice",
            "aifabric.server": "(default)",
        }

    def test_tags_written_by_the_helper_are_read_back_as_data_references(self):
        tags = {al.TAG_IN: ",".join(al.normalize("flare4.subscribers")), al.TAG_OUT: "hive:flare4.scores"}

        inputs, outputs = refs_from_run({"tags": tags})

        assert [(r.kind, r.name) for r in inputs] == [("hive", "flare4.subscribers")]
        assert [(r.kind, r.name) for r in outputs] == [("hive", "flare4.scores")]
