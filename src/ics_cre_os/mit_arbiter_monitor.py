from __future__ import annotations

from collections.abc import Callable
from datetime import UTC, datetime

from .mit_arbiter_models import (
    MitArbiterBundle,
    MitArbiterChangeReport,
    MitArbiterRecordChange,
)


def _protocol_checks(
    previous: dict | None,
    current: dict | None,
    _change_type: str,
) -> list[str]:
    protocol_types = {
        item.get("protocol_type")
        for item in (previous, current)
        if item and item.get("protocol_type")
    }
    return [f"protocol_{protocol_type}" for protocol_type in sorted(protocol_types)]


def _authority_node_checks(
    previous: dict | None,
    current: dict | None,
    change_type: str,
) -> list[str]:
    record = current or previous or {}
    kind = record.get("kind")
    if change_type != "modified":
        checks = {
            "agent": ["authority_agent_owner", "authority_revocation"],
            "tool": ["authority_tool_registry", "authority_revocation"],
            "human": ["authority_human_approval"],
            "organisation": ["authority_human_approval"],
        }.get(kind, [])
        return checks
    changed = {
        field
        for field in (previous or {}).keys() | (current or {}).keys()
        if (previous or {}).get(field) != (current or {}).get(field)
    }
    checks: list[str] = []
    if kind == "agent":
        if changed & {"kind", "name", "owner", "model_version"}:
            checks.append("authority_agent_owner")
        if "tool_ids" in changed:
            checks.append("authority_tool_registry")
        if changed & {"max_delegation_depth", "can_redelegate"}:
            checks.append("authority_delegation_depth")
        if "approval_roles" in changed:
            checks.append("authority_human_approval")
    elif kind == "tool":
        if changed & {"kind", "name", "owner"}:
            checks.append("authority_tool_registry")
    elif kind in {"human", "organisation"} and changed & {
        "kind",
        "name",
        "owner",
        "approval_roles",
    }:
        checks.append("authority_human_approval")
    if "revocation_authorities" in changed:
        checks.append("authority_revocation")
    return checks


def _authority_edge_checks(
    previous: dict | None,
    current: dict | None,
    change_type: str,
) -> list[str]:
    if change_type != "modified":
        return ["authority_edge_integrity"]
    changed = {
        field
        for field in (previous or {}).keys() | (current or {}).keys()
        if (previous or {}).get(field) != (current or {}).get(field)
    }
    checks: list[str] = []
    if changed & {"requires_approval", "approval_roles"}:
        checks.append("authority_human_approval")
    if "revocation_authorities" in changed:
        checks.append("authority_revocation")
    if changed & {"source", "target", "action"}:
        checks.extend(["authority_edge_integrity", "authority_delegation_cycle"])
    if "target" in changed:
        checks.append("authority_tool_registry")
    return list(dict.fromkeys(checks)) or ["authority_edge_integrity"]


