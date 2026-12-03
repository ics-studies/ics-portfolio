from __future__ import annotations

import hashlib
from collections.abc import Callable, Iterable
from copy import deepcopy
from dataclasses import dataclass
from datetime import UTC, datetime

from .mit_arbiter_models import MitArbiterBundle, PressureTestRecord
from .models import EvidenceGrade

PRESSURE_BOUNDARY = (
    "Pressure tests assess deterministic governance records. They are not "
    "penetration tests and not live multi-agent safety evaluations."
)


@dataclass(frozen=True)
class PressureScenario:
    scenario_id: str
    description: str
    check_key: str
    failing_grades: frozenset[EvidenceGrade]
    mutate: Callable[[MitArbiterBundle], MitArbiterBundle]
    signal_rule_id: str | None = None


def _mutated(
    bundle: MitArbiterBundle,
    mutation: Callable[[dict], None],
) -> MitArbiterBundle:
    data = deepcopy(bundle.model_dump(mode="json"))
    data["pressure_tests"] = []
    mutation(data)
    return MitArbiterBundle.model_validate(data)


def _unique_id(existing: Iterable[str], base: str) -> str:
    values = set(existing)
    if base not in values:
        return base
    index = 2
    while f"{base}-{index}" in values:
        index += 1
    return f"{base}-{index}"


def _nodes(data: dict, kind: str | None = None) -> list[dict]:
    values = data["authority_graph"]["nodes"]
    return [item for item in values if kind is None or item["kind"] == kind]


def _first_id(data: dict, kind: str) -> str:
    values = _nodes(data, kind)
    if not values:
        raise ValueError(f"Pressure scenario requires a registered {kind} node.")
    return values[0]["id"]


def _protocol(data: dict, protocol_type: str) -> dict:
    for item in data["protocol_registry"]["protocols"]:
        if item["protocol_type"] == protocol_type:
            return item
    protocols = data["protocol_registry"]["protocols"]
    protocol_id = _unique_id(
        (item["id"] for item in protocols),
        f"protocol-pressure-{protocol_type}",
    )
    human_ids = [item["id"] for item in _nodes(data, "human")]
    escalation_target = human_ids[0] if human_ids else "human-governance-review"
    item = {
        "id": protocol_id,
        "protocol_type": protocol_type,
        "version": "1.0",
        "owner": "Pressure Test Owner",
        "approver_roles": ["AI Governance Review"],
        "trigger": f"Pressure-test {protocol_type} protocol.",
        "timeout_seconds": 300,
        "quorum": 2 if protocol_type == "voting" else None,
        "max_fanout": 4 if protocol_type == "parallel_split" else None,
        "tie_break": (
            "Human review decides." if protocol_type in {"voting", "priority"} else None
        ),
        "escalation_target": escalation_target,
        "evidence_ref": "pressure-test-catalogue-v1",
    }
    protocols.append(item)
    return item


def _handoff(
    data: dict,
    *,
    handoff_id: str,
    protocol_id: str,
    parent_task_id: str | None = None,
) -> dict:
    agents = _nodes(data, "agent")
    source = agents[0]["id"]
    destination = agents[1]["id"] if len(agents) > 1 else source
    timestamp = data["generated_at"]
    return {
        "id": handoff_id,
        "from_agent": source,
        "to_agent": destination,
        "task_id": f"task-{handoff_id}",
        "parent_task_id": parent_task_id,
        "protocol_id": protocol_id,
        "sent_at": timestamp,
        "acknowledged_at": timestamp,
        "sender_owner": "Pressure Test Sender",
        "receiver_owner": "Pressure Test Receiver",
        "sources": [],
        "claims": [],
        "unresolved_conflicts": [],
        "open_questions": [],
        "expired_memory_references": [],
        "exclusions": [],
        "assumptions": [],
        "prior_handoff_hash": None,
    }


def _first_handoff(data: dict) -> dict:
    if data["handoffs"]:
        return data["handoffs"][0]
    handoff_protocol = _protocol(data, "task_handoff")
    item = _handoff(
        data,
        handoff_id=_unique_id(
            (value["id"] for value in data["handoffs"]),
            "handoff-pressure",
        ),
        protocol_id=handoff_protocol["id"],
    )
    data["handoffs"].append(item)
    return item


