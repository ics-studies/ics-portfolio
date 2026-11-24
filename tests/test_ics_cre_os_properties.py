from __future__ import annotations

import random

from ics_cre_os.metrics import (
    CDI_DIMENSIONS,
    CSIA_DIMENSIONS,
    RFD_DIMENSIONS,
    RFD_OPERATORS,
    UCS_DIMENSIONS,
    MBCLAssessment,
    evaluate_cdi,
    evaluate_csia,
    evaluate_mbcl,
    evaluate_rfd_capacity,
    evaluate_ucs_research_score,
)


def values(rng: random.Random, count: int) -> list[float]:
    return [rng.random() for _ in range(count)]


def test_metric_ranges_over_deterministic_random_samples() -> None:
    rng = random.Random(20261124)
    for _ in range(500):
        ucs = evaluate_ucs_research_score(
            dict(zip(UCS_DIMENSIONS, values(rng, 5), strict=True))
        )
        assert 0.0 <= ucs.score <= 10.0

        rfd_values = values(rng, 8)
        rfd = evaluate_rfd_capacity(
            dict(zip(RFD_DIMENSIONS, rfd_values[:4], strict=True)),
            dict(zip(RFD_OPERATORS, rfd_values[4:], strict=True)),
        )
        assert 0.0 <= rfd.score <= 1.0

        cdi = evaluate_cdi(dict(zip(CDI_DIMENSIONS, values(rng, 5), strict=True)))
        assert 0.0 <= cdi.score <= 1.0

        mbcl = evaluate_mbcl(
            MBCLAssessment(
                replication=rng.random(),
                impact=rng.random(),
                controllability=rng.random(),
                reversible=bool(rng.getrandbits(1)),
                self_replicating=bool(rng.getrandbits(1)),
                existential_risk=bool(rng.getrandbits(1)),
            )
        )
        assert 0.0 <= mbcl.risk_norm <= 1.0

        csia = evaluate_csia(dict(zip(CSIA_DIMENSIONS, values(rng, 6), strict=True)))
        assert 0.0 <= csia.score <= 100.0
        assert csia.level in {1, 2, 3, 4}
