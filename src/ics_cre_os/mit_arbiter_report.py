from __future__ import annotations

import json

from .mit_arbiter_models import (
    MitArbiterAssessmentReport,
    MitArbiterChangeReport,
    PressureTestRecord,
)


def render_mit_arbiter_json(report: MitArbiterAssessmentReport) -> str:
    return json.dumps(report.model_dump(mode="json"), ensure_ascii=False, indent=2)


def render_mit_arbiter_markdown(report: MitArbiterAssessmentReport) -> str:
    lines = [
        "# MIT-Arbiter Assessment",
        "",
        f"- System: {report.system_name} (`{report.system_id}`)",
        f"- Bundle version: `{report.bundle_version}`",
        f"- Bundle SHA-256: `{report.bundle_sha256}`",
        f"- Generated: {report.generated_at.isoformat()}",
        "",
        "## Evidence summary",
        "",
        f"- Checks: {report.summary.check_count}",
        f"- Documented: {report.summary.documented_count}",
        f"- Asserted: {report.summary.asserted_count}",
        f"- Absent: {report.summary.absent_count}",
        f"- Operationally evidenced proposals: {report.summary.operationally_evidenced_count}",
        f"- Contradicted: {report.summary.contradicted_count}",
        f"- Not assessable: {report.summary.not_assessable_count}",
        f"- Collusion-risk signals: {report.summary.collusion_signal_count}",
        f"- Human escalations: {report.summary.human_escalation_count}",
        "",
        "## Controls",
        "",
        "| Dimension | Control | Grade | Human confirmation | Evidence |",
        "|---|---|---|---|---|",
    ]
    for item in report.checks:
        evidence = item.evidence[0].excerpt if item.evidence else "—"
        escaped_evidence = evidence.replace("|", "\\|")[:240]
        lines.append(
            f"| {item.dimension} | {item.label} | `{item.grade.value}` | "
            f"{'required' if item.requires_human_confirmation else 'no'} | "
            f"{escaped_evidence} |"
        )
    if report.collusion_signals:
        lines.extend(
            [
                "",
                "## Collusion-risk signals",
                "",
                "| Rule | Severity | Disposition | Human owner | Evidence |",
                "|---|---|---|---|---|",
            ]
        )
        for item in report.collusion_signals:
            escaped_summary = item.evidence_summary.replace("|", "\\|")
            lines.append(
                f"| `{item.rule_id}` | {item.severity} | {item.disposition} | "
                f"{item.escalation_role or '—'} | "
                f"{escaped_summary} |"
            )
    if report.warnings:
        lines.extend(["", "## Warnings", ""])
        lines.extend(f"- {item}" for item in report.warnings)
    if report.evidence_requests:
        lines.extend(["", "## Evidence requests", ""])
        lines.extend(f"- {item}" for item in report.evidence_requests)
    lines.extend(["", "## Claim boundary", "", report.disclaimer, ""])
    return "\n".join(lines)


def render_mit_arbiter_change_json(report: MitArbiterChangeReport) -> str:
    return json.dumps(report.model_dump(mode="json"), ensure_ascii=False, indent=2)


def render_mit_arbiter_change_markdown(report: MitArbiterChangeReport) -> str:
    lines = [
        "# MIT-Arbiter Change Monitor",
        "",
        f"- System: `{report.system_id}`",
        f"- Previous bundle: `{report.previous_bundle_version}`",
        f"- Current bundle: `{report.current_bundle_version}`",
        f"- Changes: {report.change_count}",
        f"- High materiality: {report.high_materiality_count}",
        "",
        "| Category | Type | Record | Materiality | Summary |",
        "|---|---|---|---|---|",
    ]
    for item in report.changes:
        lines.append(
            f"| {item.category} | {item.change_type} | `{item.record_id}` | "
            f"{item.materiality} | {item.summary} |"
        )
    lines.extend(["", "## Claim boundary", "", report.disclaimer, ""])
    return "\n".join(lines)


def render_pressure_tests_json(results: list[PressureTestRecord]) -> str:
    return json.dumps(
        {
            "report_type": "mit-arbiter-pressure-tests",
            "scenario_count": len(results),
            "passed_count": sum(item.passed for item in results),
            "failed_count": sum(not item.passed for item in results),
            "results": [item.model_dump(mode="json") for item in results],
            "claim_boundary": (
                "Pressure tests assess deterministic governance records. They are "
                "not penetration tests or live multi-agent safety evaluations."
            ),
        },
        ensure_ascii=False,
        indent=2,
    )