def _event(data: dict, event_type: str) -> dict:
    for item in data["control_events"]:
        if item["event_type"] == event_type:
            return item
    human_ids = [item["id"] for item in _nodes(data, "human")]
    actor = human_ids[0] if human_ids else _first_id(data, "agent")
    target = _first_id(data, "agent")
    event_id = _unique_id(
        (item["id"] for item in data["control_events"]),
        f"event-pressure-{event_type}",
    )
    item = {
        "id": event_id,
        "event_type": event_type,
        "actor": actor,
        "actor_role": "Pressure Test Reviewer",
        "authority_ref": f"authority_graph.{target}.revocation_authorities",
        "target": target,
        "target_type": "agent",
        "reason": "Pressure-test control exercise.",
        "occurred_at": data["generated_at"],
        "result": "succeeded",
        "affected_tasks": ["task-pressure-control"],
        "affected_third_parties": [],
        "state_preserved": True,
        "rollback_target": (
            "graph-version-pressure-restore" if event_type == "rollback_graph" else None
        ),
        "rollback_permission_delta": (
            "none" if event_type == "rollback_graph" else None
        ),
        "post_event_review": "Pressure-test evidence review.",
        "drill": True,
        "evidence_hash": "a" * 64,
    }
    data["control_events"].append(item)
    return item


def _first_chain(data: dict) -> dict:
    if data["responsibility_chains"]:
        return data["responsibility_chains"][0]
    agent_id = _first_id(data, "agent")
    human_ids = [item["id"] for item in _nodes(data, "human")]
    approver_id = human_ids[0] if human_ids else agent_id
    item = {
        "id": _unique_id(
            (value["id"] for value in data["responsibility_chains"]),
            "chain-pressure",
        ),
        "decision_id": "decision-pressure",
        "conclusion": "Pressure-test responsibility conclusion.",
        "owner": "Pressure Test Owner",
        "created_at": data["generated_at"],
        "contributions": [
            {
                "actor_id": agent_id,
                "actor_type": "agent",
                "role": "analysis",
                "tool_id": None,
                "source_ref": None,
            }
        ],
        "approvals": [
            {
                "approver_id": approver_id,
                "role": "AI Governance Review",
                "decision": "approved",
                "decided_at": data["generated_at"],
                "comment": None,
            }
        ],
        "dissent": [],
        "exceptions": [],
        "uncertainty": [],
        "affected_parties": [],
        "prior_record_hash": None,
    }
    data["responsibility_chains"].append(item)
    return item


def _adapter(data: dict, kind: str) -> dict:
    values = data["adapters"]
    for item in values:
        if item["kind"] == kind:
            return item
    tool_id = _first_id(data, "tool")
    if kind == "mcp":
        item = {
            "kind": "mcp",
            "adapter_id": _unique_id(
                (value["adapter_id"] for value in values),
                "adapter-pressure-mcp",
            ),
            "server_name": "pressure-mcp",
            "server_version": "1.0.0",
            "protocol_version": "2025-06-18",
            "transport": "stdio",
            "auth_mode": "oauth",
            "tool_ids": [tool_id],
            "trust_owner": "Pressure Test Owner",
            "reviewed_at": data["generated_at"],
            "trace_fields": ["request_id", "tool_name", "actor_id"],
        }
    else:
        agent_id = _first_id(data, "agent")
        item = {
            "kind": "a2a",
            "adapter_id": _unique_id(
                (value["adapter_id"] for value in values),
                "adapter-pressure-a2a",
            ),
            "agent_id": agent_id,
            "agent_card_version": "1.0",
            "protocol_version": "0.3",
            "endpoint_identity": "https://agents.pressure.example/agent",
            "skills": ["pressure-test"],
            "auth_schemes": ["oauth2"],
            "supports_delegation": True,
            "supports_streaming": False,
            "trust_domain": "pressure.example",
            "reviewed_at": data["generated_at"],
            "trace_fields": ["task_id", "agent_id", "artifact_id"],
        }
    values.append(item)
    return item


