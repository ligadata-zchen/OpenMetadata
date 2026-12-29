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
Run a Liga source browse for the Liga-DI and Liga-BSL service forms (Flare environments /
pipelines, mounted volume folders, BSLs), the Liga-HDFS form (HDFS folders, dataset preview) and the
"Discover from Ambari" button of the Liga-HDFS / Liga-HBase / Liga-Ranger forms.
"""

from metadata.automations.execute_runner import run_workflow
from metadata.generated.schema.entity.automations.ligaSourceBrowseRequest import (
    BrowseAction,
    LigaSourceBrowseRequest,
)
from metadata.generated.schema.entity.automations.workflow import (
    Workflow as AutomationWorkflow,
)
from metadata.generated.schema.entity.automations.workflow import WorkflowStatus
from metadata.generated.schema.entity.services.connections.database.ligaHBaseConnection import (
    LigaHBaseConnection,
)
from metadata.generated.schema.entity.services.connections.metadata.ligaRangerConnection import (
    LigaRangerConnection,
)
from metadata.generated.schema.entity.services.connections.storage.ligaHDFSConnection import (
    LigaHDFSConnection,
)
from metadata.ingestion.ometa.ometa_api import OpenMetadata
from metadata.ingestion.source.liga_hadoop.discover import discover
from metadata.ingestion.source.pipeline.liga_common.browse import browse
from metadata.ingestion.source.storage.ligahdfs.browse import browse as browse_hdfs

HADOOP_CONNECTIONS = (LigaHDFSConnection, LigaHBaseConnection, LigaRangerConnection)


@run_workflow.register
def _(
    request: LigaSourceBrowseRequest,
    automation_workflow: AutomationWorkflow,
    metadata: OpenMetadata,
):
    config = request.connection.config
    if request.action == BrowseAction.DISCOVER and isinstance(config, HADOOP_CONNECTIONS):
        response = discover(config)
    elif isinstance(config, LigaHDFSConnection):
        response = browse_hdfs(request)
    else:
        response = browse(request)
    status = WorkflowStatus.Failed if response.error else WorkflowStatus.Successful
    metadata.patch_automation_workflow_response(automation_workflow, response, status)
