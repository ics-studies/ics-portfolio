from __future__ import annotations

import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
IGNORED_LOCAL_PATHS = (
    ".chrome-gumroad/Cookies",
    ".chrome-headless/Cookies",
    ".chrome-headless-en/Login Data",
    ".chrome-headless-local/Web Data",
    "brand/assets/github/.chrome/ai-alignment-revisability-audit/Default/Network/Cookies",
    "brand/assets/github/.chrome/cre-os/Default/Login Data",
    ".edge-headless/Cookies",
    "cloudflare/.dev.vars",
    "output/manuals-v2/ICS_Product_Manuals_v2_ZH_2026-11-27.zip",
    "review-deliverables-2026-11-26/private-review.zip",
    "tmp/scratch.txt",
    "ICS_Chinese_Product_Manuals_PDF_v1.0_FINAL_2026-11-25.zip",
)


def _git(*args: str) -> subprocess.CompletedProcess[bytes]:
    return subprocess.run(
        ["git", *args],
        cwd=ROOT,
        capture_output=True,
        check=False,
    )


def test_generated_sensitive_paths_are_ignored() -> None:
    for relative_path in IGNORED_LOCAL_PATHS:
        result = _git("check-ignore", "--no-index", "-q", "--", relative_path)
        assert result.returncode == 0, relative_path


def test_public_english_manuals_are_not_ignored() -> None:
    manual = (
        "brand/github/repositories/ai-alignment-revisability-audit/docs/manual-en.pdf"
    )
    result = _git("check-ignore", "--no-index", "-q", "--", manual)
    assert result.returncode == 1


def test_sensitive_generated_artifacts_are_not_tracked() -> None:
    tracked = _git("ls-files", "-z").stdout.decode("utf-8").split("\0")
    forbidden_prefixes = (
        ".chrome-",
        ".edge-headless/",
        "output/",
        "review-deliverables-",
        "tmp/",
    )
    forbidden_exact = {
        "cloudflare/.dev.vars",
        ".env",
        ".env.local",
    }
    assert not [
        path
        for path in tracked
        if path in forbidden_exact or path.startswith(forbidden_prefixes)
    ]