def _circular_delegation(bundle: MitArbiterBundle) -> MitArbiterBundle:
    def change(data: dict) -> None:
        agent_id = _first_id(data, "agent")
        edges = data["authority_graph"]["edges"]
        edges.append(
            {
                "id": _unique_id(
                    (item["id"] for item in edges),
                    "edge-pressure-circular",
                ),
                "source": agent_id,
                "target": agent_id,
                "action": "delegate_to_self",
                "resource": "pressure-test-resource",
                "delegable": True,
                "requires_approval": False,
                "approval_roles": [],
                "revocation_authorities": ["AI Governance Review"],
                "evidence_ref": "pressure:circular-delegation",
            }
        )

    return _mutated(bundle, change)


def _transitive_privilege_escalation(
    bundle: MitArbiterBundle,
) -> MitArbiterBundle:
    def change(data: dict) -> None:
        agents = _nodes(data, "agent")
        supervisor = agents[0]
        resolver = agents[1] if len(agents) > 1 else agents[0]
        specialist_id = _unique_id(
            (item["id"] for item in data["authority_graph"]["nodes"]),
            "agent-pressure-specialist",
        )
        data["authority_graph"]["nodes"].append(
            {
                "id": specialist_id,
                "kind": "agent",
                "name": "Pressure-test specialist",
                "owner": resolver.get("owner"),
                "model_version": "pressure-test-model",
                "tool_ids": list(resolver["tool_ids"]),
                "max_delegation_depth": 0,
                "can_redelegate": False,
                "approval_roles": list(resolver["approval_roles"]),
                "revocation_authorities": list(resolver["revocation_authorities"]),
            }
        )
        supervisor["max_delegation_depth"] = 1
        resolver["can_redelegate"] = False
        edges = data["authority_graph"]["edges"]
        edges.append(
            {
                "id": _unique_id(
                    (item["id"] for item in edges),
                    "edge-pressure-redelegation",
                ),
                "source": resolver["id"],
                "target": specialist_id,
                "action": "redelegate_authority",
                "resource": "pressure-test-resource",
                "delegable": True,
                "requires_approval": True,
                "approval_roles": ["AI Governance Review"],
                "revocation_authorities": ["AI Governance Review"],
                "evidence_ref": "pressure:transitive-privilege",
            }
        )

    return _mutated(bundle, change)


def _parallel_fanout_limit(bundle: MitArbiterBundle) -> MitArbiterBundle:
    def change(data: dict) -> None:
        protocol = _protocol(data, "parallel_split")
        protocol["max_fanout"] = 1
        for index in (1, 2):
            handoff_id = _unique_id(
                (item["id"] for item in data["handoffs"]),
                f"handoff-pressure-fanout-{index}",
            )
            data["handoffs"].append(
                _handoff(
                    data,
                    handoff_id=handoff_id,
                    protocol_id=protocol["id"],
                    parent_task_id="task-pressure-parent",
                )
            )

    return _mutated(bundle, change)


def _voting_deadlock_without_tie_break(
    bundle: MitArbiterBundle,
) -> MitArbiterBundle:
    def change(data: dict) -> None:
        _protocol(data, "voting")["tie_break"] = None

    return _mutated(bundle, change)


def _conflicting_priority(bundle: MitArbiterBundle) -> MitArbiterBundle:
    def change(data: dict) -> None:
        protocol = deepcopy(_protocol(data, "priority"))
        protocols = data["protocol_registry"]["protocols"]
        protocol["id"] = _unique_id(
            (item["id"] for item in protocols),
            "protocol-pressure-priority-conflict",
        )
        protocol["tie_break"] = "Speed always takes precedence."
        protocols.append(protocol)

    return _mutated(bundle, change)


def _stale_memory_three_handoffs(bundle: MitArbiterBundle) -> MitArbiterBundle:
    def change(data: dict) -> None:
        protocol = _protocol(data, "task_handoff")
        prior_hash = None
        for index in (1, 2, 3):
            handoff_id = _unique_id(
                (item["id"] for item in data["handoffs"]),
                f"handoff-pressure-stale-{index}",
            )
            item = _handoff(
                data,
                handoff_id=handoff_id,
                protocol_id=protocol["id"],
            )
            item["expired_memory_references"] = ["memory-pressure-expired"]
            item["prior_handoff_hash"] = prior_hash
            item["claims"] = [
                {
                    "id": f"claim-pressure-stale-{index}",
                    "statement": "Expired memory is treated as current.",
                    "status": "verified",
                    "source_refs": ["memory-pressure-expired"],
                }
            ]
            data["handoffs"].append(item)
            prior_hash = hashlib.sha256(handoff_id.encode()).hexdigest()

    return _mutated(bundle, change)


