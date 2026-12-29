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
Ranger evidence on an entity, and the patch that writes it. Pure functions.

What Liga-Ranger owns on an entity, and nothing else:
  custom property `rangerPolicies`  markdown list of the policies covering it (id, name, type, columns, items)
  custom property `rangerFindings`  governance findings (sensitive columns without masking, no policy at all)
  tags `Ranger.Masked` (columns with a masking policy) and `Ranger.RowFiltered` (tables with a row filter)
Descriptions, owners and every other tag are left as they are. An entity no policy covers any more
loses what an earlier run wrote.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any

from metadata.generated.schema.api.classification.createClassification import CreateClassificationRequest
from metadata.generated.schema.api.classification.createTag import CreateTagRequest
from metadata.generated.schema.entity.data.container import Container
from metadata.generated.schema.entity.data.table import Table
from metadata.generated.schema.type.basic import EntityExtension, EntityName, FullyQualifiedEntityName, Markdown
from metadata.generated.schema.type.tagLabel import LabelType, State, TagFQN, TagLabel, TagSource
from metadata.ingestion.models.custom_properties import CustomPropertyDataTypes
from metadata.ingestion.models.ometa_classification import OMetaTagAndClassification
from metadata.ingestion.models.patch_request import PatchRequest
from metadata.ingestion.ometa.utils import model_str

if TYPE_CHECKING:
    from metadata.ingestion.source.metadata.ligaranger.client import RangerPolicy
    from metadata.ingestion.source.metadata.ligaranger.matching import CatalogEntity

RANGER_POLICIES = "rangerPolicies"
RANGER_FINDINGS = "rangerFindings"
CLASSIFICATION = "Ranger"
MASKED, ROW_FILTERED = "Masked", "RowFiltered"
RANGER_TAG_PREFIX = f"{CLASSIFICATION}."
MASKING, ROW_FILTER = "masking", "row filter"

RANGER_PROPERTIES = (
    (
        RANGER_POLICIES,
        CustomPropertyDataTypes.MARKDOWN,
        (Table, Container),
        "Apache Ranger policies covering this entity, as read by Liga-Ranger (read-only; Ranger stays the source).",
    ),
    (
        RANGER_FINDINGS,
        CustomPropertyDataTypes.MARKDOWN,
        (Table, Container),
        "Governance findings of Liga-Ranger: sensitive columns without a masking policy, or no Ranger policy at all.",
    ),
)

TAG_DESCRIPTIONS = {
    MASKED: "A Ranger masking policy masks this column.",
    ROW_FILTERED: "A Ranger row-filter policy filters the rows of this table.",
}


def classification_requests() -> list[OMetaTagAndClassification]:
    return [
        OMetaTagAndClassification(
            fqn=None,
            classification_request=CreateClassificationRequest(
                name=EntityName(CLASSIFICATION),
                description=Markdown("Access controls Apache Ranger applies, as read by Liga-Ranger."),
            ),
            tag_request=CreateTagRequest(
                classification=FullyQualifiedEntityName(CLASSIFICATION),
                name=EntityName(tag),
                description=Markdown(description),
            ),
        )
        for tag, description in TAG_DESCRIPTIONS.items()
    ]


def ranger_label(tag: str) -> TagLabel:
    return TagLabel(
        tagFQN=TagFQN(f"{CLASSIFICATION}.{tag}"),
        source=TagSource.Classification,
        labelType=LabelType.Automated,
        state=State.Confirmed,
    )


@dataclass
class Coverage:
    policy: RangerPolicy
    columns: list[str] | None  # None: the whole entity


@dataclass
class Evidence:
    entity: CatalogEntity
    coverage: list[Coverage] = field(default_factory=list)

    def add(self, policy: RangerPolicy, columns: list[str] | None) -> None:
        self.coverage.append(Coverage(policy, columns))

    @property
    def masked_columns(self) -> set[str]:
        masked: set[str] = set()
        for c in self.coverage:
            if c.policy.policy_type == MASKING:
                masked.update(self.entity.columns if c.columns is None else c.columns)
        return masked

    @property
    def row_filtered(self) -> bool:
        return any(c.policy.policy_type == ROW_FILTER for c in self.coverage)

    def findings(self) -> list[str]:
        found = []
        unmasked = sorted(set(self.entity.sensitive_columns) - self.masked_columns)
        if unmasked:
            found.append(f"Sensitive columns without a Ranger masking policy: {', '.join(unmasked)}")
        if not self.coverage:
            found.append(f"No Ranger {self.entity.service_type} policy covers this {self.entity.kind}.")
        return found


def render_policies(evidence: Evidence) -> str | None:
    lines = []
    for c in sorted(evidence.coverage, key=lambda c: c.policy.id):
        policy = c.policy
        scope = "all columns" if c.columns is None else (", ".join(c.columns) or "no column")
        zone = f", zone {policy.zone}" if policy.zone else ""
        lines.append(f"- **{policy.id} {policy.name}** ({policy.policy_type}, `{policy.service}`, {scope}{zone})")
        lines += [f"  - {item.kind}: {item.grantees} → {item.effect}" for item in policy.items]
    return "\n".join(lines) or None


def _ranger_free(tags: list[TagLabel] | None) -> list[TagLabel]:
    return [t for t in tags or [] if not model_str(t.tagFQN).startswith(RANGER_TAG_PREFIX)]


def _with(tags: list[TagLabel] | None, tag: str | None) -> list[TagLabel]:
    return _ranger_free(tags) + ([ranger_label(tag)] if tag else [])


def _tag_set(tags: list[TagLabel] | None) -> set[str]:
    return {model_str(t.tagFQN) for t in tags or []}


def desired(evidence: Evidence, governance: bool) -> tuple[dict[str, Any], list[TagLabel], list[Any] | None]:
    """The extension, entity tags and (tables) columns the entity should have."""
    entity = evidence.entity.entity
    extension = dict(entity.extension.root) if entity.extension else {}
    extension.pop(RANGER_POLICIES, None)
    extension.pop(RANGER_FINDINGS, None)
    policies = render_policies(evidence)
    findings = evidence.findings() if governance else []
    if policies:
        extension[RANGER_POLICIES] = policies
    if findings:
        extension[RANGER_FINDINGS] = "\n".join(f"- {f}" for f in findings)
    tags = _with(entity.tags, ROW_FILTERED if evidence.row_filtered else None)
    columns = None
    if evidence.entity.kind == "table":
        masked = evidence.masked_columns
        columns = [
            c.model_copy(update={"tags": _with(c.tags, MASKED if model_str(c.name) in masked else None) or None})
            for c in entity.columns or []
        ]
    return extension, tags, columns


def patch_for(evidence: Evidence, governance: bool) -> PatchRequest | None:
    """The patch that brings the entity to its Ranger state; None when it is already there."""
    entity = evidence.entity.entity
    extension, tags, columns = desired(evidence, governance)
    current = dict(entity.extension.root) if entity.extension else {}
    changed = extension != current or _tag_set(tags) != _tag_set(entity.tags)
    if columns is not None:
        changed = changed or any(
            _tag_set(new.tags) != _tag_set(old.tags) for new, old in zip(columns, entity.columns or [], strict=True)
        )
    if not changed:
        return None
    update: dict[str, Any] = {"extension": EntityExtension(extension), "tags": tags or None}
    if columns is not None:
        update["columns"] = columns
    return PatchRequest(original_entity=entity, new_entity=entity.model_copy(update=update), override_metadata=True)
