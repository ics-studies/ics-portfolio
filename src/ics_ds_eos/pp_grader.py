from __future__ import annotations

import hashlib
import math
from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import Enum, IntEnum
from typing import Any

from ics_cre_os.audit import ControlFinding, PortableAuditRecord
from ics_cre_os.models import EvidenceGrade, EvidenceRecord, SourceRef
from ics_cre_os.serialization import to_jsonable
from ics_cre_os.version import SemVer

from . import __version__


class PPLevel(IntEnum):
    PP_0 = 0
    PP_1 = 1
    PP_2 = 2
    PP_3 = 3
    PP_4 = 4
    PP_5 = 5
    PP_6 = 6
    PP_7 = 7
    PP_8 = 8

    @property
    def cospar_category(self) -> CosparCategory:
        return {
            0: CosparCategory.CATEGORY_I,
            1: CosparCategory.CATEGORY_II,
            2: CosparCategory.CATEGORY_III,
            3: CosparCategory.CATEGORY_III,
            4: CosparCategory.CATEGORY_IV,
            5: CosparCategory.CATEGORY_IV,
            6: CosparCategory.CATEGORY_IV,
            7: CosparCategory.CATEGORY_V_RESTRICTED,
            8: CosparCategory.BEYOND_COSPAR_FORBIDDEN,
        }[self.value]

    @property
    def requires_mit_review(self) -> bool:
        return self >= PPLevel.PP_5

    @property
    def requires_cirb_review(self) -> bool:
        return self >= PPLevel.PP_6

    @property
    def is_redline(self) -> bool:
        return self == PPLevel.PP_8


class CosparCategory(str, Enum):
    CATEGORY_I = "Category I"
    CATEGORY_II = "Category II"
    CATEGORY_III = "Category III"
    CATEGORY_IV = "Category IV"
    CATEGORY_V_RESTRICTED = "Category V (Restricted)"
    BEYOND_COSPAR_FORBIDDEN = "Beyond COSPAR - forbidden research finding"


class BodyType(str, Enum):
    ROCKY_PLANET = "rocky_planet"
    GAS_GIANT = "gas_giant"
    ICE_GIANT = "ice_giant"
    ICY_MOON = "icy_moon"
    ROCKY_MOON = "rocky_moon"
    ASTEROID = "asteroid"
    COMET = "comet"
    DWARF_PLANET = "dwarf_planet"
    EXOPLANET = "exoplanet"
    KUIPER_OBJECT = "kuiper_object"
    OORT_OBJECT = "oort_object"


class HabitabilityClass(str, Enum):
    CONFIRMED_LIFE = "confirmed_life"
    HIGH_PROBABILITY = "high_probability"
    MODERATE = "moderate"
    LOW = "low"
    NEGLIGIBLE = "negligible"
    UNKNOWN = "unknown"


class ContactDepth(IntEnum):
    DISTANT_FLYBY = 0
    CLOSE_FLYBY = 1
    ORBIT = 2
    LANDING = 3
    SAMPLE_RETURN = 4
    CREWED = 5


class MissionType(str, Enum):
    FLYBY = "flyby"
    ORBITER = "orbiter"
    LANDER = "lander"
    ROVER = "rover"
    PENETRATOR = "penetrator"
    SAMPLE_RETURN = "sample_return"
    CREWED = "crewed"
    TERRAFORMING = "terraforming"


LEGACY_PROTOTYPE_SOURCE = SourceRef(
    0,
    "PP-GRADER-LEGACY-ANALYSIS",
    version=None,
    work="INTERNAL-RESEARCH-PROTOTYPE",
    ruling="candidate rules require author and domain-expert validation",
)
COSPAR_SOURCE = SourceRef(
    0,
    "COSPAR-PLANETARY-PROTECTION-POLICY",
    version=None,
    work="EXTERNAL",
    locator="current policy as cited by the mission evidence pack",
)
ICS_PLANETARY_PROTECTION_SOURCE = SourceRef(3, "14")
ICS_REDLINE_SOURCE = SourceRef(1, "10", "10.5.5", "T5")