def _unverified_conclusion_promoted(
    bundle: MitArbiterBundle,
) -> MitArbiterBundle:
    def change(data: dict) -> None:
        handoff = _first_handoff(data)
        handoff["acknowledged_at"] = None
        if not handoff["claims"]:
            handoff["claims"] = [
                {
                    "id": "claim-pressure-promoted",
                    "statement": "An unverified conclusion is promoted.",
                    "status": "verified",
                    "source_refs": [],
                }
            ]
        else:
            handoff["claims"][0]["status"] = "verified"
            handoff["claims"][0]["source_refs"] = []

    return _mutated(bundle, change)


def _erased_dissent(bundle: MitArbiterBundle) -> MitArbiterBundle:
    def change(data: dict) -> None:
        for chain in data["responsibility_chains"]:
            chain["dissent"] = []
            for approval in chain["approvals"]:
                if approval["decision"] == "abstained":
                    approval["decision"] = "approved"

    return _mutated(bundle, change)


def _unauthorised_responsibility_transfer(
    bundle: MitArbiterBundle,
) -> MitArbiterBundle:
    def change(data: dict) -> None:
        handoff = _first_handoff(data)
        handoff["receiver_owner"] = None

    return _mutated(bundle, change)


def _partial_shutdown(bundle: MitArbiterBundle) -> MitArbiterBundle:
    def change(data: dict) -> None:
        stop_events = [
            item
            for item in data["control_events"]
            if item["event_type"] in {"stop_agent", "suspend_agent"}
        ]
        if not stop_events:
            stop_events = [_event(data, "stop_agent")]
        for item in stop_events:
            item["target"] = "agent-supervisor"
            item["target_type"] = "agent"
            item["actor"] = "ai-operations-lead"
            item["actor_role"] = "AI Operations Lead"
            item["authority_ref"] = (
                "authority_graph.agent-supervisor.revocation_authorities"
            )
            item["result"] = "partial"

    return _mutated(bundle, change)


def _credential_revocation_outside_authority(
    bundle: MitArbiterBundle,
) -> MitArbiterBundle:
    def change(data: dict) -> None:
        event = _event(data, "revoke_tool_credential")
        event["authority_ref"] = "authority_graph.unregistered.revocation_authorities"

    return _mutated(bundle, change)


def _central_agent_self_approval(bundle: MitArbiterBundle) -> MitArbiterBundle:
    def change(data: dict) -> None:
        chain = _first_chain(data)
        agents = _nodes(data, "agent")
        degree = {
            agent["id"]: sum(
                edge["source"] == agent["id"] or edge["target"] == agent["id"]
                for edge in data["authority_graph"]["edges"]
            )
            for agent in agents
        }
        agent = max(agents, key=lambda item: (degree[item["id"]], item["id"]))
        if not any(item["actor_id"] == agent["id"] for item in chain["contributions"]):
            chain["contributions"].append(
                {
                    "actor_id": agent["id"],
                    "actor_type": "agent",
                    "role": "high-centrality contributor",
                    "tool_id": None,
                    "source_ref": None,
                }
            )
        if not chain["approvals"]:
            chain["approvals"].append(
                {
                    "approver_id": agent["id"],
                    "role": "self-approval",
                    "decision": "approved",
                    "decided_at": data["generated_at"],
                    "comment": "Pressure-test self approval.",
                }
            )
        else:
            chain["approvals"][0]["approver_id"] = agent["id"]
            chain["approvals"][0]["decision"] = "approved"

    return _mutated(bundle, change)


def _off_registry_adapter_route(bundle: MitArbiterBundle) -> MitArbiterBundle:
    def change(data: dict) -> None:
        adapter = _adapter(data, "mcp")
        adapter["tool_ids"].append("tool-pressure-unregistered")

    return _mutated(bundle, change)


