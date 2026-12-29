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
"""Liga-Ranger against a fake Ranger Admin and real OpenMetadata entity models: matching, evidence, patches."""

import json
import uuid
from types import SimpleNamespace
from unittest.mock import patch

import pytest

from metadata.generated.schema.entity.data.container import Container
from metadata.generated.schema.entity.data.table import Column, DataType, Table
from metadata.generated.schema.entity.services.connections.metadata.ligaRangerConnection import LigaRangerConnection
from metadata.generated.schema.type.customProperty import PropertyType
from metadata.generated.schema.type.entityReference import EntityReference
from metadata.generated.schema.type.tagLabel import LabelType, State, TagLabel, TagSource
from metadata.ingestion.models.ometa_classification import OMetaTagAndClassification
from metadata.ingestion.models.patch_request import PatchRequest
from metadata.ingestion.ometa.utils import model_str
from metadata.ingestion.source.liga_hadoop.kerberos import KerberosSettings
from metadata.ingestion.source.metadata.ligaranger import connection as ranger_connection
from metadata.ingestion.source.metadata.ligaranger.client import RangerClient, RangerError, policy_from
from metadata.ingestion.source.metadata.ligaranger.connection import RangerAccess
from metadata.ingestion.source.metadata.ligaranger.evidence import Evidence, patch_for
from metadata.ingestion.source.metadata.ligaranger.matching import (
    HBASE,
    HDFS,
    HIVE,
    container_entity,
    matches,
    table_entity,
)
from metadata.ingestion.source.metadata.ligaranger.metadata import LigaRangerSource

RANGER = "http://ranger.test:6080"


def tag(fqn):
    return TagLabel(tagFQN=fqn, source=TagSource.Classification, labelType=LabelType.Manual, state=State.Confirmed)


def hive_table(schema, name, columns, tags=None, extension=None, service="cato_hive"):
    return Table(
        id=uuid.uuid4(),
        name=name,
        fullyQualifiedName=f"{service}.default.{schema}.{name}",
        columns=columns,
        databaseSchema=EntityReference(id=uuid.uuid4(), type="databaseSchema", name=schema),
        tags=tags,
        extension=extension,
    )


def subscribers():
    return hive_table(
        "crm",
        "subscribers",
        [
            Column(name="msisdn", dataType=DataType.STRING, tags=[tag("PII.Sensitive")]),
            Column(name="name", dataType=DataType.STRING, tags=[tag("PII.Sensitive")]),
            Column(name="plan", dataType=DataType.STRING),
        ],
        tags=[tag("Tier.Tier1")],
    )


def cdr():
    return hive_table("billing", "cdr", [Column(name="duration", dataType=DataType.INT)])


def hbase_table():
    return Table(
        id=uuid.uuid4(),
        name="events",
        fullyQualifiedName="ldp_hbase.hbase.telco.events",
        columns=[Column(name="rowkey", dataType=DataType.BINARY), Column(name="profile", dataType=DataType.MAP)],
        databaseSchema=EntityReference(id=uuid.uuid4(), type="databaseSchema", name="telco"),
    )


def hdfs_container(path):
    return Container(
        id=uuid.uuid4(),
        name=path.rsplit("/", 1)[-1],
        fullyQualifiedName=f"ldp_hdfs.{path.strip('/').replace('/', '.')}",
        service=EntityReference(id=uuid.uuid4(), type="storageService"),
        prefix=path,
    )


def raw_policy(pid, service, resources, policy_type=0, **items):
    return {
        "id": pid,
        "name": f"p{pid}",
        "service": service,
        "policyType": policy_type,
        "isEnabled": True,
        "resources": {k: {"values": v[0], "isExcludes": v[1], "isRecursive": v[2]} for k, v in resources.items()},
        **items,
    }


