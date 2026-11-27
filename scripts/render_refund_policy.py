from __future__ import annotations

import subprocess
from pathlib import Path

import render_ics_manuals as manuals

ROOT = Path(__file__).resolve().parents[1]
POLICY_SOURCE = ROOT / "docs/COMMERCIAL_REFUND_POLICY_2026-11-27.md"
PDF_PATH = (
    ROOT / "output/pdf/ICS_Audit_Refund_and_Cancellation_Policy_CN_EN_2026-11-27.pdf"
)
HTML_PATH = ROOT / "tmp/pdfs/refund-policy-2026-11-27.html"
CHROME_PROFILE = ROOT / "tmp/pdfs/chrome-refund-policy-2026-11-27"


def main() -> int:
    if not manuals.CHROME.exists():
        raise RuntimeError(f"Chrome not found: {manuals.CHROME}")
    PDF_PATH.parent.mkdir(parents=True, exist_ok=True)
    HTML_PATH.parent.mkdir(parents=True, exist_ok=True)
    CHROME_PROFILE.mkdir(parents=True, exist_ok=True)

    manuals.PRODUCTS["10"] = {
        "en_title": "Audit Refund and Cancellation Policy",
        "slug": "refund-cancellation-policy",
        "en_subtitle": "Fair-use refunds, renewal cancellation and service-failure protection",
        "zh_subtitle": "公平使用退款、续费取消与服务故障保护",
        "accent": "#22D3EE",
        "accent2": "#A78BFA",
        "public": False,
    }

    title, cover_lines, body = manuals.markdown_to_html(
        POLICY_SOURCE.read_text(encoding="utf-8")
    )
    HTML_PATH.write_text(
        manuals.document_html(
            title=title,
            cover_lines=cover_lines,
            body=body,
            language="zh",
            product_key="10",
        ),
        encoding="utf-8",
    )
    result = subprocess.run(
        [
            str(manuals.CHROME),
            "--headless=new",
            "--disable-gpu",
            "--disable-gpu-compositing",
            "--no-sandbox",
            "--allow-file-access-from-files",
            "--no-pdf-header-footer",
            "--run-all-compositor-stages-before-draw",
            "--virtual-time-budget=5000",
            f"--user-data-dir={CHROME_PROFILE}",
            f"--print-to-pdf={PDF_PATH}",
            HTML_PATH.resolve().as_uri(),
        ],
        check=False,
        capture_output=True,
        encoding="utf-8",
        errors="replace",
        timeout=120,
    )
    if result.returncode != 0 or not PDF_PATH.exists():
        raise RuntimeError(result.stderr or result.stdout or "PDF generation failed")
    manuals.add_pdf_furniture(
        PDF_PATH,
        title=title,
        language="zh",
        product_key="10",
    )
    print(PDF_PATH.relative_to(ROOT))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
