from __future__ import annotations

import re
import struct
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BRAND = ROOT / "brand"
PUBLIC_REPOS = (
    "ai-alignment-revisability-audit",
    "esg-commitment-audit",
    "cre-os",
    "ds-eos",
    "fcp-stack",
)
SOCIAL_ASSETS = (
    "ics-studies-social.png",
    "ai-alignment-revisability-audit-social.png",
    "esg-commitment-audit-social.png",
    "cre-os-social.png",
    "ds-eos-social.png",
    "fcp-stack-social.png",
)


def png_dimensions(path: Path) -> tuple[int, int]:
    data = path.read_bytes()[:24]
    assert data[:8] == b"\x89PNG\r\n\x1a\n"
    return struct.unpack(">II", data[16:24])


def test_social_previews_have_exact_github_dimensions() -> None:
    for filename in SOCIAL_ASSETS:
        path = BRAND / "assets" / "github" / filename
        assert path.exists()
        assert path.stat().st_size > 10_000
        assert png_dimensions(path) == (1280, 640)


def test_product_readmes_are_english_and_reference_social_preview() -> None:
    repository_root = BRAND / "github" / "repositories"
    expected_links = {
        "ai-alignment-revisability-audit": (
            "ics-studies/ai-alignment-revisability-audit",
            "ai-alignment-revisability-audit@ics-studies-ai-audit",
        ),
        "esg-commitment-audit": (
            "ics-studies/esg-commitment-audit",
            "esg-commitment-audit@ics-studies-esg-audit",
        ),
        "cre-os": ("releases/download/v1.0.1/ics_cre_os-1.0.1-py3-none-any.whl",),
        "ds-eos": ("releases/download/v0.2.1/ics_ds_eos-0.2.1-py3-none-any.whl",),
        "fcp-stack": ("releases/download/v0.1.1/ics_fcp_stack-0.1.1-py3-none-any.whl",),
    }
    for name in PUBLIC_REPOS:
        readme = (repository_root / name / "README.md").read_text(encoding="utf-8")
        assert "./assets/social-preview.png" in readme
        assert not re.search(r"[\u4e00-\u9fff]", readme)
        for expected in expected_links[name]:
            assert expected in readme
        assert (repository_root / name / "assets" / "social-preview.png").exists()
        assert (repository_root / name / "docs" / "manual-en.pdf").exists()
        for common_file in (
            "LICENSE",
            "NOTICE",
            "SECURITY.md",
            "CONTRIBUTING.md",
            "TRADEMARK.md",
            "CODE_OF_CONDUCT.md",
        ):
            assert (repository_root / name / common_file).exists()

    for name in ("ai-alignment-revisability-audit", "esg-commitment-audit"):
        marketplace = (
            repository_root / name / ".agents/plugins/marketplace.json"
        ).read_text(encoding="utf-8")
        assert f'"name": "{name}"' in marketplace
        assert f'"./plugins/{name}"' in marketplace


def test_public_portfolio_readme_lists_five_products_and_live_install_paths() -> None:
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    headings = (
        "## 1. AI Alignment Revisability Audit",
        "## 2. ESG Commitment Audit",
        "## 3. CRE-OS",
        "## 4. DS-EOS",
        "## 5. FCP-Stack",
    )
    positions = [readme.index(heading) for heading in headings]
    assert positions == sorted(positions)
    assert "ai-alignment-revisability-audit@ics-studies-ai-audit" in readme
    assert "esg-commitment-audit@ics-studies-esg-audit" in readme
    assert "@ics-tec" not in readme


def test_nine_manual_sources_and_pdfs_exist_per_language() -> None:
    source_root = (
        ROOT / ".esg-commitment-audit-service/confidential/2027-program/"
        "brand-system-v1/manual-sources-v2"
    )
    for language in ("english", "chinese"):
        assert len(list((source_root / language).glob("*.md"))) == 9
        pdfs = list((ROOT / "output" / "manuals-v2" / language).glob("*_v2.pdf"))
        assert len(pdfs) == 9
        assert all(path.stat().st_size > 10_000 for path in pdfs)
