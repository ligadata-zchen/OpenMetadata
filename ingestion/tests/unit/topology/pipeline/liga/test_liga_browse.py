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
"""The LIGA_SOURCE_BROWSE automation the service form uses to pick what to ingest."""

import uuid
from pathlib import Path

from metadata.automations.execute_runner import run_workflow
from metadata.generated.schema.entity.automations.ligaSourceBrowseRequest import (
    LigaSourceBrowseRequest,
)
from metadata.generated.schema.entity.automations.workflow import (
    Workflow as AutomationWorkflow,
)
from metadata.generated.schema.entity.automations.workflow import WorkflowStatus, WorkflowType
from metadata.ingestion.source.pipeline.liga_common.browse import browse

RESOURCES = Path(__file__).resolve().parents[3] / "resources" / "liga"
PUBLISH = {"databaseServiceName": "db", "storageServiceName": "lz"}


def request(action, dsl_source, path="", connection_type="LigaBSL"):
    return LigaSourceBrowseRequest.model_validate(
        {
            "action": action,
            "connectionType": connection_type,
            "path": path,
            "connection": {"config": {"type": connection_type, "dslSource": dsl_source, "publish": PUBLISH}},
        }
    )


VOLUME = {"sourceType": "Volume", "rootPath": str(RESOURCES / "bsllineage")}


def test_a_folder_lists_bsl_modules_with_their_dsl_file_counts():
    response = browse(request("LIST_FOLDER", VOLUME, "bsls"))

    voice = next(item for item in response.items if item.name == "voice")
    assert response.error is None
    assert (voice.id, voice.kind.value, voice.dslFileCount) == ("bsls/voice", "folder", 6)


def test_a_module_folder_lists_its_dsl_files():
    response = browse(request("LIST_FOLDER", VOLUME, "bsls/wbs"))

    assert {item.kind.value for item in response.items} == {"file"}
    assert all(item.id.startswith("bsls/wbs/") for item in response.items)


def test_a_path_outside_the_root_is_an_error_not_a_listing():
    response = browse(request("LIST_FOLDER", VOLUME, "../../"))

    assert response.items == []
    assert "outside the Root Path" in response.error


def test_flare_actions_need_a_flare_source():
    response = browse(request("LIST_ENVIRONMENTS", VOLUME))

    assert "not available for a MountedVolume source" in response.error


def test_the_bsl_api_is_not_available_yet():
    response = browse(request("LIST_FOLDER", {"sourceType": "BslApi", "hostPort": "http://bsl"}))

    assert "not available yet" in response.error


class RecordingOpenMetadata:
    def __init__(self):
        self.responses = []

    def patch_automation_workflow_response(self, automation_workflow, result, workflow_status):
        self.responses.append((result, workflow_status))


def test_the_runner_dispatches_browse_requests_and_stores_the_response():
    import metadata.automations.liga_browse

    browse_request = request("LIST_FOLDER", VOLUME, "../../")
    workflow = AutomationWorkflow(
        id=uuid.uuid4(), name="browse", workflowType=WorkflowType.LIGA_SOURCE_BROWSE, request=browse_request
    )
    metadata = RecordingOpenMetadata()

    run_workflow(browse_request, workflow, metadata)

    ((result, status),) = metadata.responses
    assert status == WorkflowStatus.Failed
    assert "outside the Root Path" in result.error
