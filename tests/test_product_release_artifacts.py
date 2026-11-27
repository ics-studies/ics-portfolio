from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_independent_package_manifest_is_complete() -> None:
    output = ROOT / "dist-independent-2026-11-27"
    manifest = json.loads((output / "MANIFEST.json").read_text(encoding="utf-8"))
    assert manifest["status"] == "local_only"
    assert manifest["build_date"] == "2026-11-27"
    assert {item["distribution"] for item in manifest["python_products"]} == {
        "ics-cre-os",
        "ics-ds-eos",
        "ics-fcp-stack",
    }
    assert {item["name"] for item in manifest["plugin_products"]} == {
        "ai-alignment-revisability-audit",
        "esg-commitment-audit",
    }
    for section in ("python_products", "plugin_products"):
        for item in manifest[section]:
            assert len(item["sha256"]) == 64
            int(item["sha256"], 16)
    for path in (output / "wheels").glob("*.whl"):
        assert path.is_file()
    for path in (output / "plugins").glob("*.zip"):
        assert path.is_file()
    assert len(manifest["smoke_tests"]) == 4
    assert all("status" in key or "--version" in key for key in manifest["smoke_tests"])


def test_public_legal_pages_are_english_and_not_drafts() -> None:
    source = (ROOT / "cloudflare/src/public-pages.ts").read_text(encoding="utf-8")
    assert "Privacy Policy" in source
    assert "Terms of Service" in source
    assert "Effective date" in source
    assert "Privacy draft" not in source
    assert "Terms draft" not in source
    assert "隐私政策草案" not in source
    assert "服务条款草案" not in source
    assert "14-day fair-use refund guarantee" in source
    assert "no more than two non-failed audit jobs" in source
    assert "Cancellation stops the next renewal" in source
    assert "30 days of the initial purchase" not in source
    assert "People's Republic of China" in source
    assert "data-processing agreement" in source
