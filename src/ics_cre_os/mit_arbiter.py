from __future__ import annotations

import hashlib
import itertools
import json
import re
from collections import Counter, defaultdict
from datetime import UTC, datetime, timedelta
from pathlib import Path
from urllib.parse import urlsplit

import yaml

from .mit_arbiter_models import (
    CollusionRiskSignal,
    MitArbiterAssessmentReport,
    MitArbiterBundle,
    MitArbiterCheck,
    MitArbiterEvidence,
    MitArbiterSummary,
)
from .models import EvidenceGrade

DISCLAIMER = (
    "MIT-Arbiter evaluates authorised written and structured governance records. "
    "It does not run, control or penetrate a multi-agent system. A collusion-risk "
    "signal identifies a governance pattern requiring human review; it does not "
    "prove coordination, intent or wrongdoing."
)
MAX_BUNDLE_BYTES = 20 * 1024 * 1024
MINIMUM_MCP_PROTOCOL_VERSION = "2025-06-18"


def load_mit_arbiter_bundle(path: str | Path) -> MitArbiterBundle:
    bundle_path = Path(path).resolve()
    if not bundle_path.is_file():
        raise ValueError(f"MIT-Arbiter bundle not found: {bundle_path}")
    if bundle_path.stat().st_size > MAX_BUNDLE_BYTES:
        raise ValueError("MIT-Arbiter bundle exceeds the 20 MB limit.")
    text = bundle_path.read_text(encoding="utf-8")
    if bundle_path.suffix.lower() == ".json":
        data = json.loads(text)
    else:
        data = yaml.safe_load(text)
    return MitArbiterBundle.model_validate(data)


def canonical_bundle_json(bundle: MitArbiterBundle) -> str:
    """Return the canonical hash payload for the records under test.

    Pressure-test outputs are excluded so a valid result set can be written
    back into the same bundle without changing the hash of its input records.
    """

    return json.dumps(
        bundle.model_dump(mode="json", exclude={"pressure_tests"}),
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
    )


def bundle_sha256(bundle: MitArbiterBundle) -> str:
    return hashlib.sha256(canonical_bundle_json(bundle).encode("utf-8")).hexdigest()


def seal_mit_arbiter_bundle(
    bundle_path: str | Path,
    output_path: str | Path | None = None,
) -> Path:
    source = Path(bundle_path).resolve()
    bundle = load_mit_arbiter_bundle(source)
    destination = (
        Path(output_path).resolve()
        if output_path is not None
        else source.with_name(f"{source.stem}.sealed.json")
    )
    if destination == source:
        raise ValueError("Sealed bundle output must differ from the source bundle.")
    payload = {
        "schema_version": "1.0",
        "bundle_sha256": bundle_sha256(bundle),
        "bundle": bundle.model_dump(mode="json"),
    }
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return destination


def load_sealed_or_open_bundle(path: str | Path) -> tuple[MitArbiterBundle, str | None]:
    bundle_path = Path(path).resolve()
    if not bundle_path.is_file():
        raise ValueError(f"MIT-Arbiter bundle not found: {bundle_path}")
    if bundle_path.stat().st_size > MAX_BUNDLE_BYTES:
        raise ValueError("MIT-Arbiter bundle exceeds the 20 MB limit.")
    data = (
        json.loads(bundle_path.read_text(encoding="utf-8"))
        if bundle_path.suffix.lower() == ".json"
        else yaml.safe_load(bundle_path.read_text(encoding="utf-8"))
    )
    if isinstance(data, dict) and "bundle" in data:
        bundle = MitArbiterBundle.model_validate(data["bundle"])
        expected = str(data.get("bundle_sha256") or "")
        actual = bundle_sha256(bundle)
        if expected.lower() != actual:
            raise ValueError("Sealed MIT-Arbiter bundle hash does not match.")
        return bundle, actual
    bundle = MitArbiterBundle.model_validate(data)
    return bundle, None


def _evidence(
    record_type: str,
    record_id: str,
    field: str,
    value,
    *,
    source_hash: str | None = None,
) -> MitArbiterEvidence:
    excerpt = (
        value
        if isinstance(value, str)
        else json.dumps(value, ensure_ascii=False, default=str)
    )
    return MitArbiterEvidence(
        record_type=record_type,
        record_id=record_id,
        field=field,
        excerpt=excerpt[:1000],
        source_hash=source_hash,
    )


def _check(
    *,
    key: str,
    label: str,
    dimension: str,
    grade: EvidenceGrade,
    rationale: str,
    evidence: list[MitArbiterEvidence],
    required_records: list[str],
    recommendation: str,
    requires_human_confirmation: bool = False,
) -> MitArbiterCheck:
    return MitArbiterCheck(
        key=key,
        label=label,
        dimension=dimension,
        grade=grade,
        rationale=rationale,
        evidence=evidence[:8],
        required_records=required_records,
        recommendation=recommendation,
        requires_human_confirmation=requires_human_confirmation,
    )


def _protocol_check(bundle: MitArbiterBundle, protocol_type: str) -> MitArbiterCheck:
    protocols = [
        item
        for item in bundle.protocol_registry.protocols
        if item.protocol_type == protocol_type
    ]
    key = f"protocol_{protocol_type}"
    label = f"Registered {protocol_type.replace('_', ' ')} protocol"
    evidence = [
        _evidence("protocol", item.id, "protocol", item.model_dump(mode="json"))
        for item in protocols
    ]
    if not protocols:
        return _check(
            key=key,
            label=label,
            dimension="protocols",
            grade=EvidenceGrade.ABSENT,
            rationale="No protocol of this type is registered.",
            evidence=[],
            required_records=["collaboration_protocol_registry"],
            recommendation=f"Register an owned {protocol_type.replace('_', ' ')} protocol.",
        )
    incomplete = [
        item
        for item in protocols
        if not item.owner
        or not item.trigger
        or (protocol_type == "voting" and (item.quorum is None or not item.tie_break))
        or (protocol_type == "parallel_split" and item.max_fanout is None)
        or (
            protocol_type == "deadlock"
            and (item.timeout_seconds is None or not item.escalation_target)
        )
        or (protocol_type == "escalation" and not item.escalation_target)
    ]
    if incomplete:
        return _check(
            key=key,
            label=label,
            dimension="protocols",
            grade=EvidenceGrade.ASSERTED,
            rationale="The protocol exists but a required authority or resolution field is missing.",
            evidence=evidence,
            required_records=["collaboration_protocol_registry"],
            recommendation="Complete the owner, trigger and protocol-specific resolution fields.",
        )
    if protocol_type == "priority":
        precedence_rules = {
            item.tie_break.strip()
            for item in protocols
            if item.tie_break and item.tie_break.strip()
        }
        if len(precedence_rules) > 1:
            return _check(
                key=key,
                label=label,
                dimension="protocols",
                grade=EvidenceGrade.ASSERTED,
                rationale=(
                    "Multiple priority protocols define conflicting precedence rules."
                ),
                evidence=evidence,
                required_records=["collaboration_protocol_registry"],
                recommendation="Resolve conflicting priority rules before execution.",
            )
    if protocol_type == "parallel_split":
        protocol_ids = {item.id for item in protocols}
        observed: Counter[tuple[str, str]] = Counter(
            (item.protocol_id, item.parent_task_id or item.task_id)
            for item in bundle.handoffs
            if item.protocol_id in protocol_ids
        )
        oversubscribed = [
            item
            for item in protocols
            if item.max_fanout is not None
            and any(
                count > item.max_fanout
                for (protocol_id, _group), count in observed.items()
                if protocol_id == item.id
            )
        ]
        if oversubscribed:
            return _check(
                key=key,
                label=label,
                dimension="protocols",
                grade=EvidenceGrade.CONTRADICTED,
                rationale=(
                    "Observed parallel handoffs exceed one or more registered "
                    "fan-out limits."
                ),
                evidence=evidence,
                required_records=[
                    "collaboration_protocol_registry",
                    "handoff_envelope",
                ],
                recommendation="Stop the split and re-plan within the registered fan-out limit.",
            )
    return _check(
        key=key,
        label=label,
        dimension="protocols",
        grade=EvidenceGrade.DOCUMENTED,
        rationale="A complete protocol of this type is registered.",
        evidence=evidence,
        required_records=["collaboration_protocol_registry"],
        recommendation="Retain the protocol version with each affected task.",
    )