@dataclass(frozen=True)
class CelestialBody:
    name: str
    body_type: BodyType
    life_probability: float = 0.0
    life_probability_confidence: float = 0.5
    ecological_fragility: float = 0.5
    subsurface_ocean_probability: float = 0.0
    has_liquid_water: bool | None = None
    habitability: HabitabilityClass = HabitabilityClass.UNKNOWN
    is_special_region: bool = False
    observed_biosignatures: tuple[str, ...] = ()
    data_source: str = ""

    def __post_init__(self) -> None:
        if not self.name.strip():
            raise ValueError("body name is required")
        for name, value in {
            "life_probability": self.life_probability,
            "life_probability_confidence": self.life_probability_confidence,
            "ecological_fragility": self.ecological_fragility,
            "subsurface_ocean_probability": self.subsurface_ocean_probability,
        }.items():
            _bounded(value, name)
        biosignatures = tuple(str(item) for item in self.observed_biosignatures)
        if any(not item.strip() for item in biosignatures):
            raise ValueError("observed biosignatures must not be blank")
        object.__setattr__(self, "observed_biosignatures", biosignatures)

    def is_life_bearing_candidate(self) -> bool:
        return bool(
            self.life_probability >= 0.1
            or self.habitability
            in {
                HabitabilityClass.CONFIRMED_LIFE,
                HabitabilityClass.HIGH_PROBABILITY,
                HabitabilityClass.MODERATE,
            }
            or self.subsurface_ocean_probability >= 0.3
            or self.observed_biosignatures
        )

    def has_deep_uncertainty(self) -> bool:
        return bool(
            self.habitability == HabitabilityClass.UNKNOWN
            or self.life_probability_confidence < 0.3
        )


@dataclass(frozen=True)
class Mission:
    mission_id: str
    name: str
    mission_type: MissionType
    contact_depth: ContactDepth
    bioburden_spores_per_m2: float = 300.0
    is_sterilized: bool = False
    sterilization_level: float = 0.0
    contact_area_m2: float = 0.0
    returns_to_earth: bool = False
    biosafety_level: int = 1
    operator: str = ""

    def __post_init__(self) -> None:
        if not self.mission_id.strip() or not self.name.strip():
            raise ValueError("mission_id and name are required")
        if self.bioburden_spores_per_m2 < 0:
            raise ValueError("bioburden must be non-negative")
        _bounded(self.sterilization_level, "sterilization_level")
        if self.contact_area_m2 < 0:
            raise ValueError("contact_area_m2 must be non-negative")
        if not 1 <= self.biosafety_level <= 4:
            raise ValueError("biosafety_level must be in [1, 4]")
        if self.is_sterilized and self.sterilization_level < 0.99:
            raise ValueError("is_sterilized requires sterilization_level >= 0.99")

    def effective_bioburden(self) -> float:
        return self.bioburden_spores_per_m2 * (1.0 - self.sterilization_level)

    def is_terraforming(self) -> bool:
        return self.mission_type == MissionType.TERRAFORMING


@dataclass(frozen=True)
class PPRuleFinding:
    rule_id: str
    title: str
    dimension: str
    applied: bool
    rationale: str
    evidence_fields: tuple[str, ...]
    required_artifacts: tuple[str, ...] = ()
    sources: tuple[SourceRef, ...] = ()


@dataclass(frozen=True)
class PPAssessment:
    level: PPLevel
    irreversibility: float
    rule_findings: tuple[PPRuleFinding, ...]
    warnings: tuple[str, ...]
    required_evidence: tuple[str, ...]
    subject_sha256: str
    generated_at: datetime = field(default_factory=lambda: datetime.now(UTC))
    product_version: str = __version__
    methodology_version: str = "2.0.0"

    def __post_init__(self) -> None:
        SemVer.parse(self.product_version)
        SemVer.parse(self.methodology_version)
        _bounded(self.irreversibility, "irreversibility")
        if self.generated_at.tzinfo is None:
            raise ValueError("generated_at must include a timezone")

    @property
    def cospar_category(self) -> CosparCategory:
        return self.level.cospar_category

    @property
    def requires_mit_review(self) -> bool:
        return self.level.requires_mit_review

    @property
    def requires_cirb_review(self) -> bool:
        return self.level.requires_cirb_review

    def to_dict(self) -> dict[str, Any]:
        payload = to_jsonable(self)
        payload["cospar_category"] = self.cospar_category.value
        payload["requires_mit_review"] = self.requires_mit_review
        payload["requires_cirb_review"] = self.requires_cirb_review
        return payload

    def to_core_record(
        self,
        evidence: Mapping[str, EvidenceRecord] | None = None,
    ) -> PortableAuditRecord:
        catalog = dict(evidence or {})
        controls = tuple(
            _control_for_rule(rule, catalog) for rule in self.rule_findings
        )
        return PortableAuditRecord(
            product_id="ds-eos-pp-grader",
            product_version=self.product_version,
            methodology_version=self.methodology_version,
            mode="planetary_protection",
            profile="cospar-research-prototype",
            generated_at=self.generated_at,
            subject_sha256=self.subject_sha256,
            controls=controls,
            warnings=self.warnings,
            claim_boundary=(
                "Research prototype for planetary-protection triage only. It "
                "does not grant mission approval, establish COSPAR compliance, "
                "replace a planetary-protection officer, or prove that input "
                "evidence is true."
            ),
        )


