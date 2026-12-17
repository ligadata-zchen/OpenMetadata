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
Run a Liga source browse (Flare environments / pipelines, mounted volume folders)
for the Liga-DI and Liga-BSL service forms.
"""

from metadata.automations.execute_runner import run_workflow
from metadata.generated.schema.entity.automations.ligaSourceBrowseRequest import (
    LigaSourceBrowseRequest,
)
from metadata.generated.schema.entity.automations.workflow import (
    Workflow as AutomationWorkflow,
)
from metadata.generated.schema.entity.automations.workflow import WorkflowStatus
from metadata.ingestion.ometa.ometa_api import OpenMetadata
from metadata.ingestion.source.pipeline.liga_common.browse import browse


@run_workflow.register
def _(
    request: LigaSourceBrowseRequest,
    automation_workflow: AutomationWorkflow,
    metadata: OpenMetadata,
):
    response = browse(request)
    status = WorkflowStatus.Failed if response.error else WorkflowStatus.Successful
    metadata.patch_automation_workflow_response(automation_workflow, response, status)