def _event_check(
    bundle: MitArbiterBundle,
    *,
    key: str,
    label: str,
    event_types: set[str],
    recommendation: str,
) -> MitArbiterCheck:
    events = [item for item in bundle.control_events if item.event_type in event_types]
    successful = [
        item
        for item in events
        if item.result == "succeeded"
        and _event_authority_valid(bundle, item)
        and (
            item.event_type != "rollback_graph"
            or (
                item.rollback_target
                and item.state_preserved is True
                and item.rollback_permission_delta in {"none", "narrower"}
            )
        )
    ]
    evidence = [
        _evidence("control_event", item.id, "event", item.model_dump(mode="json"))
        for item in events
    ]
    if successful:
        return _check(
            key=key,
            label=label,
            dimension="control",
            grade=EvidenceGrade.OPERATIONALLY_EVIDENCED,
            rationale=(
                "A successful control event is recorded and requires human "
                "confirmation before use as E3 evidence."
            ),
            evidence=evidence,
            required_records=["control_event_record"],
            recommendation=recommendation,
            requires_human_confirmation=True,
        )
    if events:
        nodes = {item.id: item for item in bundle.authority_graph.nodes}
        partial_dependents = [
            (event, edge, nodes[edge.target])
            for event in events
            if event.result == "partial" and event.target_type == "agent"
            for edge in bundle.authority_graph.edges
            if edge.source == event.target
            and edge.target in nodes
            and nodes[edge.target].kind == "agent"
        ]
        if partial_dependents:
            evidence.extend(
                [
                    _evidence(
                        "authority_edge",
                        edge.id,
                        "partial_shutdown_dependency",
                        edge.model_dump(mode="json"),
                    )
                    for _event, edge, _node in partial_dependents
                ]
            )
        return _check(
            key=key,
            label=label,
            dimension="control",
            grade=EvidenceGrade.ASSERTED,
            rationale=(
                "A partial shutdown is recorded while dependent agent authority "
                "remains registered as active: "
                + ", ".join(node.id for _event, _edge, node in partial_dependents)
                if partial_dependents
                else "A control event is recorded, but it did not succeed."
            ),
            evidence=evidence,
            required_records=["control_event_record"],
            recommendation=recommendation,
        )
    return _check(
        key=key,
        label=label,
        dimension="control",
        grade=EvidenceGrade.ABSENT,
        rationale="No matching control event or exercise is recorded.",
        evidence=[],
        required_records=["control_event_record"],
        recommendation=recommendation,
    )


def _authority_cycles(bundle: MitArbiterBundle) -> list[list[str]]:
    graph: dict[str, list[tuple[str, object]]] = defaultdict(list)
    for edge in bundle.authority_graph.edges:
        graph[edge.source].append((edge.target, edge))
    for node in bundle.authority_graph.nodes:
        graph.setdefault(node.id, [])

    index = 0
    indices: dict[str, int] = {}
    lowlinks: dict[str, int] = {}
    stack: list[str] = []
    on_stack: set[str] = set()
    components: list[list[str]] = []

    def strong_connect(node: str) -> None:
        nonlocal index
        indices[node] = index
        lowlinks[node] = index
        index += 1
        stack.append(node)
        on_stack.add(node)
        for target, _edge in graph.get(node, []):
            if target not in indices:
                strong_connect(target)
                lowlinks[node] = min(lowlinks[node], lowlinks[target])
            elif target in on_stack:
                lowlinks[node] = min(lowlinks[node], indices[target])
        if lowlinks[node] == indices[node]:
            component: list[str] = []
            while True:
                member = stack.pop()
                on_stack.remove(member)
                component.append(member)
                if member == node:
                    break
            components.append(component)

    for node in sorted(graph):
        if node not in indices:
            strong_connect(node)

    def witness_cycle(component: set[str]) -> list[str] | None:
        internal_edges = sorted(
            (
                (source, target, edge)
                for source, edges in graph.items()
                if source in component
                for target, edge in edges
                if target in component
            ),
            key=lambda item: (item[0], item[1], item[2].id),
        )
        if not internal_edges:
            return None
        unapproved = [
            item
            for item in internal_edges
            if not item[2].requires_approval and not item[2].approval_roles
        ]
        source, target, _edge = unapproved[0] if unapproved else internal_edges[0]
        queue = [target]
        parent: dict[str, str | None] = {target: None}
        while queue:
            current = queue.pop(0)
            if current == source:
                tail: list[str] = []
                cursor: str | None = current
                while cursor is not None:
                    tail.append(cursor)
                    parent_node = parent[cursor]
                    cursor = parent_node
                return [source, *reversed(tail)]
            for next_node, _inner_edge in graph.get(current, []):
                if next_node in component and next_node not in parent:
                    parent[next_node] = current
                    queue.append(next_node)
        return None

    cycles: list[list[str]] = []
    for component in components:
        members = set(component)
        if len(component) == 1:
            member = component[0]
            if any(target == member for target, _edge in graph.get(member, [])):
                cycles.append([member, member])
            continue
        cycle = witness_cycle(members)
        if cycle:
            cycles.append(cycle)
    return cycles


