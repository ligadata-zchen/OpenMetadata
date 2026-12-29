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
Liga-HBase source: one database (default `hbase`), a schema per HBase namespace, a table per HBase
table with the row key and its column families as columns, region count and size in the description,
and `locationId` (FNV-1a of `hdfs::<table folder>`, as Liga-HDFS keys a folder).
"""

from __future__ import annotations

import traceback
from typing import TYPE_CHECKING

from metadata.generated.schema.api.data.createTable import CreateTableRequest
from metadata.generated.schema.entity.data.databaseSchema import DatabaseSchema
from metadata.generated.schema.entity.data.table import Column, DataType, TableType
from metadata.generated.schema.entity.services.connections.database.ligaHBaseConnection import (
    LigaHBaseConnection,
)
from metadata.generated.schema.entity.services.ingestionPipelines.status import StackTraceError
from metadata.generated.schema.metadataIngestion.workflow import Source as WorkflowSource
from metadata.generated.schema.type.basic import EntityName, FullyQualifiedEntityName
from metadata.ingestion.api.models import Either
from metadata.ingestion.api.steps import InvalidSourceException
from metadata.ingestion.source.database.common_nosql_source import CommonNoSQLSource, TableNameAndType
from metadata.ingestion.source.database.ligahbase.layout import SYSTEM_NAMESPACE, HBaseTable
from metadata.ingestion.source.pipeline.liga_common.custom_properties import ensure_liga_properties
from metadata.ingestion.source.pipeline.liga_common.om_mapper import LIGA_SOURCE, LOCATION_ID, LOCATION_PATH
from metadata.ingestion.source.storage.ligahdfs.mapping import location_id
from metadata.utils import fqn
from metadata.utils.logger import ingestion_logger

if TYPE_CHECKING:
    from collections.abc import Iterable

    from metadata.ingestion.ometa.ometa_api import OpenMetadata
    from metadata.ingestion.source.database.ligahbase.connection import HBaseAccess

logger = ingestion_logger()

LABEL = "Liga-HBase"
ROW_KEY = "rowkey"
FAMILY_TYPE_DISPLAY = "map<qualifier,bytes>"


def table_columns(table: HBaseTable) -> list[Column]:
    """The row key, then one column per column family (qualifiers are not in the layout)."""
    return [
        Column(name=ROW_KEY, dataType=DataType.BINARY, description="HBase row key."),
        *(
            Column(
                name=family,
                dataType=DataType.MAP,
                dataTypeDisplay=FAMILY_TYPE_DISPLAY,
                description="HBase column family.",
            )
            for family in table.families
        ),
    ]


def table_description(table: HBaseTable) -> str:
    size = f", {table.summary.length} bytes in {table.summary.file_count} files" if table.summary else ""
    families = ", ".join(f"`{f}`" for f in table.families) or "none found (no region yet)"
    return (
        f"HBase table `{table.qualified_name}`: {table.regions} region(s){size}.\n\n"
        f"**Column families:** {families}\n\n**HDFS folder:** `{table.path}`"
    )


class LigaHBaseSource(CommonNoSQLSource):
    def __init__(self, config: WorkflowSource, metadata: OpenMetadata) -> None:
        super().__init__(config, metadata)
        self.access: HBaseAccess = self.connection_obj

    @classmethod
    def create(cls, config_dict: dict, metadata: OpenMetadata, pipeline_name: str | None = None):
        config: WorkflowSource = WorkflowSource.model_validate(config_dict)
        connection = config.serviceConnection.root.config  # pyright: ignore[reportOptionalMemberAccess]
        if not isinstance(connection, LigaHBaseConnection):
            raise InvalidSourceException(f"Expected LigaHBaseConnection, but got {connection}")
        return cls(config, metadata)

    @property
    def liga_source(self) -> str:
        return f"{LABEL}:{self.config.serviceName}"

    def prepare(self) -> None:
        for problem in ensure_liga_properties(self.metadata):
            logger.warning(f"{LABEL} custom property not registered: {problem}")

    def get_database_names(self) -> Iterable[str]:
        yield self.service_connection.databaseName or SYSTEM_NAMESPACE

    def get_schema_name_list(self) -> list[str]:
        include_system = self.service_connection.includeSystemNamespace is True
        return [ns for ns in self.access.layout.namespaces() if include_system or ns != SYSTEM_NAMESPACE]

    def query_table_names_and_types(self, schema_name: str) -> Iterable[TableNameAndType]:
        return [TableNameAndType(name=name, type_=TableType.Regular) for name in self.access.layout.tables(schema_name)]

    def yield_table(self, table_name_and_type: tuple[str, TableType]) -> Iterable[Either[CreateTableRequest]]:
        table_name, table_type = table_name_and_type
        context = self.context.get()
        try:
            table = self.access.layout.table(context.database_schema, table_name)
            schema_fqn = fqn.build(
                metadata=self.metadata,
                entity_type=DatabaseSchema,
                service_name=context.database_service,
                database_name=context.database,
                schema_name=context.database_schema,
            )
            request = CreateTableRequest(
                name=EntityName(table_name),
                displayName=table.qualified_name,
                tableType=table_type,
                description=table_description(table),
                columns=table_columns(table),
                databaseSchema=FullyQualifiedEntityName(schema_fqn),
                extension={
                    LOCATION_ID: location_id(table.path),
                    LOCATION_PATH: table.path,
                    LIGA_SOURCE: self.liga_source,
                },
            )
            yield Either(right=request)
            self.register_record(table_request=request)
        except Exception as exc:
            yield Either(
                left=StackTraceError(
                    name=table_name,
                    error=f"{LABEL}: table [{table_name}] not cataloged: {exc}",
                    stackTrace=traceback.format_exc(),
                )
            )