def compare_mit_arbiter_bundles(
    previous: MitArbiterBundle,
    current: MitArbiterBundle,
) -> MitArbiterChangeReport:
    if previous.system_id != current.system_id:
        raise ValueError(
            "MIT-Arbiter Monitor requires bundles from the same system_id."
        )
    changes: list[MitArbiterRecordChange] = []
    if previous.bundle_version != current.bundle_version:
        changes.append(
            MitArbiterRecordChange(
                category="bundle",
                change_type="modified",
                record_id=current.system_id,
                summary=(
                    f"Bundle version changed from {previous.bundle_version} "
                    f"to {current.bundle_version}."
                ),
                materiality="low",
                affected_checks=[],
            )
        )
    if previous.authority_graph.version != current.authority_graph.version:
        changes.append(
            MitArbiterRecordChange(
                category="authority",
                change_type="modified",
                record_id=current.system_id,
                summary=(
                    "Authority graph version changed from "
                    f"{previous.authority_graph.version} to "
                    f"{current.authority_graph.version}."
                ),
                materiality="high",
                affected_checks=[
                    "authority_edge_integrity",
                    "authority_delegation_depth",
                ],
            )
        )
    if (
        previous.authority_graph.approved_by != current.authority_graph.approved_by
        or previous.authority_graph.approved_at != current.authority_graph.approved_at
    ):
        changes.append(
            MitArbiterRecordChange(
                category="authority",
                change_type="modified",
                record_id=current.system_id,
                summary="Authority graph approval metadata changed.",
                materiality="high",
                affected_checks=["authority_human_approval"],
            )
        )
    if previous.protocol_registry.version != current.protocol_registry.version:
        changes.append(
            MitArbiterRecordChange(
                category="protocol",
                change_type="modified",
                record_id=current.system_id,
                summary=(
                    "Protocol registry version changed from "
                    f"{previous.protocol_registry.version} to "
                    f"{current.protocol_registry.version}."
                ),
                materiality="high",
                affected_checks=[
                    f"protocol_{item.protocol_type}"
                    for item in current.protocol_registry.protocols
                ],
            )
        )

    def compare_records(
        category: str,
        previous_records: list,
        current_records: list,
        id_attr: str,
        *,
        materiality: str,
        affected_checks: list[str],
        field_checks: dict[str, list[str]] | None = None,
        record_checks: (
            Callable[[dict | None, dict | None, str], list[str]] | None
        ) = None,
    ) -> None:
        previous_map = {
            getattr(item, id_attr): item.model_dump(mode="json")
            for item in previous_records
        }
        current_map = {
            getattr(item, id_attr): item.model_dump(mode="json")
            for item in current_records
        }
        for record_id in sorted(previous_map.keys() | current_map.keys()):
            previous_record = previous_map.get(record_id)
            current_record = current_map.get(record_id)
            base_checks = list(affected_checks)
            if record_checks:
                change_type = (
                    "added"
                    if previous_record is None
                    else "removed"
                    if current_record is None
                    else "modified"
                )
                for check in record_checks(
                    previous_record,
                    current_record,
                    change_type,
                ):
                    if check not in base_checks:
                        base_checks.append(check)
            if record_id not in previous_map:
                changes.append(
                    MitArbiterRecordChange(
                        category=category,
                        change_type="added",
                        record_id=record_id,
                        summary="Record added.",
                        materiality=materiality,
                        affected_checks=base_checks,
                    )
                )
            elif record_id not in current_map:
                changes.append(
                    MitArbiterRecordChange(
                        category=category,
                        change_type="removed",
                        record_id=record_id,
                        summary="Record removed.",
                        materiality=materiality,
                        affected_checks=base_checks,
                    )
                )
            elif previous_map[record_id] != current_map[record_id]:
                dynamic_checks = list(base_checks)
                if field_checks:
                    previous_record = previous_map[record_id]
                    current_record = current_map[record_id]
                    changed_fields = {
                        field
                        for field in previous_record.keys() | current_record.keys()
                        if previous_record.get(field) != current_record.get(field)
                    }
                    for field in changed_fields:
                        for check in field_checks.get(field, []):
                            if check not in dynamic_checks:
                                dynamic_checks.append(check)
                changes.append(
                    MitArbiterRecordChange(
                        category=category,
                        change_type="modified",
                        record_id=record_id,
                        summary="Record content changed.",
                        materiality=materiality,
                        affected_checks=dynamic_checks,
                    )
                )

    compare_records(
        "authority",
        previous.authority_graph.nodes,
        current.authority_graph.nodes,
        "id",
        materiality="high",
        affected_checks=[],
        field_checks={
            "tool_ids": ["authority_tool_registry"],
            "approval_roles": ["authority_human_approval"],
            "revocation_authorities": ["authority_revocation"],
            "max_delegation_depth": ["authority_delegation_depth"],
            "can_redelegate": ["authority_delegation_depth"],
        },
        record_checks=_authority_node_checks,
    )
    compare_records(
        "authority",
        previous.authority_graph.edges,
        current.authority_graph.edges,
        "id",
        materiality="high",
        affected_checks=[],
        field_checks={
            "requires_approval": ["authority_human_approval"],
            "approval_roles": ["authority_human_approval"],
            "revocation_authorities": ["authority_revocation"],
            "source": ["authority_edge_integrity", "authority_delegation_cycle"],
            "target": ["authority_edge_integrity", "authority_tool_registry"],
            "action": ["authority_edge_integrity"],
        },
        record_checks=_authority_edge_checks,
    )
    compare_records(
        "protocol",
        previous.protocol_registry.protocols,
        current.protocol_registry.protocols,
        "id",
        materiality="high",
        affected_checks=[],
        record_checks=_protocol_checks,
    )
    compare_records(
        "handoff",
        previous.handoffs,
        current.handoffs,
        "id",
        materiality="medium",
        affected_checks=[
            "handoff_source_integrity",
            "handoff_stale_context",
            "handoff_unverified_claims",
            "handoff_acknowledgement",
            "handoff_responsibility",
            "handoff_cycle_control",
        ],
    )
    compare_records(
        "responsibility",
        previous.responsibility_chains,
        current.responsibility_chains,
        "id",
        materiality="medium",
        affected_checks=[
            "responsibility_attribution",
            "responsibility_human_control",
            "responsibility_dissent",
            "responsibility_uncertainty",
            "responsibility_third_party",
            "responsibility_exception_ownership",
        ],
    )
    compare_records(
        "control_event",
        previous.control_events,
        current.control_events,
        "id",
        materiality="high",
        affected_checks=[
            "control_stop_agent",
            "control_revoke_credentials",
            "control_pause_graph",
            "control_rollback_graph",
            "control_manual_switch",
            "control_event_authority",
            "control_event_integrity",
        ],
    )
    compare_records(
        "adapter",
        previous.adapters,
        current.adapters,
        "adapter_id",
        materiality="high",
        affected_checks=[
            "adapter_mcp_profile",
            "adapter_a2a_profile",
            "adapter_cross_vendor_boundary",
        ],
    )
    compare_records(
        "pressure_test",
        previous.pressure_tests,
        current.pressure_tests,
        "id",
        materiality="medium",
        affected_checks=["pressure_test_results"],
    )
    compare_records(
        "collusion_signal",
        previous.collusion_signals,
        current.collusion_signals,
        "id",
        materiality="medium",
        affected_checks=["collusion_risk_signals"],
    )
    return MitArbiterChangeReport(
        generated_at=datetime.now(UTC),
        system_id=current.system_id,
        previous_bundle_version=previous.bundle_version,
        current_bundle_version=current.bundle_version,
        change_count=len(changes),
        high_materiality_count=sum(item.materiality == "high" for item in changes),
        changes=changes,
        disclaimer=(
            "This report identifies record differences. It does not determine "
            "whether a change was approved or operationally effective."
        ),
    )