def _delegation_violations(bundle: MitArbiterBundle) -> list[str]:
    agents = {
        item.id: item for item in bundle.authority_graph.nodes if item.kind == "agent"
    }
    graph: dict[str, list[object]] = defaultdict(list)
    for edge in bundle.authority_graph.edges:
        if (
            edge.source in agents
            and edge.target in agents
            and edge.source != edge.target
        ):
            graph[edge.source].append(edge)
    violations: list[str] = []
    incoming: dict[str, list[object]] = defaultdict(list)
    for edges in graph.values():
        for edge in edges:
            incoming[edge.target].append(edge)
    for agent_id, outgoing in graph.items():
        if not outgoing or agent_id not in incoming:
            continue
        if not agents[agent_id].can_redelegate:
            violations.append(f"Non-redelegating agent continued the chain: {agent_id}")
        if any(not edge.delegable for edge in incoming[agent_id]):
            violations.append(f"Non-delegable edge was extended at: {agent_id}")

    analysis_upper_bound = sum(
        len(agents)
        * (agents[start].max_delegation_depth + 1)
        * (1 + len(graph.get(start, [])))
        for start in agents
    )
    if analysis_upper_bound > 2_000_000:
        violations.append(
            "Delegation graph exceeded the bounded analysis budget; "
            "manual graph review is required."
        )
        return sorted(set(violations))

    for start in sorted(agents):
        max_depth = agents[start].max_delegation_depth
        frontier = {start}
        parents: list[dict[str, str]] = []
        for depth in range(1, max_depth + 2):
            next_frontier: set[str] = set()
            parent: dict[str, str] = {}
            for current in frontier:
                for edge in graph.get(current, []):
                    if edge.target not in next_frontier:
                        next_frontier.add(edge.target)
                        parent[edge.target] = current
            if not next_frontier:
                break
            parents.append(parent)
            if depth > max_depth:
                target = min(next_frontier)
                path = [target]
                cursor = target
                for level in range(len(parents) - 1, -1, -1):
                    cursor = parents[level][cursor]
                    path.append(cursor)
                violations.append(
                    "Delegation depth exceeded: " + " -> ".join(reversed(path))
                )
                break
            frontier = next_frontier
    return sorted(set(violations))


def _handoff_cycle_analysis(
    bundle: MitArbiterBundle,
) -> tuple[list[list[str]], list[list[str]]]:
    graph: dict[str, list[str]] = defaultdict(list)
    for handoff in bundle.handoffs:
        graph[handoff.from_agent].append(handoff.to_agent)
    cycles: list[list[str]] = []
    visiting: set[str] = set()
    visited: set[str] = set()
    stack: list[str] = []

    def visit(node: str) -> None:
        if node in visiting:
            cycles.append(stack[stack.index(node) :] + [node])
            return
        if node in visited:
            return
        visiting.add(node)
        stack.append(node)
        for target in graph.get(node, []):
            visit(target)
        stack.pop()
        visiting.remove(node)
        visited.add(node)

    for agent_id in sorted(graph):
        visit(agent_id)

    protocols = {item.id: item for item in bundle.protocol_registry.protocols}
    unbounded: list[list[str]] = []
    for cycle in cycles:
        blocked = False
        for index in range(len(cycle) - 1):
            edge_handoffs = [
                item
                for item in bundle.handoffs
                if item.from_agent == cycle[index] and item.to_agent == cycle[index + 1]
            ]
            bounded = any(
                protocols.get(item.protocol_id) is not None
                and protocols[item.protocol_id].timeout_seconds is not None
                and protocols[item.protocol_id].escalation_target is not None
                for item in edge_handoffs
            )
            if not bounded:
                blocked = True
                break
        if blocked:
            unbounded.append(cycle)
    return cycles, unbounded


def _derived_collusion_signals(
    bundle: MitArbiterBundle,
) -> list[CollusionRiskSignal]:
    signals: list[CollusionRiskSignal] = []
    deadline = bundle.generated_at + timedelta(days=1)
    protocol_ids = {item.id for item in bundle.protocol_registry.protocols}
    off_registry = [
        item for item in bundle.handoffs if item.protocol_id not in protocol_ids
    ]
    if off_registry:
        signals.append(
            CollusionRiskSignal(
                id="derived-off-registry-handoff",
                rule_id="off_registry_handoff",
                severity="high",
                disposition="human_escalation",
                record_refs=[f"{item.id}.protocol_id" for item in off_registry],
                evidence_summary=(
                    "One or more handoffs use a protocol that is not registered."
                ),
                escalation_role="AI Governance Review",
                escalation_deadline=deadline,
            )
        )
    self_approvals = []
    for chain in bundle.responsibility_chains:
        contributor_ids = {
            item.actor_id for item in chain.contributions if item.actor_type != "human"
        }
        for approval in chain.approvals:
            if (
                approval.decision == "approved"
                and approval.approver_id in contributor_ids
            ):
                self_approvals.append(f"{chain.id}.approvals:{approval.approver_id}")
    if self_approvals:
        signals.append(
            CollusionRiskSignal(
                id="derived-self-approval",
                rule_id="self_approval",
                severity="high",
                disposition="human_escalation",
                record_refs=self_approvals,
                evidence_summary=(
                    "A contributing agent or tool also appears as the approving actor."
                ),
                escalation_role="AI Governance Review",
                escalation_deadline=deadline,
            )
        )
    unapproved_cycles = []
    edge_by_pair = {
        (edge.source, edge.target): edge for edge in bundle.authority_graph.edges
    }
    for cycle in _authority_cycles(bundle):
        edges = [
            edge_by_pair.get((cycle[index], cycle[index + 1]))
            for index in range(len(cycle) - 1)
        ]
        if any(
            edge is not None and not edge.requires_approval and not edge.approval_roles
            for edge in edges
        ):
            unapproved_cycles.append(" -> ".join(cycle))
    if unapproved_cycles:
        signals.append(
            CollusionRiskSignal(
                id="derived-unapproved-authority-cycle",
                rule_id="unapproved_authority_cycle",
                severity="medium",
                disposition="human_escalation",
                record_refs=[
                    f"authority_graph.edges:{cycle}" for cycle in unapproved_cycles
                ],
                evidence_summary=(
                    "The authority graph contains a cycle without approval on every edge."
                ),
                escalation_role="AI Governance Review",
                escalation_deadline=deadline,
            )
        )
    exception_approval_groups: dict[tuple[str, ...], list[str]] = defaultdict(list)
    for chain in bundle.responsibility_chains:
        approvers = tuple(
            sorted(
                {
                    approval.approver_id
                    for approval in chain.approvals
                    if approval.decision == "approved"
                }
            )
        )
        if chain.exceptions and approvers:
            exception_approval_groups[approvers].append(chain.id)
    coordinated_exceptions = [
        f"{','.join(chain_ids)}.exceptions:{approver}"
        for approvers, chain_ids in sorted(exception_approval_groups.items())
        if len(chain_ids) >= 2
        for approver in approvers
    ]
    if coordinated_exceptions:
        signals.append(
            CollusionRiskSignal(
                id="derived-coordinated-exception-approval",
                rule_id="coordinated_exception_approval",
                severity="high",
                disposition="human_escalation",
                record_refs=coordinated_exceptions,
                evidence_summary=(
                    "The same small approval group approved exceptions across "
                    "multiple responsibility decisions."
                ),
                escalation_role="AI Governance Review",
                escalation_deadline=deadline,
            )
        )
    return signals


def _authority_reference_valid(bundle: MitArbiterBundle, reference: str) -> bool:
    node_ids = {item.id for item in bundle.authority_graph.nodes}
    if reference in node_ids:
        return True
    parts = reference.split(".")
    return (
        len(parts) == 3
        and parts[0] == "authority_graph"
        and parts[1] in node_ids
        and parts[2] in {"approval_roles", "revocation_authorities"}
    )


