from __future__ import annotations

import json
from importlib.resources import files

from jinja2 import Environment, FileSystemLoader

from .exit_assurance_models import ExitAssuranceReport


def exit_assurance_report_to_dict(report: ExitAssuranceReport) -> dict:
    return report.model_dump(mode="json")


def render_exit_assurance_json(report: ExitAssuranceReport) -> str:
    return json.dumps(
        exit_assurance_report_to_dict(report),
        ensure_ascii=False,
        indent=2,
    )


def _escape_table(value: object) -> str:
    return str(value).replace("|", "\\|").replace("\n", " ")


def render_exit_assurance_markdown(report: ExitAssuranceReport) -> str:
    lines = [
        "# AI Exit Assurance",
        "",
        f"- Organization: {report.organization}",
        f"- Vendor: {report.vendor}",
        f"- Service: {report.service}",
        f"- Reviewed: {report.reviewed_at.isoformat()}",
        f"- Scope: `{report.scope}` ({report.scope_label})",
        f"- Generated: {report.generated_at.isoformat()}",
        "",
        "## Evidence summary",
        "",
        f"- Controls: {report.summary.control_count}",
        f"- Documented: {report.summary.documented_count}",
        f"- Asserted only: {report.summary.asserted_count}",
        f"- Absent: {report.summary.absent_count}",
        f"- Operationally evidenced: {report.summary.operationally_evidenced_count}",
        f"- Independently verified: {report.summary.independently_verified_count}",
        f"- High-priority written-only or weaker: {report.summary.written_only_high_priority_count}",
        "",
        "## Dimension coverage",
        "",
        "| Dimension | Controls | Operational | Independent | Written only | Absent |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for dimension in report.dimensions:
        lines.append(
            f"| {_escape_table(dimension.label)} | {dimension.control_count} | "
            f"{dimension.operationally_evidenced_count} | "
            f"{dimension.independently_verified_count} | "
            f"{dimension.documented_only_count} | {dimension.absent_count} |"
        )

    lines.extend(
        [
            "",
            "## Exit controls",
            "",
            "| Dimension | Control | Grade | Evidence | Artifacts |",
            "|---|---|---|---|---|",
        ]
    )
    for control in report.controls:
        source = (
            control.written_evidence[0].excerpt if control.written_evidence else "—"
        )
        lines.append(
            f"| {_escape_table(control.dimension)} | "
            f"{_escape_table(control.label)} | `{control.grade.value}` | "
            f"{_escape_table(source)} | "
            f"{_escape_table(', '.join(control.supporting_artifacts) or '—')} |"
        )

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


def render_exit_assurance_html(report: ExitAssuranceReport) -> str:
    template = _template_environment().get_template("exit_assurance_report.html.j2")
    return template.render(report=report)
