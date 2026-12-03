from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

Capability = Literal["review", "monitor", "exit_assurance"]
SuiteMode = Literal[
    "commitment",
    "recursive-freedom",
    "ai-revisability",
    "evidence-pack",
    "ai-change-monitor",
    "ai-exit-assurance",
]

CAPABILITY_LABELS: dict[Capability, str] = {
    "review": "Review",
    "monitor": "Monitor",
    "exit_assurance": "Exit Assurance",
}

MODE_CAPABILITIES: dict[SuiteMode, Capability] = {
    "commitment": "review",
    "recursive-freedom": "review",
    "ai-revisability": "review",
    "evidence-pack": "review",
    "ai-change-monitor": "monitor",
    "ai-exit-assurance": "exit_assurance",
}

PLAN_MODES: dict[str, tuple[SuiteMode, ...]] = {
    "trial": ("commitment", "recursive-freedom"),
    "starter": ("commitment", "recursive-freedom"),
    "founding-team": ("commitment", "recursive-freedom"),
    "ai-founding-team": ("ai-revisability", "evidence-pack"),
    "ai-professional": (
        "ai-revisability",
        "evidence-pack",
        "ai-change-monitor",
    ),
    "ai-assurance": (
        "ai-revisability",
        "evidence-pack",
        "ai-change-monitor",
        "ai-exit-assurance",
    ),
    "pro": ("commitment", "recursive-freedom"),
    "enterprise": (
        "commitment",
        "recursive-freedom",
        "ai-revisability",
        "evidence-pack",
        "ai-change-monitor",
        "ai-exit-assurance",
    ),
}

PLAN_LIMITS: dict[str, int] = {
    "trial": 5,
    "starter": 25,
    "founding-team": 100,
    "ai-founding-team": 100,
    "ai-professional": 300,
    "ai-assurance": 600,
    "pro": 150,
    "enterprise": 10_000,
}

PLAN_CAPABILITIES: dict[str, tuple[Capability, ...]] = {
    "trial": ("review",),
    "starter": ("review",),
    "founding-team": ("review",),
    "ai-founding-team": ("review",),
    "ai-professional": ("review", "monitor"),
    "ai-assurance": ("review", "monitor", "exit_assurance"),
    "pro": ("review",),
    "enterprise": ("review", "monitor", "exit_assurance"),
}

PLAN_MONITOR_SOURCE_LIMITS: dict[str, int] = {
    "trial": 0,
    "starter": 0,
    "founding-team": 0,
    "ai-founding-team": 0,
    "ai-professional": 50,
    "ai-assurance": 150,
    "pro": 0,
    "enterprise": 1_000,
}

PLAN_EXIT_ASSESSMENT_LIMITS: dict[str, int] = {
    "trial": 0,
    "starter": 0,
    "founding-team": 0,
    "ai-founding-team": 0,
    "ai-professional": 0,
    "ai-assurance": 5,
    "pro": 0,
    "enterprise": 100,
}


class SuiteCapabilities(BaseModel):
    plan: str
    capabilities: list[Capability]
    modes: list[SuiteMode]
    monitor_source_limit: int = Field(ge=0)
    exit_assessment_limit: int = Field(ge=0)
    legacy_ai_capabilities: bool
    governance_scopes: list[str]
    multi_agent_module: bool


def capabilities_for_plan(plan: str) -> tuple[Capability, ...]:
    return PLAN_CAPABILITIES.get(plan, ())


def plan_has_capability(plan: str, capability: Capability) -> bool:
    return capability in capabilities_for_plan(plan)


def mode_capability(mode: SuiteMode) -> Capability:
    return MODE_CAPABILITIES[mode]


def plan_allows_mode(plan: str, mode: SuiteMode) -> bool:
    return mode in PLAN_MODES.get(plan, ())


def suite_capabilities(plan: str) -> SuiteCapabilities:
    capabilities = capabilities_for_plan(plan)
    modes = list(PLAN_MODES.get(plan, ()))
    return SuiteCapabilities(
        plan=plan,
        capabilities=list(capabilities),
        modes=modes,
        monitor_source_limit=PLAN_MONITOR_SOURCE_LIMITS.get(plan, 0),
        exit_assessment_limit=PLAN_EXIT_ASSESSMENT_LIMITS.get(plan, 0),
        legacy_ai_capabilities=plan == "ai-founding-team",
        governance_scopes=[
            "single_system",
            "vendor_portfolio",
            "multi_agent",
        ],
        multi_agent_module=bool(capabilities),
    )
