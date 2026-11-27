from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from ics_cre_os.serialization import to_jsonable
from ics_cre_os.version import SemVer

from . import __version__


@dataclass(frozen=True)
class ModuleSpec:
    module_id: str
    label: str
    version: str
    implementation_ref: str
    status: str = "implemented"

    def __post_init__(self) -> None:
        SemVer.parse(self.version)
        if self.status not in {"implemented", "partial", "planned"}:
            raise ValueError("unknown module status")


@dataclass(frozen=True)
class DSEOSStatus:
    version: str
    modules_complete: bool
    integrated_review_complete: bool
    module_ids: tuple[str, ...]
    missing_modules: tuple[str, ...]
    completion_gate: str
    claim_boundary: str

    def to_dict(self) -> dict[str, Any]:
        return to_jsonable(self)


DSEOS_MODULE_SPECS: dict[str, ModuleSpec] = {
    "PP-GRADER": ModuleSpec(
        module_id="PP-GRADER",
        label="Planetary Protection Grader",
        version=__version__,
        implementation_ref="ics_ds_eos.pp_grader.PPGrader",
    ),
    "CSIA-DEEP": ModuleSpec(
        module_id="CSIA-DEEP",
        label="Deep-Space CSIA Extension",
        version=__version__,
        implementation_ref="ics_ds_eos.csia_deep.evaluate_csia_deep",
    ),
    "REV-CHECK": ModuleSpec(
        module_id="REV-CHECK",
        label="Three-Layer Reversibility Checker",
        version=__version__,
        implementation_ref="ics_ds_eos.rev_check.check_reversibility",
    ),
    "SRE-FAIR": ModuleSpec(
        module_id="SRE-FAIR",
        label="Space Resource Fairness Evaluator",
        version=__version__,
        implementation_ref="ics_ds_eos.sre_fair.evaluate_sre_fair",
    ),
    "C-IRB-SPACE": ModuleSpec(
        module_id="C-IRB-SPACE",
        label="Deep-Space Ex-Ante Review Access Layer",
        version=__version__,
        implementation_ref="ics_ds_eos.cirb_space.CIRBSpaceOrchestrator",
    ),
}


def evaluate_ds_eos_status() -> DSEOSStatus:
    expected = {"PP-GRADER", "CSIA-DEEP", "REV-CHECK", "SRE-FAIR", "C-IRB-SPACE"}
    missing = tuple(sorted(expected - set(DSEOS_MODULE_SPECS)))
    implemented = all(
        DSEOS_MODULE_SPECS[module_id].status == "implemented"
        for module_id in expected
        if module_id in DSEOS_MODULE_SPECS
    )
    integrated = bool(
        DSEOS_MODULE_SPECS["C-IRB-SPACE"].status == "implemented" and not missing
    )
    return DSEOSStatus(
        version=__version__,
        modules_complete=implemented and not missing,
        integrated_review_complete=integrated,
        module_ids=tuple(sorted(DSEOS_MODULE_SPECS)),
        missing_modules=missing,
        completion_gate="local_reference_complete",
        claim_boundary=(
            "All five DS-EOS reference modules share a local contract. The "
            "result is not a COSPAR, mission-assurance, legal, launch, or "
            "resource-rights approval."
        ),
    )
