from __future__ import annotations

from pathlib import Path

from esg_commitment_audit import __version__

ROOT = Path(__file__).resolve().parents[1]


def test_release_version_is_consistent() -> None:
    assert __version__ == "0.6.3"
    assert 'version = "0.6.3"' in (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    for relative_path in (
        ".codex-plugin/plugin.json",
        "plugins/esg-commitment-audit/.codex-plugin/plugin.json",
        "plugins/ai-alignment-revisability-audit/.codex-plugin/plugin.json",
    ):
        assert '"version": "0.6.3"' in (ROOT / relative_path).read_text(
            encoding="utf-8"
        )


def test_ci_uses_the_existing_plugin_test_path() -> None:
    workflow = (ROOT / ".github/workflows/ci.yml").read_text(encoding="utf-8")
    assert "node --test plugins/core/server.test.mjs" in workflow
    assert "plugins/core/bundles.test.mjs" in workflow
    assert "plugin/server.test.mjs" not in workflow


def test_esg_gumroad_asset_source_has_no_ics_product_label() -> None:
    source = (ROOT / "scripts/render_esg_gumroad_assets.py").read_text(encoding="utf-8")
    assert "ICS" not in source
    assert source.count("ESG · HOSTED API") == 2


def test_public_catalog_puts_ai_before_esg() -> None:
    public_pages = (ROOT / "cloudflare/src/public-pages.ts").read_text(encoding="utf-8")
    landing = public_pages.split("export const landingPage", 1)[1].split(
        "export const esgCommitmentPage", 1
    )[0]
    headings = (
        "<h3>AI Alignment Revisability Audit</h3>",
        "<h3>ESG Commitment Audit</h3>",
        "<h3>CRE-OS</h3>",
        "<h3>DS-EOS</h3>",
        "<h3>FCP-Stack</h3>",
    )
    positions = [landing.index(heading) for heading in headings]
    assert positions == sorted(positions)
    assert public_pages.index('value="ai-revisability" checked') < public_pages.index(
        'value="commitment"'
    )
    for page_name in (
        "export const esgCommitmentPage",
        "export const creOsPage",
        "export const dsEosPage",
        "export const fcpStackPage",
    ):
        assert page_name in public_pages

    worker = (ROOT / "cloudflare/src/index.ts").read_text(encoding="utf-8")
    for route in ("/esg-commitment-audit", "/cre-os", "/ds-eos", "/fcp-stack"):
        assert f'path === "{route}"' in worker
    offers = worker.split('path === "/v1/offers"', 1)[1].split(
        'path === "/v1/admin/organizations"', 1
    )[0]
    assert offers.index('product: "ai"') < offers.index('product: "esg"')


def test_public_refund_policy_is_fair_use_and_branded() -> None:
    public_pages = (ROOT / "cloudflare/src/public-pages.ts").read_text(encoding="utf-8")
    worker = (ROOT / "cloudflare/src/index.ts").read_text(encoding="utf-8")

    assert "14-day fair-use refund guarantee" in public_pages
    assert 'id="refunds"' in public_pages
    assert "Acceptance of a third non-failed audit job" in public_pages
    assert "members@ics-studies.org" in public_pages
    assert "franka328162810@gmail.com" not in public_pages
    assert "30-day no-questions-asked" not in public_pages

    assert "REFUND_WINDOW_DAYS = 14" in worker
    assert "REFUND_MAX_JOBS = 2" in worker
    assert "refund-eligibility" in worker
    assert "/deactivate" in worker
    assert "cancellation_scheduled" in worker
    assert 'plan === "trial" ? null : createdAt' in worker


def test_refund_policy_migration_and_manual_sources_are_current() -> None:
    migration = (ROOT / "cloudflare/migrations/0006_refund_policy.sql").read_text(
        encoding="utf-8"
    )
    assert "billing_started_at" in migration
    assert "idx_audit_jobs_org_mode_status" in migration

    manual_root = (
        ROOT / ".esg-commitment-audit-service/confidential/2027-program/"
        "brand-system-v1/manual-sources-v2"
    )
    english = "\n".join(
        (manual_root / "english" / name).read_text(encoding="utf-8")
        for name in (
            "01_AI_ALIGNMENT_REVISABILITY_AUDIT_EN.md",
            "02_ESG_COMMITMENT_AUDIT_EN.md",
        )
    )
    chinese = "\n".join(
        (manual_root / "chinese" / name).read_text(encoding="utf-8")
        for name in (
            "01_AI_ALIGNMENT_REVISABILITY_AUDIT_ZH.md",
            "02_ESG_COMMITMENT_AUDIT_ZH.md",
        )
    )
    assert "14-day fair-use refund guarantee" in english
    assert "30-day full refund" not in english
    assert "14 天公平使用退款保障" in chinese
    assert "30 天全额退款" not in chinese