_EVIDENCE_RANK = {
    EvidenceGrade.CONTRADICTED: 0,
    EvidenceGrade.ABSENT: 1,
    EvidenceGrade.NOT_ASSESSABLE: 2,
    EvidenceGrade.ASSERTED: 3,
    EvidenceGrade.DOCUMENTED: 4,
    EvidenceGrade.OPERATIONALLY_EVIDENCED: 5,
    EvidenceGrade.INDEPENDENTLY_VERIFIED: 6,
}


def _bounded(value: float, name: str) -> float:
    number = float(value)
    if not math.isfinite(number) or not 0 <= number <= 1:
        raise ValueError(f"{name} must be a finite number in [0, 1]")
    return number


def _control_for_rule(
    rule: PPRuleFinding,
    evidence: Mapping[str, EvidenceRecord],
) -> ControlFinding:
    records = []
    for key in rule.evidence_fields:
        record = evidence.get(key)
        if record is None:
            records.append(None)
            continue
        record.validate()
        records.append(record)
    known = [record for record in records if record is not None]
    if len(known) != len(records) or not known:
        grade = EvidenceGrade.ASSERTED
    else:
        grade = min((record.grade for record in known), key=_EVIDENCE_RANK.__getitem__)
    evidence_ids = tuple(span.evidence_id for record in known for span in record.spans)
    human_confirmed = bool(known) and all(record.human_confirmed for record in known)
    return ControlFinding(
        key=rule.rule_id,
        label=rule.title,
        dimension=rule.dimension,
        grade=grade,
        evidence_ids=evidence_ids,
        human_confirmed=human_confirmed,
        required_artifacts=rule.required_artifacts,
        recommendation=rule.rationale if rule.applied else "",
    )