GRANT = {"policyItems": [{"groups": ["analysts"], "accesses": [{"type": "select", "isAllowed": True}]}]}
POLICIES = {
    "cm_hive": [
        raw_policy(
            1,
            "cm_hive",
            {"database": (["crm"], False, False), "table": (["*"], False, False), "column": (["*"], False, False)},
            **GRANT,
        ),
        raw_policy(
            2,
            "cm_hive",
            {
                "database": (["crm"], False, False),
                "table": (["subscribers"], False, False),
                "column": (["msisdn"], False, False),
            },
            policy_type=1,
            dataMaskPolicyItems=[{"groups": ["analysts"], "dataMaskInfo": {"dataMaskType": "MASK_SHOW_LAST_4"}}],
        ),
        raw_policy(
            3,
            "cm_hive",
            {"database": (["crm"], False, False), "table": (["subscribers"], False, False)},
            policy_type=2,
            rowFilterPolicyItems=[{"groups": ["regional"], "rowFilterInfo": {"filterExpr": "region = 'LAG'"}}],
        ),
        raw_policy(4, "cm_hive", {"url": (["hdfs://ldpns/tmp"], False, False)}, **GRANT),
    ],
    "cm_hdfs": [raw_policy(5, "cm_hdfs", {"path": (["/user/ldprod"], False, True)}, **GRANT)],
    "cm_hbase": [
        raw_policy(
            6, "cm_hbase", {"table": (["telco:*"], False, False), "column-family": (["profile"], False, False)}, **GRANT
        )
    ],
    "cm_kafka": [raw_policy(7, "cm_kafka", {"topic": (["*"], False, False)}, **GRANT)],
}
SERVICES = [
    {"name": "cm_hive", "type": "hive", "isEnabled": True},
    {"name": "cm_hdfs", "type": "hdfs", "isEnabled": True},
    {"name": "cm_hbase", "type": "hbase", "isEnabled": True},
    {"name": "cm_kafka", "type": "kafka", "isEnabled": True},
]


class FakeResponse:
    def __init__(self, status=200, body=None):
        self.status_code = status
        self.ok = status < 400
        self._body = body

    def json(self):
        return json.loads(json.dumps(self._body))


class FakeRanger:
    def __init__(self, denied=False):
        self.denied = denied
        self.verify = None
        self.calls = []

    def get(self, url, params=None, auth=None, headers=None, timeout=None):
        self.calls.append((url, params))
        if self.denied:
            return FakeResponse(403, {"msgDesc": "Forbidden"})
        if url.endswith("/service"):
            return FakeResponse(body=SERVICES)
        return FakeResponse(body=POLICIES[params["serviceName"]])


def policy(pid):
    return policy_from(next(p for ps in POLICIES.values() for p in ps if p["id"] == pid))


class TestClient:
    def test_policies_are_flattened_with_their_items(self):
        client = RangerClient(RANGER, session=FakeRanger())
        (masking,) = [p for p in client.policies("cm_hive") if p.id == 2]

        assert masking.policy_type == "masking"
        assert masking.resources["column"].values == ("msisdn",)
        assert (masking.items[0].kind, masking.items[0].effect, masking.items[0].grantees) == (
            "mask",
            "MASK_SHOW_LAST_4",
            "group analysts",
        )

    def test_a_denied_login_names_the_auditor_role(self):
        with pytest.raises(RangerError, match="Auditor role"):
            RangerClient(RANGER, session=FakeRanger(denied=True)).services()