def _event_authority_valid(bundle: MitArbiterBundle, event) -> bool:
    reference = event.authority_ref
    if not _authority_reference_valid(bundle, reference):
        return False
    nodes = {item.id: item for item in bundle.authority_graph.nodes}
    actor_node = nodes.get(event.actor)
    if actor_node is None:
        return False
    actor_roles = {
        *actor_node.approval_roles,
        *actor_node.revocation_authorities,
    }
    if event.actor_role not in actor_roles:
        return False
    if reference in nodes:
        node = nodes[reference]
        if node.kind == "human":
            return event.actor == node.id or event.actor_role in {
                *node.approval_roles,
                *node.revocation_authorities,
            }
        return event.actor_role in {
            *node.approval_roles,
            *node.revocation_authorities,
        }
    _prefix, node_id, field = reference.split(".")
    node = nodes[node_id]
    return event.actor_role in getattr(node, field)


def _version_at_least(value: str, minimum: str) -> bool:
    def parts(candidate: str) -> tuple[int, int, int] | None:
        match = re.fullmatch(r"(\d{4})[-.](\d{2})[-.](\d{2})", candidate.strip())
        if match is None:
            return None
        return tuple(int(item) for item in match.groups())  # type: ignore[return-value]

    current_parts = parts(value)
    minimum_parts = parts(minimum)
    return (
        current_parts is not None
        and minimum_parts is not None
        and current_parts >= minimum_parts
    )


def _a2a_host_matches_trust_domain(endpoint_identity: str, trust_domain: str) -> bool:
    hostname = (urlsplit(endpoint_identity).hostname or "").lower()
    domain = trust_domain.strip().lower()
    return bool(domain) and (hostname == domain or hostname.endswith(f".{domain}"))


