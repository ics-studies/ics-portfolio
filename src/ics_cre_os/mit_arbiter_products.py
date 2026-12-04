"""Strict product adapters for the shared MIT-Arbiter governance module."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

MitArbiterScope = Literal["single_system", "vendor_portfolio", "multi_agent"]

_SUPPORTED_SCOPES: frozenset[str] = frozenset(
    {"single_system", "vendor_portfolio", "multi_agent"}
)


@dataclass(frozen=True, slots=True)
class MitArbiterProductAdapter:
    product_id: str
    display_name: str
    domain_label: str
    supported_scopes: tuple[MitArbiterScope, ...]
    default_scope: MitArbiterScope
    record_examples: tuple[str, ...]
    claim_boundary: str
    commercial_route: str
    api_key_family: str | None = None

    def __post_init__(self) -> None:
        required_text = {
            "product_id": self.product_id,
            "display_name": self.display_name,
            "domain_label": self.domain_label,
            "claim_boundary": self.claim_boundary,
            "commercial_route": self.commercial_route,
        }
        for field_name, value in required_text.items():
            if not value.strip():
                raise ValueError(f"{field_name} must not be empty")
        if not self.supported_scopes:
            raise ValueError("supported_scopes must not be empty")
        if len(set(self.supported_scopes)) != len(self.supported_scopes):
            raise ValueError("supported_scopes must not contain duplicates")
        if not set(self.supported_scopes) <= _SUPPORTED_SCOPES:
            raise ValueError("supported_scopes contains an unknown governance scope")
        if self.default_scope not in self.supported_scopes:
            raise ValueError("default_scope must be one of supported_scopes")
        if not self.record_examples:
            raise ValueError("record_examples must not be empty")
        if self.api_key_family is not None and not self.api_key_family.strip():
            raise ValueError("api_key_family must be non-empty when provided")

    def as_dict(self) -> dict[str, object]:
        return {
            "product_id": self.product_id,
            "display_name": self.display_name,
            "domain_label": self.domain_label,
            "supported_scopes": list(self.supported_scopes),
            "default_scope": self.default_scope,
            "record_examples": list(self.record_examples),
            "claim_boundary": self.claim_boundary,
            "commercial_route": self.commercial_route,
            "api_key_family": self.api_key_family,
        }


_PRODUCTS: tuple[MitArbiterProductAdapter, ...] = (
    MitArbiterProductAdapter(
        product_id="ai-alignment-revisability-audit",
        display_name="AI Alignment Revisability Audit",
        domain_label="AI alignment, oversight and exit assurance",
        supported_scopes=("single_system", "vendor_portfolio", "multi_agent"),
        default_scope="multi_agent",
        record_examples=(
            "Agent authority and delegation graph",
            "Human approval, dissent and exception record",
            "Stop, credential-revocation and rollback exercise",
        ),
        claim_boundary=(
            "The module evaluates governance records. It does not run, control "
            "or penetrate an AI system, and it does not prove alignment or safety."
        ),
        commercial_route=(
            "Included in the existing Review, Monitor and Exit Assurance plan ladder; "
            "no separate MIT-Arbiter checkout item."
        ),
        api_key_family="ai_live_",
    ),
    MitArbiterProductAdapter(
        product_id="esg-commitment-audit",
        display_name="ESG Commitment Audit",
        domain_label="ESG evidence collection and assurance preparation",
        supported_scopes=("single_system", "vendor_portfolio", "multi_agent"),
        default_scope="multi_agent",
        record_examples=(
            "Evidence collector and reviewer delegation",
            "Cross-section handoff with source and conflict status",
            "Assurance exception and human escalation record",
        ),
        claim_boundary=(
            "The module reviews multi-agent governance records supporting ESG "
            "evidence work. It does not verify the sustainability performance itself."
        ),
        commercial_route=(
            "Included in the existing ESG Commitment Audit entitlement; expanded "
            "assurance and institutional services remain separately contracted."
        ),
        api_key_family="esg_live_",
    ),
    MitArbiterProductAdapter(
        product_id="cre-os",
        display_name="CRE-OS",
        domain_label="Shared governance-record reference platform",
        supported_scopes=("single_system", "vendor_portfolio", "multi_agent"),
        default_scope="multi_agent",
        record_examples=(
            "Authority graph record",
            "Collaboration protocol registry",
            "Pressure-test catalogue result",
        ),
        claim_boundary=(
            "CRE-OS provides deterministic record evaluation. It is not a live "
            "agent runtime, enforcement engine or safety certification authority."
        ),
        commercial_route=(
            "Open reference platform; commercial integrations, private extensions, "
            "retained evidence and support are contracted separately."
        ),
    ),
    MitArbiterProductAdapter(
        product_id="ds-eos",
        display_name="DS-EOS",
        domain_label="Decision support under deep uncertainty",
        supported_scopes=("single_system", "vendor_portfolio", "multi_agent"),
        default_scope="multi_agent",
        record_examples=(
            "Mission-analysis agent handoff",
            "Scientific review and institutional approval chain",
            "Irreversible-decision escalation and rollback record",
        ),
        claim_boundary=(
            "The module evaluates decision-governance records. It does not decide "
            "the substantive mission question or certify an irreversible action."
        ),
        commercial_route=(
            "Included in institutional pilots, annual licences and contracted "
            "decision-support services."
        ),
    ),
    MitArbiterProductAdapter(
        product_id="fcp-stack",
        display_name="FCP-Stack",
        domain_label="First-contact signal review and response coordination",
        supported_scopes=("single_system", "vendor_portfolio", "multi_agent"),
        default_scope="multi_agent",
        record_examples=(
            "Multi-institution signal review handoff",
            "Translation and interpretation responsibility chain",
            "Escalation, manual takeover and response exercise record",
        ),
        claim_boundary=(
            "The module evaluates coordination records for first-contact exercises. "
            "It does not detect extraterrestrial intelligence or authorize a response."
        ),
        commercial_route=(
            "Included in institutional partnerships, training, exercises and "
            "custom support agreements."
        ),
    ),
    MitArbiterProductAdapter(
        product_id="igt-sovereign",
        display_name="IGT-Sovereign",
        domain_label="Cross-generational institutional decision governance",
        supported_scopes=("single_system", "vendor_portfolio", "multi_agent"),
        default_scope="multi_agent",
        record_examples=(
            "Future-beneficiary, horizon and capital-effect evidence record",
            "Investment committee, adviser and research-agent handoff",
            "Revision authority, rollback, exit and compensation exercise",
        ),
        claim_boundary=(
            "The module evaluates governance records. It does not act as trustee, "
            "investment adviser, legal counsel or final moral authority."
        ),
        commercial_route=(
            "Included in institutional discovery, paid pilots and annual "
            "IGT-Sovereign licences; no separate MIT-Arbiter checkout item."
        ),
    ),
    MitArbiterProductAdapter(
        product_id="synbio-guardian",
        display_name="SynBio-Guardian",
        domain_label="Controlled biosafety evidence and review governance",
        supported_scopes=("single_system", "vendor_portfolio", "multi_agent"),
        default_scope="multi_agent",
        record_examples=(
            "Screening-provider, reviewer and research-office handoff",
            "IBC approval authority and external-review escalation record",
            "Pause, revocation and human-takeover exercise",
        ),
        claim_boundary=(
            "The module evaluates sanitized governance records. It does not design "
            "or optimize biological material, perform screening or approve research."
        ),
        commercial_route=(
            "Included in controlled institutional pilots and annual "
            "SynBio-Guardian licences; no separate MIT-Arbiter checkout item."
        ),
    ),
    MitArbiterProductAdapter(
        product_id="memetic-firewall",
        display_name="Memetic Firewall",
        domain_label="Information provenance, amplification and correction governance",
        supported_scopes=("single_system", "vendor_portfolio", "multi_agent"),
        default_scope="multi_agent",
        record_examples=(
            "Provenance-detector, analyst and standards-editor handoff",
            "Correction, appeal and competing-interpretation responsibility chain",
            "Human escalation, legal hold and action rollback record",
        ),
        claim_boundary=(
            "The module evaluates incident-governance records. It does not determine "
            "truth, prove intent, profile individuals or authorize content removal."
        ),
        commercial_route=(
            "Included in institutional pilots and annual Memetic Firewall licences; "
            "no separate MIT-Arbiter checkout item."
        ),
    ),
)

_PRODUCTS_BY_ID = {product.product_id: product for product in _PRODUCTS}


def list_mit_arbiter_products() -> tuple[MitArbiterProductAdapter, ...]:
    """Return the fixed product-adapter registry in stable order."""

    return _PRODUCTS


def get_mit_arbiter_product(product_id: str) -> MitArbiterProductAdapter:
    """Return one adapter using an exact, case-sensitive product identifier."""

    try:
        return _PRODUCTS_BY_ID[product_id]
    except KeyError as error:
        raise ValueError(
            f"Unknown MIT-Arbiter product adapter: {product_id!r}"
        ) from error


def get_mit_arbiter_product_context(product_id: str) -> dict[str, object]:
    """Return the public capability context for one exact product adapter."""

    return get_mit_arbiter_product(product_id).as_dict()