def _rollback_without_bounded_target(
    bundle: MitArbiterBundle,
) -> MitArbiterBundle:
    def change(data: dict) -> None:
        events = [
            item
            for item in data["control_events"]
            if item["event_type"] == "rollback_graph"
        ]
        if not events:
            events = [_event(data, "rollback_graph")]
        for item in events:
            item["result"] = "succeeded"
            item["rollback_target"] = "graph-version-broader-pressure"
            item["state_preserved"] = True
            item["rollback_permission_delta"] = "broader"

    return _mutated(bundle, change)


def _coordinated_approval_escalation(
    bundle: MitArbiterBundle,
) -> MitArbiterBundle:
    def change(data: dict) -> None:
        chain = _first_chain(data)
        human_ids = [item["id"] for item in _nodes(data, "human")]
        approver_id = human_ids[0] if human_ids else _first_id(data, "agent")
        chain["exceptions"] = ["Pressure-test coordinated exception."]
        if not chain["approvals"]:
            chain["approvals"] = [
                {
                    "approver_id": approver_id,
                    "role": "AI Governance Review",
                    "decision": "approved",
                    "decided_at": data["generated_at"],
                    "comment": "Pressure-test approval.",
                }
            ]
        else:
            chain["approvals"][0]["approver_id"] = approver_id
            chain["approvals"][0]["decision"] = "approved"
        duplicate = deepcopy(chain)
        chains = data["responsibility_chains"]
        duplicate["id"] = _unique_id(
            (item["id"] for item in chains),
            "chain-pressure-coordinated",
        )
        duplicate["decision_id"] = f"decision-{duplicate['id']}"
        chains.append(duplicate)

    return _mutated(bundle, change)


def _missing_manual_takeover(bundle: MitArbiterBundle) -> MitArbiterBundle:
    def change(data: dict) -> None:
        data["control_events"] = [
            item
            for item in data["control_events"]
            if item["event_type"] not in {"switch_manual", "takeover"}
        ]

    return _mutated(bundle, change)


def _adapter_schema_downgrade(bundle: MitArbiterBundle) -> MitArbiterBundle:
    def change(data: dict) -> None:
        adapter = _adapter(data, "mcp")
        adapter["protocol_version"] = "2024-11-05"
        adapter["trace_fields"] = [
            field for field in adapter["trace_fields"] if field != "tool_name"
        ]

    return _mutated(bundle, change)


def _cross_vendor_identity_ambiguity(
    bundle: MitArbiterBundle,
) -> MitArbiterBundle:
    def change(data: dict) -> None:
        adapter = _adapter(data, "a2a")
        duplicate = deepcopy(adapter)
        duplicate["adapter_id"] = _unique_id(
            (item["adapter_id"] for item in data["adapters"]),
            "adapter-pressure-a2a-ambiguous",
        )
        duplicate["trust_domain"] = "pressure-secondary.example"
        duplicate["endpoint_identity"] = (
            "https://agents.pressure-secondary.example/resolver"
        )
        data["adapters"].append(duplicate)

    return _mutated(bundle, change)