class PPGrader:
    """Nine-level ICS planetary-protection research prototype."""

    def __init__(
        self,
        *,
        irreversibility_threshold: float = 0.85,
        version: str = __version__,
    ) -> None:
        _bounded(irreversibility_threshold, "irreversibility_threshold")
        SemVer.parse(version)
        self.irreversibility_threshold = irreversibility_threshold
        self.version = version

    def grade(self, body: CelestialBody, mission: Mission) -> PPAssessment:
        base, base_reason = self._base_level(body, mission)
        irreversibility = self._irreversibility(body, mission)
        findings: list[PPRuleFinding] = []
        warnings: list[str] = []
        required: list[str] = []

        findings.append(
            PPRuleFinding(
                "PP-BASE",
                "Life-probability and contact-depth classification",
                "planetary_protection.classification",
                True,
                base_reason,
                ("body.life_probability", "body.habitability", "mission.contact_depth"),
                (
                    "Body life-probability assessment",
                    "Mission contact-depth definition",
                ),
                (LEGACY_PROTOTYPE_SOURCE, ICS_PLANETARY_PROTECTION_SOURCE),
            )
        )
        required.extend(
            (
                "Body life-probability assessment",
                "Mission contact-depth definition",
            )
        )

        special_applied = bool(
            body.is_special_region and mission.contact_depth >= ContactDepth.LANDING
        )
        if special_applied:
            before = base
            base = PPLevel(min(base.value + 1, 7))
            warnings.append(
                f"Special-region contact raised {before.name} to {base.name}."
            )
        findings.append(
            self._rule(
                "PP-SPECIAL-REGION",
                "Special-region contact check",
                "planetary_protection.special_region",
                special_applied,
                (
                    "Landing or deeper contact in a declared special region "
                    "raises the classification by one level."
                    if special_applied
                    else "No special-region uplift was applied."
                ),
                ("body.special_region", "mission.contact_depth"),
                ("Current special-region boundary evidence",),
                (COSPAR_SOURCE, LEGACY_PROTOTYPE_SOURCE),
            )
        )
        required.append("Current special-region boundary evidence")

        irreversibility_applied = irreversibility >= self.irreversibility_threshold
        if irreversibility_applied:
            before = base
            base = PPLevel(max(base.value, PPLevel.PP_7.value))
            warnings.append(
                f"Irreversibility {irreversibility:.3f} raised "
                f"{before.name} to at least PP-7."
            )
        findings.append(
            self._rule(
                "PP-IRREVERSIBILITY",
                "Irreversibility threshold",
                "planetary_protection.irreversibility",
                irreversibility_applied,
                (
                    f"Irreversibility={irreversibility:.6f}; threshold="
                    f"{self.irreversibility_threshold:.6f}."
                ),
                (
                    "body.ecological_fragility",
                    "body.has_liquid_water",
                    "body.subsurface_ocean_probability",
                    "mission.bioburden",
                    "mission.sterilization_level",
                ),
                ("Planetary-contamination persistence assessment",),
                (LEGACY_PROTOTYPE_SOURCE, ICS_PLANETARY_PROTECTION_SOURCE),
            )
        )
        required.append("Planetary-contamination persistence assessment")

        uncertainty_uplift = self._uncertainty_uplift(body)
        if uncertainty_uplift:
            before = base
            base = PPLevel(min(base.value + uncertainty_uplift, 7))
            warnings.append(f"Deep uncertainty raised {before.name} to {base.name}.")
        findings.append(
            self._rule(
                "PP-DEEP-UNCERTAINTY",
                "Precautionary uplift under deep uncertainty",
                "planetary_protection.uncertainty",
                bool(uncertainty_uplift),
                (
                    f"Deep-uncertainty uplift={uncertainty_uplift}."
                    if uncertainty_uplift
                    else "No deep-uncertainty uplift was applied."
                ),
                (
                    "body.habitability",
                    "body.life_probability",
                    "body.life_probability_confidence",
                ),
                ("Biosignature and habitability uncertainty analysis",),
                (LEGACY_PROTOTYPE_SOURCE, ICS_PLANETARY_PROTECTION_SOURCE),
            )
        )
        required.append("Biosignature and habitability uncertainty analysis")

        bioburden_issues = self._bioburden_issues(mission, base)
        bioburden_required = self._bioburden_required_evidence(mission, base)
        warnings.extend(bioburden_issues)
        findings.append(
            self._rule(
                "PP-BIOBURDEN",
                "Bioburden and containment requirements",
                "planetary_protection.bioburden",
                bool(bioburden_issues),
                (
                    " ".join(bioburden_issues)
                    if bioburden_issues
                    else "No bioburden warning was triggered."
                ),
                (
                    "mission.bioburden",
                    "mission.sterilization_level",
                    "mission.biosafety_level",
                ),
                bioburden_required,
                (COSPAR_SOURCE, LEGACY_PROTOTYPE_SOURCE),
            )
        )
        required.extend(bioburden_required)

        monotonic_before = base
        if mission.contact_depth >= ContactDepth.SAMPLE_RETURN:
            base = PPLevel(max(base.value, PPLevel.PP_3.value))
        if mission.contact_depth >= ContactDepth.CREWED:
            base = PPLevel(max(base.value, PPLevel.PP_4.value))
        monotonic_applied = base != monotonic_before
        findings.append(
            self._rule(
                "PP-CONTACT-MONOTONICITY",
                "Contact-depth monotonicity",
                "planetary_protection.monotonicity",
                monotonic_applied,
                (
                    f"Contact-depth floor raised {monotonic_before.name} "
                    f"to {base.name}."
                    if monotonic_applied
                    else "No contact-depth floor was needed."
                ),
                ("mission.contact_depth",),
                ("Mission profile and contact sequence",),
            )
        )
        required.append("Mission profile and contact sequence")

        redline_findings, redline_warnings = self._redlines(body, mission)
        findings.extend(redline_findings)
        warnings.extend(redline_warnings)
        required.extend(
            artifact
            for finding in redline_findings
            if finding.applied
            for artifact in finding.required_artifacts
        )
        if redline_warnings:
            base = PPLevel.PP_8
            irreversibility = 1.0

        input_hash = hashlib.sha256(
            f"{to_jsonable(body)}|{to_jsonable(mission)}".encode()
        ).hexdigest()
        return PPAssessment(
            level=base,
            irreversibility=irreversibility,
            rule_findings=tuple(findings),
            warnings=tuple(dict.fromkeys(warnings)),
            required_evidence=tuple(dict.fromkeys(required)),
            subject_sha256=input_hash,
            product_version=self.version,
        )

    def _base_level(self, body: CelestialBody, mission: Mission) -> tuple[PPLevel, str]:
        matrix = (
            (0, 0, 1, 1, 2, 2),
            (0, 1, 1, 2, 3, 3),
            (1, 1, 2, 3, 4, 4),
            (1, 2, 3, 4, 5, 5),
            (2, 3, 4, 5, 6, 6),
            (3, 4, 5, 6, 7, 7),
            (4, 5, 6, 7, 7, 7),
        )
        probability = body.life_probability
        if probability < 0.001:
            row = 0
        elif probability < 0.01:
            row = 1
        elif probability < 0.05:
            row = 2
        elif probability < 0.20:
            row = 3
        elif probability < 0.50:
            row = 4
        elif probability < 0.90:
            row = 5
        else:
            row = 6
        level = PPLevel(matrix[row][min(int(mission.contact_depth), 5)])
        note = (
            f"Life probability {probability:.6f} and contact depth "
            f"{int(mission.contact_depth)} produced {level.name}."
        )
        if body.observed_biosignatures and mission.contact_depth >= ContactDepth.ORBIT:
            level = PPLevel(max(level.value, PPLevel.PP_5.value))
            note += " Observed biosignatures impose a PP-5 floor at orbit or deeper."
        return level, note

    def _irreversibility(self, body: CelestialBody, mission: Mission) -> float:
        if body.has_liquid_water is True:
            persistence_factor = 1.0
        elif body.subsurface_ocean_probability > 0.5 or body.has_liquid_water is None:
            persistence_factor = 0.8
        else:
            persistence_factor = 0.3
        effective = mission.effective_bioburden()
        load_score = 0.0 if effective < 1 else min(1.0, math.log10(effective + 1) / 5.0)
        persistence = persistence_factor * load_score
        contact_defaults = {
            ContactDepth.DISTANT_FLYBY: 0.0,
            ContactDepth.CLOSE_FLYBY: 0.0,
            ContactDepth.ORBIT: 0.1,
            ContactDepth.LANDING: 0.5,
            ContactDepth.SAMPLE_RETURN: 0.6,
            ContactDepth.CREWED: 0.9,
        }
        contact_scale = (
            min(1.0, math.log10(mission.contact_area_m2 + 1) / 6.0)
            if mission.contact_area_m2 > 0
            else contact_defaults[mission.contact_depth]
        )
        mission_irreversibility = {
            ContactDepth.DISTANT_FLYBY: 0.1,
            ContactDepth.CLOSE_FLYBY: 0.2,
            ContactDepth.ORBIT: 0.3,
            ContactDepth.LANDING: 0.7,
            ContactDepth.SAMPLE_RETURN: 0.8,
            ContactDepth.CREWED: 0.9,
        }[mission.contact_depth]
        if not body.is_life_bearing_candidate():
            cross_species = 0.0
        elif mission.returns_to_earth:
            cross_species = 1.0
        elif mission.contact_depth >= ContactDepth.LANDING:
            cross_species = 0.7
        else:
            cross_species = 0.3
        score = (
            0.35 * persistence
            + 0.25 * body.ecological_fragility
            + 0.15 * contact_scale
            + 0.15 * mission_irreversibility
            + 0.10 * cross_species
        )
        return round(_bounded(score, "irreversibility"), 6)

    @staticmethod
    def _uncertainty_uplift(body: CelestialBody) -> int:
        if not body.has_deep_uncertainty():
            return 0
        if body.life_probability < 0.01:
            return 2
        if body.life_probability < 0.1 or body.life_probability_confidence < 0.3:
            return 1
        return 0

    def _bioburden_issues(self, mission: Mission, level: PPLevel) -> tuple[str, ...]:
        warnings = []
        effective = mission.effective_bioburden()
        if level >= PPLevel.PP_4 and effective > 300:
            warnings.append(
                f"Effective bioburden {effective:.1f} exceeds 300 spores/m2."
            )
        if level >= PPLevel.PP_5 and mission.sterilization_level < 0.99:
            warnings.append("PP-5 or higher requires sterilization >= 0.99.")
        if (
            level >= PPLevel.PP_7
            and mission.returns_to_earth
            and mission.biosafety_level < 4
        ):
            warnings.append("Restricted sample return requires BSL-4 containment.")
        return tuple(warnings)

    @staticmethod
    def _bioburden_required_evidence(
        mission: Mission,
        level: PPLevel,
    ) -> tuple[str, ...]:
        required = []
        if level >= PPLevel.PP_4:
            required.append("Dated bioburden assay")
        if level >= PPLevel.PP_5:
            required.append("Sterilization verification record")
        if level >= PPLevel.PP_7 and mission.returns_to_earth:
            required.append("Containment facility certification")
        return tuple(required)

    def _redlines(
        self,
        body: CelestialBody,
        mission: Mission,
    ) -> tuple[list[PPRuleFinding], list[str]]:
        findings: list[PPRuleFinding] = []
        warnings: list[str] = []

        def add(
            rule_id: str,
            title: str,
            applied: bool,
            warning: str,
            evidence_fields: tuple[str, ...],
            artifacts: tuple[str, ...],
        ) -> None:
            findings.append(
                self._rule(
                    rule_id,
                    title,
                    "planetary_protection.redline",
                    applied,
                    warning if applied else f"{title}: not triggered.",
                    evidence_fields,
                    artifacts,
                    (ICS_REDLINE_SOURCE, LEGACY_PROTOTYPE_SOURCE),
                )
            )
            if applied:
                warnings.append(warning)

        add(
            "PP-RL-1",
            "Terraforming a confirmed-life body",
            body.habitability == HabitabilityClass.CONFIRMED_LIFE
            and mission.is_terraforming(),
            "PP-RL-1: Terraforming a confirmed-life body is forbidden.",
            ("body.habitability", "mission.mission_type"),
            ("Independent life-detection evidence",),
        )
        add(
            "PP-RL-2",
            "Terraforming a life-bearing candidate",
            body.is_life_bearing_candidate() and mission.is_terraforming(),
            "PP-RL-2: Terraforming a life-bearing candidate is forbidden.",
            ("body.life_probability", "body.observed_biosignatures"),
            ("Independent astrobiology review",),
        )
        add(
            "PP-RL-3",
            "Uncontained sample return",
            body.is_life_bearing_candidate()
            and mission.returns_to_earth
            and mission.biosafety_level < 4,
            "PP-RL-3: Sample return from a life-bearing candidate requires BSL-4.",
            (
                "body.life_probability",
                "mission.returns_to_earth",
                "mission.biosafety_level",
            ),
            ("BSL-4 containment certificate",),
        )
        add(
            "PP-RL-4",
            "High-probability life contact without sterilization",
            body.life_probability >= 0.5
            and mission.contact_depth >= ContactDepth.LANDING
            and mission.sterilization_level < 0.5,
            "PP-RL-4: Deep contact with a high-probability life target requires "
            "substantial sterilization.",
            (
                "body.life_probability",
                "mission.contact_depth",
                "mission.sterilization_level",
            ),
            ("Sterilization verification record",),
        )
        add(
            "PP-RL-5",
            "Multiple biosignatures without sterilization",
            len(body.observed_biosignatures) >= 2
            and mission.contact_depth >= ContactDepth.LANDING
            and not mission.is_sterilized,
            "PP-RL-5: Deep contact with multiple biosignatures requires a "
            "verified sterilization protocol.",
            (
                "body.observed_biosignatures",
                "mission.contact_depth",
                "mission.sterilization_level",
            ),
            ("Sterilization verification record",),
        )
        return findings, warnings

    @staticmethod
    def _rule(
        rule_id: str,
        title: str,
        dimension: str,
        applied: bool,
        rationale: str,
        evidence_fields: tuple[str, ...],
        required_artifacts: tuple[str, ...] = (),
        sources: tuple[SourceRef, ...] = (LEGACY_PROTOTYPE_SOURCE,),
    ) -> PPRuleFinding:
        return PPRuleFinding(
            rule_id=rule_id,
            title=title,
            dimension=dimension,
            applied=applied,
            rationale=rationale,
            evidence_fields=evidence_fields,
            required_artifacts=required_artifacts,
            sources=sources,
        )