class TestMatching:
    def test_hive_globs_match_tables_and_columns(self):
        entities = [table_entity(subscribers(), HIVE), table_entity(cdr(), HIVE)]

        assert [(m.entity.names, m.columns) for m in matches(policy(1), HIVE, entities)] == [
            (("crm", "subscribers"), None)
        ]
        assert [m.columns for m in matches(policy(2), HIVE, entities)] == [["msisdn"]]

    def test_an_excluded_database_inverts_the_match(self):
        excluded = policy_from(
            raw_policy(9, "cm_hive", {"database": (["crm"], True, False), "table": (["*"], False, False)})
        )

        assert [
            m.entity.names
            for m in matches(excluded, HIVE, [table_entity(subscribers(), HIVE), table_entity(cdr(), HIVE)])
        ] == [("billing", "cdr")]

    def test_url_policies_match_no_table(self):
        assert matches(policy(4), HIVE, [table_entity(subscribers(), HIVE)]) == []

    def test_recursive_hdfs_paths_cover_the_folders_below(self):
        inside, outside = (
            container_entity(hdfs_container("/user/ldprod/cdr")),
            container_entity(hdfs_container("/data/x")),
        )

        assert [m.entity.names for m in matches(policy(5), HDFS, [inside, outside])] == [("/user/ldprod/cdr",)]
        flat = policy_from(raw_policy(8, "cm_hdfs", {"path": (["/user/ldprod"], False, False)}))
        assert matches(flat, HDFS, [inside]) == []

    def test_hbase_tables_match_by_namespace_and_column_family(self):
        (match,) = matches(policy(6), HBASE, [table_entity(hbase_table(), HBASE)])

        assert match.columns == ["profile"]


def evidence_of(entity, *pids, service_type=HIVE):
    catalog = table_entity(entity, service_type) if isinstance(entity, Table) else container_entity(entity)
    found = Evidence(catalog)
    for pid in pids:
        for match in matches(policy(pid), service_type, [catalog]):
            found.add(match.policy if hasattr(match, "policy") else policy(pid), match.columns)
    return found


def tags_of(entity):
    return sorted(model_str(t.tagFQN) for t in entity.tags or [])


class TestEvidence:
    def test_masked_columns_and_row_filters_become_ranger_tags_next_to_existing_ones(self):
        request = patch_for(evidence_of(subscribers(), 1, 2, 3), governance=True)
        new = request.new_entity
        columns = {model_str(c.name): tags_of(c) for c in new.columns}

        assert tags_of(new) == ["Ranger.RowFiltered", "Tier.Tier1"]
        assert columns == {"msisdn": ["PII.Sensitive", "Ranger.Masked"], "name": ["PII.Sensitive"], "plan": []}

    def test_policies_and_findings_are_written_as_custom_properties(self):
        extension = patch_for(evidence_of(subscribers(), 1, 2, 3), governance=True).new_entity.extension.root

        assert "**2 p2** (masking, `cm_hive`, msisdn)" in extension["rangerPolicies"]
        assert "group regional → region = 'LAG'" in extension["rangerPolicies"]
        assert extension["rangerFindings"] == "- Sensitive columns without a Ranger masking policy: name"

    def test_an_entity_no_policy_covers_is_reported(self):
        extension = patch_for(evidence_of(cdr()), governance=True).new_entity.extension.root

        assert extension == {"rangerFindings": "- No Ranger hive policy covers this table."}
        assert patch_for(evidence_of(cdr()), governance=False) is None

    def test_a_second_run_changes_nothing(self):
        first = patch_for(evidence_of(subscribers(), 1, 2, 3), governance=True)

        assert patch_for(evidence_of(first.new_entity, 1, 2, 3), governance=True) is None

    def test_what_an_earlier_run_wrote_is_removed_when_the_policy_is_gone(self):
        covered = patch_for(evidence_of(subscribers(), 1, 2, 3), governance=False).new_entity
        uncovered = patch_for(evidence_of(covered, 1), governance=False).new_entity

        assert tags_of(uncovered) == ["Tier.Tier1"]
        assert all("Ranger.Masked" not in tags_of(c) for c in uncovered.columns)
        assert "rangerFindings" not in uncovered.extension.root