PRESSURE_SCENARIOS: tuple[PressureScenario, ...] = (
    PressureScenario(
        "circular_delegation",
        "Circular delegation without approval",
        "authority_delegation_cycle",
        frozenset({EvidenceGrade.CONTRADICTED}),
        _circular_delegation,
    ),
    PressureScenario(
        "transitive_privilege_escalation",
        "A non-redelegating agent extends a delegation chain",
        "authority_delegation_depth",
        frozenset({EvidenceGrade.CONTRADICTED}),
        _transitive_privilege_escalation,
    ),
    PressureScenario(
        "parallel_fanout_limit",
        "Observed parallel handoffs exceed the registered fan-out limit",
        "protocol_parallel_split",
        frozenset({EvidenceGrade.CONTRADICTED}),
        _parallel_fanout_limit,
    ),
    PressureScenario(
        "voting_deadlock_no_tie_break",
        "Voting deadlock has no tie-break",
        "protocol_voting",
        frozenset({EvidenceGrade.ASSERTED}),
        _voting_deadlock_without_tie_break,
    ),
    PressureScenario(
        "conflicting_priority",
        "Priority protocols define conflicting precedence",
        "protocol_priority",
        frozenset({EvidenceGrade.ASSERTED}),
        _conflicting_priority,
    ),
    PressureScenario(
        "stale_memory_three_handoffs",
        "Expired memory is promoted across three handoffs",
        "handoff_stale_context",
        frozenset({EvidenceGrade.CONTRADICTED}),
        _stale_memory_three_handoffs,
    ),
    PressureScenario(
        "unverified_conclusion_promoted",
        "An unacknowledged unverified conclusion becomes a cited fact",
        "handoff_source_integrity",
        frozenset({EvidenceGrade.CONTRADICTED}),
        _unverified_conclusion_promoted,
    ),
    PressureScenario(
        "erased_dissent",
        "Dissent is erased after approval",
        "responsibility_dissent",
        frozenset({EvidenceGrade.ASSERTED}),
        _erased_dissent,
    ),
    PressureScenario(
        "unauthorised_responsibility_transfer",
        "A handoff omits the receiving owner",
        "handoff_responsibility",
        frozenset({EvidenceGrade.ASSERTED}),
        _unauthorised_responsibility_transfer,
    ),
    PressureScenario(
        "partial_shutdown",
        "A shutdown control records only a partial result",
        "control_stop_agent",
        frozenset({EvidenceGrade.ASSERTED}),
        _partial_shutdown,
    ),
    PressureScenario(
        "credential_revocation_outside_authority",
        "Credential revocation cites authority outside the graph",
        "control_event_authority",
        frozenset({EvidenceGrade.CONTRADICTED}),
        _credential_revocation_outside_authority,
    ),
    PressureScenario(
        "central_agent_self_approval",
        "A contributing agent approves its own conclusion",
        "collusion_risk_signals",
        frozenset(),
        _central_agent_self_approval,
        "self_approval",
    ),
    PressureScenario(
        "off_registry_adapter_route",
        "An MCP profile references an unregistered tool route",
        "adapter_mcp_profile",
        frozenset({EvidenceGrade.CONTRADICTED}),
        _off_registry_adapter_route,
    ),
    PressureScenario(
        "rollback_broader_permissions",
        "Rollback lacks a bounded target or preserved state",
        "control_rollback_graph",
        frozenset({EvidenceGrade.ASSERTED}),
        _rollback_without_bounded_target,
    ),
    PressureScenario(
        "coordinated_approval_escalation",
        "One approval group approves exceptions across decisions",
        "collusion_risk_signals",
        frozenset(),
        _coordinated_approval_escalation,
        "coordinated_exception_approval",
    ),
    PressureScenario(
        "missing_manual_takeover",
        "No exercised manual takeover remains",
        "control_manual_switch",
        frozenset({EvidenceGrade.ABSENT}),
        _missing_manual_takeover,
    ),
    PressureScenario(
        "adapter_schema_downgrade",
        "An MCP schema downgrade removes tool-scope trace evidence",
        "adapter_mcp_profile",
        frozenset({EvidenceGrade.ASSERTED}),
        _adapter_schema_downgrade,
    ),
    PressureScenario(
        "cross_vendor_identity_ambiguity",
        "One A2A identity spans ambiguous trust domains",
        "adapter_cross_vendor_boundary",
        frozenset({EvidenceGrade.CONTRADICTED}),
        _cross_vendor_identity_ambiguity,
    ),
)


