from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from .models import EvidenceGrade
from .serialization import to_jsonable
from .version import SemVer


@dataclass(frozen=True)
class ControlFinding:
    key: str
    label: str
    dimension: str
    grade: EvidenceGrade
    evidence_ids: tuple[str, ...] = ()
    human_confirmed: bool = False
    required_artifacts: tuple[str, ...] = ()
    recommendation: str = ""

    def validate(self) -> None:
        if (
            self.grade
            in {
                EvidenceGrade.DOCUMENTED,
                EvidenceGrade.OPERATIONALLY_EVIDENCED,
                EvidenceGrade.INDEPENDENTLY_VERIFIED,
            }
            and not self.evidence_ids
        ):
            raise ValueError(f"{self.key}: positive grade requires evidence")
        if (
            self.grade
            in {
                EvidenceGrade.OPERATIONALLY_EVIDENCED,
                EvidenceGrade.INDEPENDENTLY_VERIFIED,
            }
            and not self.human_confirmed
        ):
            raise ValueError(f"{self.key}: E3/E4 requires human confirmation")


@dataclass(frozen=True)
class PortableAuditRecord:
    product_id: str
    product_version: str
    methodology_version: str
    mode: str
    profile: str
    generated_at: datetime
    subject_sha256: str
    controls: tuple[ControlFinding, ...]
    warnings: tuple[str, ...] = ()
    claim_boundary: str = ""
    schema_version: str = "1.0.0"

    def __post_init__(self) -> None:
        SemVer.parse(self.product_version)
        SemVer.parse(self.schema_version)
        if not self.product_id.strip():
            raise ValueError("product_id is required")
        if not self.controls:
            raise ValueError("at least one control finding is required")
        for control in self.controls:
            control.validate()

    def to_dict(self) -> dict[str, object]:
        return to_jsonable(self)
