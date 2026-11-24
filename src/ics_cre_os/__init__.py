"""Reference implementation of the CRE-OS shared audit core."""

from .audit import (
    AuditChangeReport,
    ChangeDirection,
    ChangeType,
    ControlChange,
    ControlFinding,
    PortableAuditRecord,
    compare_audits,
)
from .crcsp import CandidateAction, ContextKind, CRCSPSolver, Decision, RedlineFinding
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
from .rules import (
    INDICATORS,
    IndicatorDescriptor,
    RuleDefinition,
    RuleRegistry,
    RuleStatus,
)
from .sstp import (
    Scenario,
    ScenarioRegistry,
    ScenarioResult,
    ScenarioType,
    StressTestEngine,
    standard_scenarios,
)
from .version import SemVer
from .vgt import ChangeKind, VersionEntry, VersionRegistry

__all__ = [
    "FRLS",
    "INDICATORS",
    "NDSS",
    "AuditChangeReport",
    "CRCSPSolver",
    "CRVVector",
    "CSIAResult",
    "CandidateAction",
    "ChangeDirection",
    "ChangeKind",
    "ChangeType",
    "ContextKind",
    "ControlChange",
    "ControlFinding",
    "Decision",
    "DecisionBrief",
    "EvidenceGrade",
    "EvidenceRecord",
    "EvidenceSpan",
    "GovernanceLayer",
    "IndicatorDescriptor",
    "MBCLAssessment",
    "MBCLResult",
    "MetricResult",
    "PortableAuditRecord",
    "RedlineFinding",
    "RuleDefinition",
    "RuleRegistry",
    "RuleStatus",
    "RuntimeLayer",
    "Scenario",
    "ScenarioRegistry",
    "ScenarioResult",
    "ScenarioType",
    "SemVer",
    "SourceRef",
    "StressTestEngine",
    "UncertaintyInterval",
    "VersionEntry",
    "VersionRegistry",
    "agency_diversity",
    "compare_audits",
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
    "standard_scenarios",
]

__version__ = "0.1.0"