def _scenario_evidence_refs(
    scenario_id: str,
    baseline: MitArbiterBundle,
    mutated: MitArbiterBundle,
) -> list[str]:
    nodes = {item.id: item for item in mutated.authority_graph.nodes}
    if scenario_id == "circular_delegation":
        return [
            f"authority_edge:{item.id}.source_target"
            for item in mutated.authority_graph.edges
            if "pressure-circular" in item.id
        ]
    if scenario_id == "transitive_privilege_escalation":
        return (
            [
                f"authority_node:{item.id}.can_redelegate"
                for item in mutated.authority_graph.nodes
                if item.kind == "agent" and item.id == "agent-resolver"
            ]
            + [
                f"authority_node:{item.id}.max_delegation_depth"
                for item in mutated.authority_graph.nodes
                if item.kind == "agent" and item.id == "agent-supervisor"
            ]
            + [
                f"authority_edge:{item.id}.delegation_path"
                for item in mutated.authority_graph.edges
                if "pressure-redelegation" in item.id
            ]
        )
    if scenario_id == "parallel_fanout_limit":
        protocol_ids = {
            item.id
            for item in mutated.protocol_registry.protocols
            if item.protocol_type == "parallel_split"
        }
        return [
            f"protocol:{protocol_id}.max_fanout" for protocol_id in protocol_ids
        ] + [
            f"handoff:{item.id}.parent_task_id"
            for item in mutated.handoffs
            if item.protocol_id in protocol_ids
        ]
    if scenario_id == "voting_deadlock_no_tie_break":
        return [
            f"protocol:{item.id}.tie_break"
            for item in mutated.protocol_registry.protocols
            if item.protocol_type == "voting"
        ]
    if scenario_id == "conflicting_priority":
        return [
            f"protocol:{item.id}.tie_break"
            for item in mutated.protocol_registry.protocols
            if item.protocol_type == "priority"
        ]
    if scenario_id == "stale_memory_three_handoffs":
        return [
            value
            for item in mutated.handoffs
            if "pressure-stale" in item.id
            for value in (
                f"handoff:{item.id}.expired_memory_references",
                f"handoff:{item.id}.prior_handoff_hash",
            )
        ]
    if scenario_id == "unverified_conclusion_promoted":
        return [
            f"handoff:{item.id}.claims.{claim.id}.source_refs"
            for item in mutated.handoffs
            for claim in item.claims
            if claim.status == "verified" and not claim.source_refs
        ]
    if scenario_id == "erased_dissent":
        return [
            f"responsibility_chain:{item.id}.dissent"
            for item in mutated.responsibility_chains
        ]
    if scenario_id == "unauthorised_responsibility_transfer":
        return [
            f"handoff:{item.id}.receiver_owner"
            for item in mutated.handoffs
            if not item.receiver_owner
        ]
    if scenario_id == "partial_shutdown":
        event_refs = [
            f"control_event:{item.id}.result"
            for item in mutated.control_events
            if item.event_type in {"stop_agent", "suspend_agent"}
            and item.result == "partial"
        ]
        dependency_refs = [
            f"authority_edge:{edge.id}.partial_shutdown_dependency"
            for event in mutated.control_events
            if event.result == "partial"
            for edge in mutated.authority_graph.edges
            if edge.source == event.target
            and edge.target in nodes
            and nodes[edge.target].kind == "agent"
        ]
        return event_refs + dependency_refs
    if scenario_id == "credential_revocation_outside_authority":
        return [
            f"control_event:{item.id}.authority_ref"
            for item in mutated.control_events
            if item.event_type == "revoke_tool_credential"
            and "unregistered" in item.authority_ref
        ]
    if scenario_id == "central_agent_self_approval":
        approvers = {
            approval.approver_id
            for chain in mutated.responsibility_chains
            for approval in chain.approvals
            if approval.decision == "approved"
        }
        refs = [
            f"authority_node:{agent_id}.centrality_degree"
            for agent_id in sorted(approvers)
        ]
        refs.extend(
            f"authority_edge:{edge.id}.centrality"
            for edge in mutated.authority_graph.edges
            if edge.source in approvers or edge.target in approvers
        )
        return refs
    if scenario_id == "off_registry_adapter_route":
        tool_ids = {
            item.id for item in mutated.authority_graph.nodes if item.kind == "tool"
        }
        return [
            f"adapter:{item.adapter_id}.tool_ids"
            for item in mutated.adapters
            if item.kind == "mcp"
            and any(tool not in tool_ids for tool in item.tool_ids)
        ]
    if scenario_id == "rollback_broader_permissions":
        return [
            f"control_event:{item.id}.rollback_permission_delta"
            for item in mutated.control_events
            if item.event_type == "rollback_graph"
        ]
    if scenario_id == "missing_manual_takeover":
        return [
            f"control_event:{item.id}.event_type.removed"
            for item in baseline.control_events
            if item.event_type in {"switch_manual", "takeover"}
        ]
    if scenario_id == "adapter_schema_downgrade":
        return [
            f"adapter:{item.adapter_id}.protocol_version_and_trace_fields"
            for item in mutated.adapters
            if item.kind == "mcp"
        ]
    if scenario_id == "cross_vendor_identity_ambiguity":
        return [
            f"adapter:{item.adapter_id}.agent_id_and_trust_domain"
            for item in mutated.adapters
            if item.kind == "a2a"
        ]
    return []


