from __future__ import annotations

import argparse
import shutil
from dataclasses import dataclass
from pathlib import Path

from build_product_packages import PythonProduct, pyproject

ROOT = Path(__file__).resolve().parents[1]


@dataclass(frozen=True)
class RepositoryProduct:
    repository: str
    package: PythonProduct
    manual: Path
    wheel_name: str
    example_source: Path
    example_name: str


PRODUCTS = (
    RepositoryProduct(
        repository="igt-sovereign",
        package=next(
            item
            for item in __import__(
                "build_product_packages"
            ).PYTHON_PRODUCTS
            if item.distribution == "ics-igt-sovereign"
        ),
        manual=ROOT / "output/manuals-v2/english/06_IGT_SOVEREIGN_EN_v2.pdf",
        wheel_name="ics_igt_sovereign-0.1.0-py3-none-any.whl",
        example_source=(
            ROOT
            / "validation/institutional_products_v1/samples/igt"
            / "calpers-investment-policies.json"
        ),
        example_name="decision.json",
    ),
    RepositoryProduct(
        repository="synbio-guardian",
        package=next(
            item
            for item in __import__(
                "build_product_packages"
            ).PYTHON_PRODUCTS
            if item.distribution == "ics-synbio-guardian"
        ),
        manual=ROOT / "output/manuals-v2/english/07_SYNBIO_GUARDIAN_EN_v2.pdf",
        wheel_name="ics_synbio_guardian-0.1.0-py3-none-any.whl",
        example_source=(
            ROOT
            / "validation/institutional_products_v1/samples/synbio"
            / "who-laboratory-biosafety-manual.json"
        ),
        example_name="governance-record.json",
    ),
    RepositoryProduct(
        repository="memetic-firewall",
        package=next(
            item
            for item in __import__(
                "build_product_packages"
            ).PYTHON_PRODUCTS
            if item.distribution == "ics-memetic-firewall"
        ),
        manual=ROOT / "output/manuals-v2/english/08_MEMETIC_FIREWALL_EN_v2.pdf",
        wheel_name="ics_memetic_firewall-0.1.0-py3-none-any.whl",
        example_source=(
            ROOT
            / "validation/institutional_products_v1/samples/memetic"
            / "c2pa-2-1-specification.json"
        ),
        example_name="incident.json",
    ),
)

SECURITY = """\
# Security Policy

Report vulnerabilities privately to members@ics-studies.org. Do not open a
public issue containing customer data, credentials, hazardous biological
payloads, personal profiles or exploitable details.

The products do not require a hosted account for local review. Treat customer
evidence, API credentials and private deployment configuration as confidential.
"""

CONTRIBUTING = """\
# Contributing

Contributions must preserve the product's claim boundary, deterministic output
and prohibited-input behavior. Include tests for positive, negative, malformed
and fail-closed cases. Do not contribute hazardous biological payloads,
individual political/psychographic profiles, confidential customer records or
third-party material without a compatible licence.
"""

TRADEMARK = """\
# Trademark and certification

The Apache License 2.0 grants rights to the reference code. It does not grant
rights to the ICS names, logos, certification marks or an official endorsement
claim. Contact members@ics-studies.org before describing a derivative as
ICS-certified, ICS-audited or institutionally approved.
"""


def stage_repository(product: RepositoryProduct, output_root: Path, wheel_root: Path) -> Path:
    target = output_root / product.repository
    if target.exists():
        shutil.rmtree(target)
    (target / "src").mkdir(parents=True)
    (target / "docs").mkdir()
    (target / "dist").mkdir()
    (target / "examples").mkdir()
    (target / "tests").mkdir()

    shutil.copytree(
        ROOT / "src" / product.package.package,
        target / "src" / product.package.package,
    )
    shutil.copy2(product.package.documentation, target / "README.md")
    shutil.copy2(product.manual, target / "docs/manual-en.pdf")
    shutil.copy2(
        ROOT / "docs/INSTITUTIONAL_PILOT_OFFER.md",
        target / "docs/INSTITUTIONAL_PILOT_OFFER.md",
    )
    shutil.copy2(wheel_root / product.wheel_name, target / "dist" / product.wheel_name)
    shutil.copy2(product.example_source, target / "examples" / product.example_name)
    shutil.copy2(ROOT / "LICENSE", target / "LICENSE")
    shutil.copy2(ROOT / "NOTICE", target / "NOTICE")
    (target / "SECURITY.md").write_text(SECURITY, encoding="utf-8")
    (target / "CONTRIBUTING.md").write_text(CONTRIBUTING, encoding="utf-8")
    (target / "TRADEMARK.md").write_text(TRADEMARK, encoding="utf-8")
    (target / ".gitignore").write_text(
        ".venv/\n__pycache__/\n*.py[cod]\n.pytest_cache/\n",
        encoding="utf-8",
    )
    (target / "pyproject.toml").write_text(
        pyproject(product.package),
        encoding="utf-8",
    )
    test_source = {
        "ics-igt-sovereign": "tests/test_igt_sovereign.py",
        "ics-synbio-guardian": "tests/test_synbio_guardian.py",
        "ics-memetic-firewall": "tests/test_memetic_firewall.py",
    }[product.package.distribution]
    shutil.copy2(ROOT / test_source, target / "tests" / Path(test_source).name)
    return target


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output-root",
        type=Path,
        default=ROOT / "build/institutional-releases",
    )
    parser.add_argument(
        "--wheel-root",
        type=Path,
        default=ROOT / "dist-independent-2026-12-04-institutional/wheels",
    )
    args = parser.parse_args()
    output_root = args.output_root.resolve()
    wheel_root = args.wheel_root.resolve()
    output_root.mkdir(parents=True, exist_ok=True)
    for product in PRODUCTS:
        staged = stage_repository(product, output_root, wheel_root)
        print(staged)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