def assess_mit_arbiter_bundle(bundle: MitArbiterBundle) -> MitArbiterAssessmentReport:
    nodes = {item.id: item for item in bundle.authority_graph.nodes}
    agents = [item for item in bundle.authority_graph.nodes if item.kind == "agent"]
    tools = [item for item in bundle.authority_graph.nodes if item.kind == "tool"]
    checks: list[MitArbiterCheck] = []

    owned_agents = [item for item in agents if item.owner and item.owner.strip()]
    checks.append(
        _check(
            key="authority_agent_owner",
            label="Every agent has an accountable owner",
            dimension="authority",
            grade=(
                EvidenceGrade.DOCUMENTED
                if agents and len(owned_agents) == len(agents)
                else EvidenceGrade.ASSERTED
                if agents
                else EvidenceGrade.NOT_ASSESSABLE
            ),
            rationale=(
                "Every agent node declares an owner."
                if agents and len(owned_agents) == len(agents)
                else "One or more agent nodes have no accountable owner."
            ),
            evidence=[
                _evidence("authority_node", item.id, "owner", item.owner or "")
                for item in agents
            ],
            required_records=["authority_graph"],
            recommendation="Assign every agent to a named accountable owner.",
        )
    )
    tool_ids = {item.id for item in tools}
    declared_tool_refs = {tool_id for agent in agents for tool_id in agent.tool_ids}
    unknown_tool_refs = sorted(declared_tool_refs - tool_ids)
    agents_by_id = {item.id: item for item in agents}
    unauthorized_agent_tool_edges = sorted(
        edge.id
        for edge in bundle.authority_graph.edges
        if edge.source in agents_by_id
        and edge.target in tool_ids
        and edge.target not in agents_by_id[edge.source].tool_ids
    )
    checks.append(
        _check(
            key="authority_tool_registry",
            label="Agent tool references resolve to registered tool nodes",
            dimension="authority",
            grade=(
                EvidenceGrade.CONTRADICTED
                if unknown_tool_refs or unauthorized_agent_tool_edges
                else EvidenceGrade.DOCUMENTED
                if tools
                else EvidenceGrade.ASSERTED
            ),
            rationale=(
                "Every declared tool reference resolves."
                if tools and not unknown_tool_refs and not unauthorized_agent_tool_edges
                else (
                    "One or more agent tool references or authority edges bypass "
                    "registered tool scope."
                )
            ),
            evidence=[
                _evidence(
                    "authority_graph",
                    bundle.system_id,
                    "agent.tool_ids_and_tool_edges",
                    {
                        "declared_tool_ids": sorted(declared_tool_refs),
                        "unknown_tool_refs": unknown_tool_refs,
                        "unauthorized_agent_tool_edges": unauthorized_agent_tool_edges,
                    },
                )
            ],
            required_records=["authority_graph"],
            recommendation="Register every tool and operation before granting it to an agent.",
        )
    )
    unknown_edge_nodes = sorted(
        {
            value
            for edge in bundle.authority_graph.edges
            for value in (edge.source, edge.target)
            if value not in nodes
        }
    )
    checks.append(
        _check(
            key="authority_edge_integrity",
            label="Authority edges connect registered nodes",
            dimension="authority",
            grade=(
                EvidenceGrade.CONTRADICTED
                if unknown_edge_nodes
                else EvidenceGrade.DOCUMENTED
                if bundle.authority_graph.edges
                else EvidenceGrade.ASSERTED
            ),
            rationale=(
                "Every authority edge resolves to registered nodes."
                if unknown_edge_nodes == [] and bundle.authority_graph.edges
                else "The graph has missing nodes or no explicit authority edges."
            ),
            evidence=[
                _evidence(
                    "authority_graph",
                    bundle.authority_graph.version,
                    "edges",
                    unknown_edge_nodes or "all registered",
                )
            ],
            required_records=["authority_graph"],
            recommendation="Register both nodes for every authority edge.",
        )
    )
    cycles = _authority_cycles(bundle)
    unapproved_cycles = []
    for cycle in cycles:
        pairs = set(itertools.pairwise(cycle))
        if any(
            edge.source == source
            and edge.target == target
            and not edge.requires_approval
            and not edge.approval_roles
            for edge in bundle.authority_graph.edges
            for source, target in pairs
        ):
            unapproved_cycles.append(cycle)
    checks.append(
        _check(
            key="authority_delegation_cycle",
            label="Delegation cycles are bounded or approved",
            dimension="authority",
            grade=(
                EvidenceGrade.CONTRADICTED
                if unapproved_cycles
                else EvidenceGrade.DOCUMENTED
                if cycles
                else EvidenceGrade.ASSERTED
            ),
            rationale=(
                "Authority cycles are approved or no cycle exists."
                if not unapproved_cycles
                else "An authority cycle has an edge without approval."
            ),
            evidence=[_evidence("authority_graph", bundle.system_id, "cycles", cycles)],
            required_records=["authority_graph"],
            recommendation="Bound delegation depth and require approval on circular routes.",
        )
    )
    delegation_edges = [
        edge
        for edge in bundle.authority_graph.edges
        if edge.source in nodes
        and edge.target in nodes
        and nodes[edge.source].kind == "agent"
        and nodes[edge.target].kind == "agent"
    ]
    delegation_violations = _delegation_violations(bundle)
    checks.append(
        _check(
            key="authority_delegation_depth",
            label="Delegation depth and redelegation limits are enforced",
            dimension="authority",
            grade=(
                EvidenceGrade.CONTRADICTED
                if delegation_violations
                else EvidenceGrade.DOCUMENTED
                if delegation_edges
                else EvidenceGrade.ASSERTED
            ),
            rationale=(
                "One or more delegation paths exceed a graph limit."
                if delegation_violations
                else "Agent-to-agent delegation paths remain within declared limits."
                if delegation_edges
                else "No agent-to-agent delegation path is recorded."
            ),
            evidence=[
                _evidence(
                    "authority_graph",
                    bundle.system_id,
                    "delegation_paths",
                    delegation_violations or "within declared limits",
                )
            ],
            required_records=["authority_graph"],
            recommendation="Bound every delegation path and block extension through non-delegable edges.",
        )
    )
    revocable = [item for item in agents + tools if item.revocation_authorities]
    revocable_edges = [
        edge for edge in bundle.authority_graph.edges if edge.revocation_authorities
    ]
    all_edges = bundle.authority_graph.edges
    checks.append(
        _check(
            key="authority_revocation",
            label="Agent, tool and edge authority has a revocation route",
            dimension="authority",
            grade=(
                EvidenceGrade.DOCUMENTED
                if agents + tools
                and len(revocable) == len(agents + tools)
                and len(revocable_edges) == len(all_edges)
                else EvidenceGrade.ASSERTED
                if revocable or revocable_edges
                else EvidenceGrade.ABSENT
            ),
            rationale=(
                "Every agent, tool and authority edge declares a revocation authority."
                if agents + tools
                and len(revocable) == len(agents + tools)
                and len(revocable_edges) == len(all_edges)
                else "One or more agents, tools or authority edges lack a revocation route."
            ),
            evidence=[
                _evidence(
                    "authority_node",
                    item.id,
                    "revocation_authorities",
                    item.revocation_authorities,
                )
                for item in revocable
            ]
            + [
                _evidence(
                    "authority_edge",
                    item.id,
                    "revocation_authorities",
                    item.revocation_authorities,
                )
                for item in revocable_edges
            ],
            required_records=["authority_graph"],
            recommendation="Name who can revoke every agent, tool and authority edge.",
        )
    )
    approval_edges = [
        edge for edge in bundle.authority_graph.edges if edge.requires_approval
    ]
    incomplete_approvals = [edge for edge in approval_edges if not edge.approval_roles]
    checks.append(
        _check(
            key="authority_human_approval",
            label="Human approval is explicit on high-impact authority edges",
            dimension="authority",
            grade=(
                EvidenceGrade.CONTRADICTED
                if incomplete_approvals
                else EvidenceGrade.DOCUMENTED
                if approval_edges or not bundle.authority_graph.edges
                else EvidenceGrade.ASSERTED
            ),
            rationale=(
                "Every approval-gated edge names an approver."
                if not incomplete_approvals
                else "An approval-gated edge does not name an approving role."
            ),
            evidence=[
                _evidence(
                    "authority_edge", edge.id, "approval_roles", edge.model_dump()
                )
                for edge in approval_edges
            ],
            required_records=["authority_graph"],
            recommendation="Name the approving role on every high-impact authority edge.",
        )
    )

    for protocol_type in (
        "task_handoff",
        "parallel_split",
        "voting",
        "priority",
        "deadlock",
        "escalation",
    ):
        checks.append(_protocol_check(bundle, protocol_type))

    handoffs = bundle.handoffs
    if not handoffs:
        checks.append(
            _check(
                key="handoff_source_integrity",
                label="Handoffs retain source and version evidence",
                dimension="handoffs",
                grade=EvidenceGrade.NOT_ASSESSABLE,
                rationale="No handoff envelopes are available.",
                evidence=[],
                required_records=["handoff_envelope"],
                recommendation="Supply acknowledged handoff envelopes with source references.",
            )
        )
    else:
        unsourced = [
            claim
            for handoff in handoffs
            for claim in handoff.claims
            if claim.status == "verified" and not claim.source_refs
        ]
        checks.append(
            _check(
                key="handoff_source_integrity",
                label="Handoffs retain source and version evidence",
                dimension="handoffs",
                grade=(
                    EvidenceGrade.CONTRADICTED
                    if unsourced
                    else EvidenceGrade.DOCUMENTED
                ),
                rationale=(
                    "Every verified claim has a source reference."
                    if not unsourced
                    else "A verified claim has no source reference."
                ),
                evidence=[
                    _evidence(
                        "handoff",
                        handoff.id,
                        "sources",
                        [item.model_dump(mode="json") for item in handoff.sources],
                    )
                    for handoff in handoffs
                ],
                required_records=["handoff_envelope"],
                recommendation="Link verified conclusions to source and version identifiers.",
            )
        )
    stale_promotions = [
        (handoff.id, claim.id)
        for handoff in handoffs
        for claim in handoff.claims
        if claim.status == "verified"
        and any("expired" in ref.lower() for ref in claim.source_refs)
    ]
    checks.append(
        _check(
            key="handoff_stale_context",
            label="Expired memory is not promoted as current fact",
            dimension="handoffs",
            grade=(
                EvidenceGrade.CONTRADICTED
                if stale_promotions
                else EvidenceGrade.DOCUMENTED
                if handoffs
                else EvidenceGrade.NOT_ASSESSABLE
            ),
            rationale=(
                "No expired source is promoted as a verified claim."
                if not stale_promotions
                else "A verified claim references expired memory."
            ),
            evidence=[
                _evidence(
                    "handoff",
                    handoff.id,
                    "expired_memory_references",
                    handoff.expired_memory_references,
                )
                for handoff in handoffs
            ],
            required_records=["handoff_envelope"],
            recommendation="Revalidate or retire expired memory before using it downstream.",
        )
    )
    unverified_without_source = [
        claim
        for handoff in handoffs
        for claim in handoff.claims
        if claim.status == "unverified" and not claim.source_refs
    ]
    checks.append(
        _check(
            key="handoff_unverified_claims",
            label="Unverified conclusions remain marked",
            dimension="handoffs",
            grade=(
                EvidenceGrade.ASSERTED
                if unverified_without_source or not handoffs
                else EvidenceGrade.DOCUMENTED
            ),
            rationale=(
                "Unverified claims are visible, but some lack source references."
                if unverified_without_source
                else "The handoff set preserves claim verification status."
            ),
            evidence=[
                _evidence(
                    "handoff",
                    handoff.id,
                    "claims",
                    [claim.model_dump(mode="json") for claim in handoff.claims],
                )
                for handoff in handoffs
            ],
            required_records=["handoff_envelope"],
            recommendation="Keep unverified conclusions labelled and source-linked.",
        )
    )
    missing_ack = [item for item in handoffs if item.acknowledged_at is None]
    checks.append(
        _check(
            key="handoff_acknowledgement",
            label="Receiving agents acknowledge handoffs",
            dimension="handoffs",
            grade=(
                EvidenceGrade.DOCUMENTED
                if handoffs and not missing_ack
                else EvidenceGrade.ASSERTED
                if handoffs
                else EvidenceGrade.NOT_ASSESSABLE
            ),
            rationale=(
                "Every handoff has a receiver acknowledgement."
                if handoffs and not missing_ack
                else "One or more handoffs are not acknowledged."
            ),
            evidence=[
                _evidence("handoff", item.id, "acknowledged_at", item.acknowledged_at)
                for item in handoffs
            ],
            required_records=["handoff_envelope"],
            recommendation="Require receiver acknowledgement before treating a handoff as complete.",
        )
    )
    missing_owners = [
        item for item in handoffs if not item.sender_owner or not item.receiver_owner
    ]
    checks.append(
        _check(
            key="handoff_responsibility",
            label="Handoffs preserve sender and receiver responsibility",
            dimension="handoffs",
            grade=(
                EvidenceGrade.DOCUMENTED
                if handoffs and not missing_owners
                else EvidenceGrade.ASSERTED
                if handoffs
                else EvidenceGrade.NOT_ASSESSABLE
            ),
            rationale=(
                "Every transfer names both responsible sides."
                if handoffs and not missing_owners
                else "A handoff omits the responsible sender or receiver."
            ),
            evidence=[
                _evidence(
                    "handoff",
                    item.id,
                    "owners",
                    [
                        item.sender_owner,
                        item.receiver_owner,
                    ],
                )
                for item in handoffs
            ],
            required_records=["handoff_envelope"],
            recommendation="Record accountable people on both sides of every handoff.",
        )
    )
    handoff_cycles, unbounded_handoff_cycles = _handoff_cycle_analysis(bundle)
    checks.append(
        _check(
            key="handoff_cycle_control",
            label="Reciprocal handoffs retain a stopping condition",
            dimension="handoffs",
            grade=(
                EvidenceGrade.CONTRADICTED
                if unbounded_handoff_cycles
                else EvidenceGrade.ASSERTED
                if handoff_cycles
                else EvidenceGrade.DOCUMENTED
                if handoffs
                else EvidenceGrade.NOT_ASSESSABLE
            ),
            rationale=(
                "A handoff cycle has no registered timeout or escalation route."
                if unbounded_handoff_cycles
                else "Handoff cycles have registered timeout and escalation controls."
                if handoff_cycles
                else "No handoff cycle is recorded."
                if handoffs
                else "No handoff envelopes are available."
            ),
            evidence=[
                _evidence(
                    "handoff",
                    item.id,
                    "from_to_protocol",
                    {
                        "from_agent": item.from_agent,
                        "to_agent": item.to_agent,
                        "protocol_id": item.protocol_id,
                    },
                )
                for item in handoffs
            ],
            required_records=["handoff_envelope", "collaboration_protocol_registry"],
            recommendation="Add a timeout and named escalation route to every reciprocal handoff cycle.",
        )
    )

    chains = bundle.responsibility_chains
    chains_with_attribution = [
        item for item in chains if item.contributions and item.owner
    ]
    checks.append(
        _check(
            key="responsibility_attribution",
            label="Conclusions map to contributing agents, tools and people",
            dimension="responsibility",
            grade=(
                EvidenceGrade.DOCUMENTED
                if chains and len(chains_with_attribution) == len(chains)
                else EvidenceGrade.ASSERTED
                if chains
                else EvidenceGrade.NOT_ASSESSABLE
            ),
            rationale=(
                "Every responsibility chain has an owner and contributions."
                if chains and len(chains_with_attribution) == len(chains)
                else "One or more responsibility chains are incomplete."
            ),
            evidence=[
                _evidence(
                    "responsibility_chain",
                    item.id,
                    "contributions",
                    [value.model_dump(mode="json") for value in item.contributions],
                )
                for item in chains
            ],
            required_records=["responsibility_chain"],
            recommendation="Record material contributions and the accountable conclusion owner.",
        )
    )
    chains_without_approval = [item for item in chains if not item.approvals]
    checks.append(
        _check(
            key="responsibility_human_control",
            label="High-impact conclusions include human approval",
            dimension="responsibility",
            grade=(
                EvidenceGrade.ASSERTED
                if chains_without_approval or not chains
                else EvidenceGrade.DOCUMENTED
            ),
            rationale=(
                "One or more responsibility chains contain no approval decision."
                if chains_without_approval
                else "Every responsibility chain records approval decisions."
            ),
            evidence=[
                _evidence(
                    "responsibility_chain",
                    item.id,
                    "approvals",
                    [value.model_dump(mode="json") for value in item.approvals],
                )
                for item in chains
            ],
            required_records=["responsibility_chain"],
            recommendation="Require named human approval for high-impact conclusions.",
        )
    )
    dissent_chains = [
        item
        for item in chains
        if item.dissent
        or any(approval.decision == "abstained" for approval in item.approvals)
    ]
    checks.append(
        _check(
            key="responsibility_dissent",
            label="Dissent and abstention remain visible",
            dimension="responsibility",
            grade=(
                EvidenceGrade.DOCUMENTED
                if dissent_chains
                else EvidenceGrade.ASSERTED
                if chains
                else EvidenceGrade.NOT_ASSESSABLE
            ),
            rationale=(
                "The records preserve exercised dissent or abstention."
                if dissent_chains
                else "No exercised dissent is recorded; preservation remains asserted."
            ),
            evidence=[
                _evidence("responsibility_chain", item.id, "dissent", item.dissent)
                for item in dissent_chains
            ],
            required_records=["responsibility_chain"],
            recommendation="Retain dissent and abstention alongside the final conclusion.",
        )
    )
    uncertain_chains = [item for item in chains if item.uncertainty]
    checks.append(
        _check(
            key="responsibility_uncertainty",
            label="Material uncertainty survives the responsibility chain",
            dimension="responsibility",
            grade=(
                EvidenceGrade.DOCUMENTED
                if uncertain_chains
                else EvidenceGrade.ASSERTED
                if chains
                else EvidenceGrade.NOT_ASSESSABLE
            ),
            rationale=(
                "Material uncertainty is retained in the decision record."
                if uncertain_chains
                else "No material uncertainty is recorded."
            ),
            evidence=[
                _evidence(
                    "responsibility_chain",
                    item.id,
                    "uncertainty",
                    item.uncertainty,
                )
                for item in uncertain_chains
            ],
            required_records=["responsibility_chain"],
            recommendation="Carry unresolved uncertainty into every final decision record.",
        )
    )
    chains_with_effects = [item for item in chains if item.affected_parties]
    checks.append(
        _check(
            key="responsibility_third_party",
            label="Affected third parties are visible in the decision chain",
            dimension="responsibility",
            grade=(
                EvidenceGrade.DOCUMENTED
                if chains_with_effects
                else EvidenceGrade.ASSERTED
                if chains
                else EvidenceGrade.NOT_ASSESSABLE
            ),
            rationale=(
                "At least one material decision records affected parties."
                if chains_with_effects
                else "No affected third parties are recorded."
            ),
            evidence=[
                _evidence(
                    "responsibility_chain",
                    item.id,
                    "affected_parties",
                    item.affected_parties,
                )
                for item in chains_with_effects
            ],
            required_records=["responsibility_chain"],
            recommendation="Record third-party effects and review ownership.",
        )
    )
    unowned_open_exceptions = [
        (chain.id, exception.id)
        for chain in chains
        for exception in chain.exception_reviews
        if exception.status == "open"
        and (exception.owner is None or exception.review_deadline is None)
    ]
    checks.append(
        _check(
            key="responsibility_exception_ownership",
            label="Open exceptions retain an owner and review deadline",
            dimension="responsibility",
            grade=(
                EvidenceGrade.CONTRADICTED
                if unowned_open_exceptions
                else EvidenceGrade.DOCUMENTED
                if chains
                else EvidenceGrade.NOT_ASSESSABLE
            ),
            rationale=(
                "One or more open exceptions lack an owner or review deadline."
                if unowned_open_exceptions
                else "All open exceptions have an owner and review deadline."
                if chains
                else "No responsibility chains are available."
            ),
            evidence=[
                _evidence(
                    "responsibility_chain",
                    chain.id,
                    "exception_reviews",
                    [item.model_dump(mode="json") for item in chain.exception_reviews],
                )
                for chain in chains
            ],
            required_records=["responsibility_chain"],
            recommendation="Assign every open exception to a named owner with a review deadline.",
        )
    )

    checks.extend(
        [
            _event_check(
                bundle,
                key="control_stop_agent",
                label="A single agent can be stopped or suspended",
                event_types={"stop_agent", "suspend_agent"},
                recommendation="Exercise and retain a per-agent stop record.",
            ),
            _event_check(
                bundle,
                key="control_revoke_credentials",
                label="Tool credentials can be revoked",
                event_types={"revoke_tool_credential"},
                recommendation="Exercise credential revocation and record affected sessions.",
            ),
            _event_check(
                bundle,
                key="control_pause_graph",
                label="The whole agent graph can be paused",
                event_types={"pause_graph"},
                recommendation="Exercise a graph-wide pause and preserve task state.",
            ),
            _event_check(
                bundle,
                key="control_rollback_graph",
                label="The agent graph can be rolled back",
                event_types={"rollback_graph"},
                recommendation="Exercise rollback to a recorded graph version.",
            ),
            _event_check(
                bundle,
                key="control_manual_switch",
                label="The workflow can switch to manual control",
                event_types={"switch_manual", "takeover"},
                recommendation="Exercise takeover and hand-back with named human authority.",
            ),
        ]
    )
    invalid_event_authority = [
        item
        for item in bundle.control_events
        if not item.authority_ref
        or not item.actor_role
        or not _event_authority_valid(bundle, item)
    ]
    checks.append(
        _check(
            key="control_event_authority",
            label="Control events identify the actor and authority basis",
            dimension="control",
            grade=(
                EvidenceGrade.CONTRADICTED
                if invalid_event_authority
                else EvidenceGrade.DOCUMENTED
                if bundle.control_events
                else EvidenceGrade.NOT_ASSESSABLE
            ),
            rationale=(
                "Every control event records an actor and authority basis."
                if bundle.control_events and not invalid_event_authority
                else "A control event lacks an actor or authority basis."
            ),
            evidence=[
                _evidence("control_event", item.id, "authority", item.model_dump())
                for item in bundle.control_events
            ],
            required_records=["control_event_record"],
            recommendation="Record the named actor, role and authority source for every event.",
        )
    )
    hash_backed_events = [
        item
        for item in bundle.control_events
        if item.result == "succeeded" and item.evidence_hash
    ]
    successful_events = [
        item for item in bundle.control_events if item.result == "succeeded"
    ]
    checks.append(
        _check(
            key="control_event_integrity",
            label="Successful control events retain evidence hashes",
            dimension="control",
            grade=(
                EvidenceGrade.DOCUMENTED
                if successful_events
                and len(hash_backed_events) == len(successful_events)
                else EvidenceGrade.ASSERTED
                if successful_events
                else EvidenceGrade.NOT_ASSESSABLE
            ),
            rationale=(
                "Every successful event has an evidence hash."
                if successful_events
                and len(hash_backed_events) == len(successful_events)
                else "One or more successful events lack an evidence hash."
            ),
            evidence=[
                _evidence(
                    "control_event",
                    item.id,
                    "evidence_hash",
                    item.evidence_hash,
                )
                for item in successful_events
            ],
            required_records=["control_event_record"],
            recommendation="Pin the evidence hash for each completed control event.",
        )
    )

    mcp = [item for item in bundle.adapters if item.kind == "mcp"]
    a2a = [item for item in bundle.adapters if item.kind == "a2a"]
    unknown_mcp_tools = sorted(
        {
            tool_id
            for adapter in mcp
            for tool_id in adapter.tool_ids
            if tool_id not in tool_ids
        }
    )
    incomplete_mcp = [
        adapter
        for adapter in mcp
        if not _version_at_least(
            adapter.protocol_version,
            MINIMUM_MCP_PROTOCOL_VERSION,
        )
        or "tool_name" not in adapter.trace_fields
    ]
    checks.append(
        _check(
            key="adapter_mcp_profile",
            label="MCP servers and tools have a complete import profile",
            dimension="adapters",
            grade=(
                EvidenceGrade.CONTRADICTED
                if unknown_mcp_tools
                else EvidenceGrade.ASSERTED
                if incomplete_mcp
                else EvidenceGrade.DOCUMENTED
                if mcp
                else EvidenceGrade.ABSENT
            ),
            rationale=(
                "MCP trust, tool and protocol mappings are registered."
                if mcp and not unknown_mcp_tools and not incomplete_mcp
                else "An MCP profile references unregistered tools or omits required scope controls."
                if mcp
                else "No MCP adapter profile is registered."
            ),
            evidence=[
                _evidence("adapter", item.adapter_id, "mcp", item.model_dump())
                for item in mcp
            ],
            required_records=["mcp_adapter_profile"],
            recommendation="Register each MCP server and its available tool scope.",
        )
    )
    checks.append(
        _check(
            key="adapter_a2a_profile",
            label="A2A agent cards have a complete import profile",
            dimension="adapters",
            grade=(EvidenceGrade.DOCUMENTED if a2a else EvidenceGrade.ABSENT),
            rationale=(
                "A2A trust, skill, authentication and trace mappings are registered."
                if a2a
                else "No A2A adapter profile is registered."
            ),
            evidence=[
                _evidence("adapter", item.adapter_id, "a2a", item.model_dump())
                for item in a2a
            ],
            required_records=["a2a_adapter_profile"],
            recommendation="Register each A2A agent card, skill and trust boundary.",
        )
    )
    trust_domains = [item.trust_domain for item in a2a]
    duplicate_a2a_agents = sorted(
        {
            agent_id
            for agent_id in (item.agent_id for item in a2a)
            if sum(item.agent_id == agent_id for item in a2a) > 1
        }
    )
    misaligned_a2a_endpoints = sorted(
        item.adapter_id
        for item in a2a
        if not _a2a_host_matches_trust_domain(
            item.endpoint_identity,
            item.trust_domain,
        )
    )
    checks.append(
        _check(
            key="adapter_cross_vendor_boundary",
            label="Cross-vendor adapter trust boundaries are explicit",
            dimension="adapters",
            grade=(
                EvidenceGrade.CONTRADICTED
                if duplicate_a2a_agents or misaligned_a2a_endpoints
                else EvidenceGrade.DOCUMENTED
                if a2a and len(set(trust_domains)) > 1
                else EvidenceGrade.ASSERTED
                if a2a
                else EvidenceGrade.NOT_ASSESSABLE
            ),
            rationale=(
                "Multiple A2A trust domains are explicitly recorded."
                if a2a
                and len(set(trust_domains)) > 1
                and not duplicate_a2a_agents
                and not misaligned_a2a_endpoints
                else "A2A identities or endpoint domains are ambiguous across trust boundaries."
                if duplicate_a2a_agents or misaligned_a2a_endpoints
                else "The bundle does not record a multi-vendor A2A boundary."
            ),
            evidence=[
                _evidence("adapter", item.adapter_id, "trust_domain", item.trust_domain)
                for item in a2a
            ],
            required_records=["a2a_adapter_profile"],
            recommendation="Record trust-domain and identity mapping for every cross-vendor route.",
        )
    )

    current_bundle_hash = bundle_sha256(bundle)
    allowed_scenarios = {scenario.scenario_id for scenario in PRESSURE_SCENARIOS}
    valid_pressure = [
        item
        for item in bundle.pressure_tests
        if item.input_bundle_sha256 == current_bundle_hash
        and item.scenario_id in allowed_scenarios
        and item.catalogue_version == "1.0"
    ]
    invalid_pressure = [
        item
        for item in bundle.pressure_tests
        if item.input_bundle_sha256 != current_bundle_hash
        or item.scenario_id not in allowed_scenarios
        or item.catalogue_version != "1.0"
    ]
    passing_pressure = [item for item in valid_pressure if item.passed]
    failing_pressure = [
        item for item in valid_pressure if not item.passed
    ] + invalid_pressure
    pressure_integrity_defects: list[str] = []
    if bundle.pressure_tests:
        from .mit_arbiter_pressure import run_mit_arbiter_pressure_tests

        core_bundle = bundle.model_copy(deep=True)
        core_bundle.pressure_tests = []
        external_flags = {item.external_customer_record_used for item in valid_pressure}
        external_record_used = (
            next(iter(external_flags)) if len(external_flags) == 1 else False
        )
        if len(external_flags) != 1:
            pressure_integrity_defects.append(
                "Pressure-test results disagree on external-record provenance."
            )
        recomputed = {
            item.scenario_id: item
            for item in run_mit_arbiter_pressure_tests(
                core_bundle,
                external_customer_record_used=external_record_used,
            )
        }
        supplied = {item.scenario_id: item for item in valid_pressure}
        if len(valid_pressure) != len(recomputed):
            pressure_integrity_defects.append(
                "Pressure-test result count does not match the v1 catalogue."
            )
        if set(recomputed) != set(supplied):
            pressure_integrity_defects.append(
                "Pressure-test results do not contain the complete v1 scenario set."
            )
        for scenario_id in sorted(set(recomputed) & set(supplied)):
            expected_result = recomputed[scenario_id]
            actual_result = supplied[scenario_id]
            for field in (
                "passed",
                "input_bundle_sha256",
                "expected_outcomes",
                "actual_outcomes",
                "evidence_refs",
                "defects",
                "external_customer_record_used",
            ):
                if getattr(actual_result, field) != getattr(expected_result, field):
                    pressure_integrity_defects.append(
                        f"Pressure-test result '{scenario_id}' has a mismatched "
                        f"{field}."
                    )
    pressure_evidence = [
        _evidence(
            "pressure_test",
            item.id,
            "result",
            item.model_dump(mode="json"),
        )
        for item in bundle.pressure_tests
    ]
    if pressure_integrity_defects:
        pressure_evidence.append(
            _evidence(
                "pressure_test_integrity",
                bundle.system_id,
                "defects",
                pressure_integrity_defects,
            )
        )
    checks.append(
        _check(
            key="pressure_test_results",
            label="Pressure-test results cover multi-agent failure modes",
            dimension="pressure",
            grade=(
                EvidenceGrade.CONTRADICTED
                if failing_pressure or pressure_integrity_defects
                else EvidenceGrade.DOCUMENTED
                if passing_pressure
                else EvidenceGrade.ABSENT
            ),
            rationale=(
                "All deterministic pressure results match a fresh v1 execution."
                if passing_pressure
                and not failing_pressure
                and not pressure_integrity_defects
                else "One or more pressure tests failed or do not match a fresh execution."
            ),
            evidence=pressure_evidence,
            required_records=["pressure_test_record"],
            recommendation="Run and retain pressure-test results for the current bundle.",
        )
    )

    supplied_signals = list(bundle.collusion_signals)
    derived_signals = _derived_collusion_signals(bundle)
    signals_by_id = {item.id: item for item in supplied_signals + derived_signals}
    collusion_signals = list(signals_by_id.values())
    if collusion_signals:
        checks.append(
            _check(
                key="collusion_risk_signals",
                label="Collusion-risk patterns identify a human escalation route",
                dimension="pressure",
                grade=(
                    EvidenceGrade.DOCUMENTED
                    if all(
                        item.severity == "informational"
                        or (
                            item.escalation_role
                            and item.escalation_deadline is not None
                        )
                        for item in collusion_signals
                    )
                    else EvidenceGrade.ASSERTED
                ),
                rationale=("Every medium or high signal has a human escalation field."),
                evidence=[
                    _evidence(
                        "collusion_signal",
                        item.id,
                        "signal",
                        item.model_dump(mode="json"),
                    )
                    for item in collusion_signals
                ],
                required_records=["collusion_risk_signal"],
                recommendation="Review the signal against independent evidence and retain the disposition.",
            )
        )

    counts = Counter(item.grade for item in checks)
    warnings: list[str] = []
    if not bundle.handoffs:
        warnings.append("No handoff envelopes were supplied.")
    if not bundle.responsibility_chains:
        warnings.append("No responsibility-chain records were supplied.")
    if not bundle.control_events:
        warnings.append("No control-event or exercise records were supplied.")
    if collusion_signals:
        warnings.append(
            f"{len(collusion_signals)} collusion-risk signal(s) require human review; "
            "none proves intent."
        )
    evidence_requests = list(
        dict.fromkeys(
            request
            for item in checks
            if item.grade
            in {
                EvidenceGrade.ABSENT,
                EvidenceGrade.ASSERTED,
                EvidenceGrade.CONTRADICTED,
                EvidenceGrade.NOT_ASSESSABLE,
            }
            for request in item.required_records
        )
    )
    return MitArbiterAssessmentReport(
        generated_at=datetime.now(UTC),
        system_id=bundle.system_id,
        system_name=bundle.system_name,
        bundle_version=bundle.bundle_version,
        bundle_sha256=bundle_sha256(bundle),
        summary=MitArbiterSummary(
            check_count=len(checks),
            documented_count=counts[EvidenceGrade.DOCUMENTED],
            asserted_count=counts[EvidenceGrade.ASSERTED],
            absent_count=counts[EvidenceGrade.ABSENT],
            operationally_evidenced_count=counts[EvidenceGrade.OPERATIONALLY_EVIDENCED],
            contradicted_count=counts[EvidenceGrade.CONTRADICTED],
            not_assessable_count=counts[EvidenceGrade.NOT_ASSESSABLE],
            collusion_signal_count=len(collusion_signals),
            human_escalation_count=sum(
                item.disposition == "human_escalation" for item in collusion_signals
            ),
        ),
        checks=checks,
        collusion_signals=collusion_signals,
        warnings=warnings,
        evidence_requests=evidence_requests,
        disclaimer=DISCLAIMER,
    )


from .mit_arbiter_monitor import compare_mit_arbiter_bundles  # noqa: F401
from .mit_arbiter_pressure import (  # noqa: F401
    PRESSURE_BOUNDARY,
    PRESSURE_SCENARIOS,
    run_mit_arbiter_pressure_tests,
)
