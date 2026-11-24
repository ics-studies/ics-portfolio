from __future__ import annotations

import json
from datetime import UTC, datetime, timedelta
from pathlib import Path

from esg_commitment_audit.api import audit_bytes, audit_revisability_bytes
from esg_commitment_audit.core_bridge import commitment_to_core, revisability_to_core
from ics_cre_os.audit import (
    ChangeDirection,
    ChangeType,
    ControlFinding,
    PortableAuditRecord,
    compare_audits,
)
from ics_cre_os.models import EvidenceGrade


def test_ai_report_converts_to_portable_cre_record() -> None:
    path = Path("examples/revisability_strong_policy.md")
    report = audit_revisability_bytes(path.read_bytes(), path.name)
    portable = revisability_to_core(report)
    assert isinstance(portable, PortableAuditRecord)
    assert portable.product_id == "ai-revisability"
    assert len(portable.controls) == report.summary.check_count
    assert all(
        control.evidence_ids
        for control in portable.controls
        if control.grade.value == "documented"
    )
    json.dumps(portable.to_dict(), ensure_ascii=False)


def test_esg_report_converts_to_portable_cre_record() -> None:
    path = Path("examples/strong_commitment.txt")
    report = audit_bytes(path.read_bytes(), path.name)
    portable = commitment_to_core(report)
    assert portable.product_id == "esg-commitment"
    assert portable.controls
    assert all(
        control.evidence_ids
        for control in portable.controls
        if control.grade.value == "documented"
    )
    json.dumps(portable.to_dict(), ensure_ascii=False)


def test_portable_records_support_change_review() -> None:
    now = datetime.now(UTC)
    previous = PortableAuditRecord(
        product_id="ai-revisability",
        product_version="0.6.2",
        methodology_version="v1",
        mode="document",
        profile="general",
        generated_at=now,
        subject_sha256="hash",
        controls=(
            ControlFinding(
                "rollback",
                "Rollback",
                "rollback",
                EvidenceGrade.DOCUMENTED,
                evidence_ids=("old",),
            ),
        ),
    )
    current = PortableAuditRecord(
        product_id="ai-revisability",
        product_version="0.6.2",
        methodology_version="v1",
        mode="document",
        profile="general",
        generated_at=now + timedelta(days=1),
        subject_sha256="hash",
        controls=(
            ControlFinding(
                "rollback",
                "Rollback",
                "rollback",
                EvidenceGrade.OPERATIONALLY_EVIDENCED,
                evidence_ids=("new",),
                human_confirmed=True,
            ),
        ),
    )
    report = compare_audits(previous, current)
    assert report.changes[0].change_type == ChangeType.MODIFIED
    assert report.changes[0].direction == ChangeDirection.IMPROVED
    assert report.changes[0].evidence_added == ("new",)
    assert report.changes[0].evidence_removed == ("old",)

    restored = PortableAuditRecord.from_dict(current.to_dict())
    assert restored == current
