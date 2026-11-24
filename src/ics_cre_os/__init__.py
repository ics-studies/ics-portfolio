"""Reference implementation of the CRE-OS shared audit core."""

from .audit import ControlFinding, PortableAuditRecord
from .crcsp import CandidateAction, ContextKind, CRCSPSolver, Decision
from .metrics import (
    CRVVector,
    CSIAResult,
    MBCLAssessment,
    MBCLResult,
    agency_diversity,
    energy_utilization,
    evaluate_cdi,
    evaluate_crv,
    evaluate_csia,
    evaluate_mbcl,
    evaluate_rfd_capacity,
    evaluate_ucs_research_score,
    evaluate_ucs_structured,
    information_processing,
    rfd_delta,
)
from .models import (
    EvidenceGrade,
    EvidenceRecord,
    EvidenceSpan,
    MetricResult,
    SourceRef,
    UncertaintyInterval,
)
from .ndss import NDSS, DecisionBrief
from .registry import FRLS, GovernanceLayer, RuntimeLayer
from .sstp import Scenario, ScenarioResult, ScenarioType, StressTestEngine
from .version import SemVer
from .vgt import ChangeKind, VersionEntry, VersionRegistry

__all__ = [
    "FRLS",
    "NDSS",
    "CRCSPSolver",
    "CRVVector",
    "CSIAResult",
    "CandidateAction",
    "ChangeKind",
    "ContextKind",
    "ControlFinding",
    "Decision",
    "DecisionBrief",
    "EvidenceGrade",
    "EvidenceRecord",
    "EvidenceSpan",
    "GovernanceLayer",
    "MBCLAssessment",
    "MBCLResult",
    "MetricResult",
    "PortableAuditRecord",
    "RuntimeLayer",
    "Scenario",
    "ScenarioResult",
    "ScenarioType",
    "SemVer",
    "SourceRef",
    "StressTestEngine",
    "UncertaintyInterval",
    "VersionEntry",
    "VersionRegistry",
    "agency_diversity",
    "energy_utilization",
    "evaluate_cdi",
    "evaluate_crv",
    "evaluate_csia",
    "evaluate_mbcl",
    "evaluate_rfd_capacity",
    "evaluate_ucs_research_score",
    "evaluate_ucs_structured",
    "information_processing",
    "rfd_delta",
]

__version__ = "0.1.0"
