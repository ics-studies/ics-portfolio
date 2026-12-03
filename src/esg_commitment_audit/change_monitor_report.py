from __future__ import annotations

import json
from importlib.resources import files

from jinja2 import Environment, FileSystemLoader

from .change_monitor_models import (
    CHANGE_CATEGORY_LABELS,
    AIChangeMonitorReport,
    MonitorStatementChange,
)


def change_monitor_report_to_dict(report: AIChangeMonitorReport) -> dict:
    return report.model_dump(mode="json")


def render_change_monitor_json(report: AIChangeMonitorReport) -> str:
    return json.dumps(
        change_monitor_report_to_dict(report),
        ensure_ascii=False,
        indent=2,
    )


def _source_label(change: MonitorStatementChange) -> str:
    evidence = change.current or change.previous
    if evidence is None:
        return "N/A"
    if evidence.page_number:
        return f"p.{evidence.page_number}, paragraph {evidence.paragraph_index}"
    return f"paragraph {evidence.paragraph_index}"


def _change_text(change: MonitorStatementChange) -> str:
    if change.change_type == "removed":
        return change.previous.text if change.previous else ""
    if change.change_type == "added":
        return change.current.text if change.current else ""
    previous = change.previous.text if change.previous else ""
    current = change.current.text if change.current else ""
    return f"Previous: {previous} → Current: {current}"


def _escape_table(value: object) -> str:
    return str(value).replace("|", "\\|").replace("\n", " ")


def render_change_monitor_markdown(report: AIChangeMonitorReport) -> str:
    lines = [
        "# AI Alignment Revisability Change Monitor",
        "",
        f"- Source: {report.source_label} (`{report.source_id}`)",
        f"- Previous: `{report.previous.filename}`",
        f"  - SHA-256: `{report.previous.sha256}`",
        f"- Current: `{report.current.filename}`",
        f"  - SHA-256: `{report.current.sha256}`",
        f"- Generated: {report.generated_at.isoformat()}",
        f"- Profile: `{report.profile}`",
        f"- Scope: `{report.scope}` ({report.scope_label})",
        "",
        "## Change summary",
        "",
        f"- Statement changes: {report.summary.statement_change_count}",
        f"- High-materiality changes: {report.summary.high_materiality_count}",
        f"- Change categories: {report.summary.category_count}",
        f"- Affected controls: {report.summary.affected_control_count}",
        f"- Added: {report.summary.added_count}",
        f"- Removed: {report.summary.removed_count}",
        f"- Modified: {report.summary.modified_count}",
        "",
        "## Statement changes",
        "",
        "| Type | Materiality | Categories | Affected controls | Source | Text |",
        "|---|---|---|---|---|---|",
    ]
    for change in report.changes:
        categories = ", ".join(
            CHANGE_CATEGORY_LABELS[item] for item in change.categories
        )
        lines.append(
            f"| `{change.change_type}` | `{change.materiality}` | "
            f"{_escape_table(categories or '—')} | "
            f"{_escape_table(', '.join(change.affected_controls) or '—')} | "
            f"{_escape_table(_source_label(change))} | "
            f"{_escape_table(_change_text(change))} |"
        )
    if not report.changes:
        lines.append("| No reviewable change | — | — | — | — | — |")

    lines.extend(
        [
            "",
            "## Affected review controls",
            "",
            *(f"- `{item}`" for item in report.affected_controls),
        ]
    )
    if not report.affected_controls:
        lines.append("- No affected control mapped.")

    if report.warnings:
        lines.extend(["", "## Warnings", ""])
        lines.extend(f"- {item}" for item in report.warnings)

    if report.evidence_requests:
        lines.extend(["", "## Evidence requests", ""])
        lines.extend(f"- {item}" for item in report.evidence_requests)

    lines.extend(["", "## Claim boundary", "", report.disclaimer, ""])
    return "\n".join(lines)


def _template_environment() -> Environment:
    template_dir = files("esg_commitment_audit").joinpath("resources/templates")
    return Environment(
        loader=FileSystemLoader(str(template_dir)),
        autoescape=True,
    )


def render_change_monitor_html(report: AIChangeMonitorReport) -> str:
    template = _template_environment().get_template("change_monitor_report.html.j2")
    return template.render(
        report=report,
        category_labels=CHANGE_CATEGORY_LABELS,
    )