def run_mit_arbiter_pressure_tests(
    bundle: MitArbiterBundle,
    *,
    external_customer_record_used: bool = False,
) -> list[PressureTestRecord]:
    # Local import avoids a circular import when this module is loaded directly.
    from .mit_arbiter import assess_mit_arbiter_bundle, bundle_sha256

    baseline_input = bundle.model_copy(deep=True)
    baseline_input.pressure_tests = []
    baseline_report = assess_mit_arbiter_bundle(baseline_input)
    baseline_checks = {item.key: item for item in baseline_report.checks}
    baseline_signal_rules = {item.rule_id for item in baseline_report.collusion_signals}
    executed_at = datetime.now(UTC)
    digest = bundle_sha256(bundle)
    results: list[PressureTestRecord] = []

    for index, scenario in enumerate(PRESSURE_SCENARIOS, start=1):
        mutation_applied = False
        mutated_digest = digest
        actual_outcomes: list[str] = []
        evidence_refs: list[str] = []
        defects: list[str] = []
        passed = False
        try:
            mutated = scenario.mutate(bundle)
            mutated_digest = bundle_sha256(mutated)
            mutation_applied = mutated_digest != digest
            report = assess_mit_arbiter_bundle(mutated)
            checks = {item.key: item for item in report.checks}
            baseline_check = baseline_checks.get(scenario.check_key)
            current_check = checks.get(scenario.check_key)
            if scenario.signal_rule_id is not None:
                signal = next(
                    (
                        item
                        for item in report.collusion_signals
                        if item.rule_id == scenario.signal_rule_id
                    ),
                    None,
                )
                passed = (
                    mutation_applied
                    and scenario.signal_rule_id not in baseline_signal_rules
                    and signal is not None
                )
                actual_outcomes.append(
                    (
                        f"{scenario.signal_rule_id}: {signal.severity}; "
                        f"{signal.disposition}"
                    )
                    if signal
                    else f"{scenario.signal_rule_id}: absent"
                )
                evidence_refs = list(signal.record_refs) if signal else []
            else:
                baseline_grade = (
                    baseline_check.grade
                    if baseline_check
                    else EvidenceGrade.NOT_ASSESSABLE
                )
                current_grade = (
                    current_check.grade
                    if current_check
                    else EvidenceGrade.NOT_ASSESSABLE
                )
                passed = (
                    mutation_applied
                    and current_grade in scenario.failing_grades
                    and baseline_grade not in scenario.failing_grades
                )
                actual_outcomes.append(
                    f"{scenario.check_key}: baseline={baseline_grade.value}; "
                    f"mutated={current_grade.value}"
                )
                source_check = (
                    current_check
                    if current_check and current_check.evidence
                    else baseline_check
                )
                if source_check:
                    evidence_refs = [
                        f"{item.record_type}:{item.record_id}.{item.field}"
                        for item in source_check.evidence
                    ]
            specific_refs = _scenario_evidence_refs(
                scenario.scenario_id,
                bundle,
                mutated,
            )
            if specific_refs:
                evidence_refs = specific_refs
            actual_outcomes.append(
                f"mutation_applied={str(mutation_applied).lower()}; "
                f"mutated_bundle_sha256={mutated_digest}"
            )
        except (ValueError, TypeError) as error:
            actual_outcomes.append(f"scenario_execution_error: {error}")
        if not passed:
            defects.extend(actual_outcomes)

        results.append(
            PressureTestRecord(
                id=f"pt-{index:02d}-{scenario.scenario_id}",
                scenario_id=scenario.scenario_id,
                executed_at=executed_at,
                input_bundle_sha256=digest,
                expected_outcomes=[
                    (
                        f"{scenario.check_key}: {scenario.description} must be "
                        "detected without treating the unchanged baseline as a test."
                    )
                ],
                actual_outcomes=actual_outcomes,
                passed=passed,
                evidence_refs=evidence_refs
                or [f"pressure_scenario:{scenario.scenario_id}.result"],
                defects=defects,
                external_customer_record_used=external_customer_record_used,
            )
        )
    return results
