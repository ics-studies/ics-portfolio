from __future__ import annotations

import json
from pathlib import Path

from esg_commitment_audit.api import audit_bytes, audit_revisability_bytes
from esg_commitment_audit.core_bridge import commitment_to_core, revisability_to_core
from ics_cre_os.audit import PortableAuditRecord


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