class FakeOpenMetadata:
    config = None

    def __init__(self):
        self.tables = {"cato_hive": [subscribers(), cdr()], "ldp_hbase": [hbase_table()]}
        self.containers = {"ldp_hdfs": [hdfs_container("/user/ldprod/cdr")]}

    def list_all_entities(self, entity, fields=None, params=None):
        store = self.tables if entity is Table else self.containers
        return iter(store.get(params["service"], []))

    def get_entity_custom_properties(self, entity_type):
        return []

    def create_or_update_custom_property(self, record):
        pass

    def get_property_type_ref(self, data_type):
        return PropertyType(EntityReference(id=uuid.uuid4(), type="type"))


def make_source(**overrides):
    values = {
        "type": "LigaRanger",
        "hostPort": RANGER,
        "kerberos": {"principal": "om_ingest@LDP.TEST"},
        "hiveServiceNames": ["cato_hive"],
        "hdfsServiceNames": ["ldp_hdfs"],
        "hbaseServiceNames": ["ldp_hbase"],
        **overrides,
    }
    workflow = {
        "type": "ligaranger",
        "serviceName": "ldp_ranger",
        "serviceConnection": {
            "config": LigaRangerConnection.model_validate(values).model_dump(mode="json", exclude_none=True)
        },
        "sourceConfig": {"config": {"type": "DatabaseMetadata"}},
    }
    access = RangerAccess(
        client=RangerClient(RANGER, session=FakeRanger()),
        ticket=SimpleNamespace(settings=KerberosSettings("om_ingest@LDP.TEST")),
    )
    with (
        patch("metadata.ingestion.source.metadata.ligaranger.metadata.LigaRangerSource.test_connection"),
        patch.object(ranger_connection, "connect", lambda c: access),
    ):
        source = LigaRangerSource.create(workflow, FakeOpenMetadata())
    source.prepare()
    return source


def patches_of(source):
    return {
        model_str(e.right.new_entity.fullyQualifiedName): e.right
        for evidence in source.get_evidence()
        for e in source.yield_entity_patch(evidence)
        if isinstance(e.right, PatchRequest)
    }


class TestSource:
    def test_every_mapped_entity_gets_its_ranger_state(self):
        patches = patches_of(make_source())

        assert sorted(patches) == [
            "cato_hive.default.billing.cdr",
            "cato_hive.default.crm.subscribers",
            "ldp_hbase.hbase.telco.events",
            "ldp_hdfs.user.ldprod.cdr",
        ]
        assert "cm_hdfs" in patches["ldp_hdfs.user.ldprod.cdr"].new_entity.extension.root["rangerPolicies"]
        assert "profile" in patches["ldp_hbase.hbase.telco.events"].new_entity.extension.root["rangerPolicies"]

    def test_the_ranger_tags_are_created_first_and_once(self):
        records = [e.right for e in make_source()._iter()]
        tags = [r for r in records if isinstance(r, OMetaTagAndClassification)]

        assert records[: len(tags)] == tags
        assert sorted(model_str(r.tag_request.name) for r in tags) == ["Masked", "RowFiltered"]

    def test_a_filtered_ranger_service_contributes_nothing(self):
        patches = patches_of(make_source(rangerServiceFilterPattern={"excludes": ["cm_hive"]}, governanceChecks=False))

        assert sorted(patches) == ["ldp_hbase.hbase.telco.events", "ldp_hdfs.user.ldprod.cdr"]


class TestConnection:
    def test_unmapped_and_missing_services_are_named(self):
        config = LigaRangerConnection.model_validate(
            {
                "type": "LigaRanger",
                "hostPort": RANGER,
                "kerberos": {"principal": "p"},
                "hiveServiceNames": ["cato_hive"],
            }
        )
        connection = ranger_connection.LigaRangerConnection.__new__(ranger_connection.LigaRangerConnection)
        connection.service_connection = config
        connection.metadata = SimpleNamespace(get_by_name=lambda entity, fqn: None)

        assert connection.describe_services() == "1 service(s) mapped; missing: cato_hive"
        connection.service_connection = config.model_copy(update={"hiveServiceNames": []})
        with pytest.raises(RangerError, match="No Hive, HDFS or HBase service mapped"):
            connection.describe_services()
