from __future__ import annotations

from typing import Any

from ics_cre_os.audit import (
    ControlFinding,
    PortableAuditRecord,
    compare_audits,
)
from ics_cre_os.models import EvidenceGrade

from .models import AuditReport, CheckStatus
from .revisability_models import RevisabilityReport


def revisability_to_core(report: RevisabilityReport) -> PortableAuditRecord:
    controls: list[ControlFinding] = []
    for dimension in report.dimensions:
        for check in dimension.checks:
            controls.append(
                ControlFinding(
                    key=check.key,
                    label=check.label,
                    dimension=dimension.key,
                    grade=EvidenceGrade(check.grade.value),
                    evidence_ids=tuple(span.block_id for span in check.evidence),
                    required_artifacts=tuple(check.required_artifacts),
                    recommendation=check.recommendation,
                )
            )
    return PortableAuditRecord(
        product_id="ai-revisability",
        product_version=report.report_version,
        methodology_version=report.methodology_version,
        mode="document",
        profile=report.profile,
        generated_at=report.generated_at,
        subject_sha256=report.document.sha256,
        controls=tuple(controls),
        warnings=tuple(report.warnings),
        claim_boundary=report.disclaimer,
    )


def commitment_to_core(report: AuditReport) -> PortableAuditRecord:
    controls: list[ControlFinding] = []
    for commitment in report.commitments:
        for dimension in commitment.dimensions:
            for check in dimension.checks:
                grade = {
                    CheckStatus.PRESENT: EvidenceGrade.DOCUMENTED,
                    CheckStatus.PARTIAL: EvidenceGrade.ASSERTED,
                    CheckStatus.MISSING: EvidenceGrade.ABSENT,
                }[check.status]
                controls.append(
                    ControlFinding(
                        key=f"{commitment.commitment_id}.{dimension.key}.{check.key}",
                        label=check.label,
                        dimension=dimension.key,
                        grade=grade,
                        evidence_ids=tuple(span.block_id for span in check.evidence),
                        recommendation=check.note,
                    )
                )
    return PortableAuditRecord(
        product_id="esg-commitment",
        product_version=report.report_version,
        methodology_version=report.methodology_version,
        mode="commitment",
        profile="commitment",
        generated_at=report.generated_at,
        subject_sha256=report.document.sha256,
        controls=tuple(controls),
        warnings=tuple(report.summary.document_warnings),
        claim_boundary=report.disclaimer,
    )


def with_core_record(
    payload: dict[str, Any],
    record: PortableAuditRecord,
) -> dict[str, Any]:
    enriched = dict(payload)
    enriched["cre_record"] = record.to_dict()
    return enriched


def with_revisability_version_core(
    payload: dict[str, Any],
    previous: RevisabilityReport,
    current: RevisabilityReport,
) -> dict[str, Any]:
    previous_record = revisability_to_core(previous)
    current_record = revisability_to_core(current)
    enriched = dict(payload)
    enriched["cre_records"] = {
        "previous": previous_record.to_dict(),
        "current": current_record.to_dict(),
    }
    enriched["cre_change"] = compare_audits(
        previous_record,
        current_record,
    ).to_dict()
    return enriched
