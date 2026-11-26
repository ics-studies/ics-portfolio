from __future__ import annotations

import argparse
import json
from datetime import date
from pathlib import Path

from pypdf import PdfReader

ROOT = Path(__file__).resolve().parents[1]
PDF_ROOT = ROOT / "output" / "manuals-v2"


def run_gate() -> dict[str, object]:
    results = []
    checks: dict[str, bool] = {}
    for language, expected_count in (("english", 9), ("chinese", 9)):
        pdfs = sorted((PDF_ROOT / language).glob("*_v2.pdf"))
        checks[f"{language}_count"] = len(pdfs) == expected_count
        for pdf in pdfs:
            reader = PdfReader(str(pdf))
            page_count = len(reader.pages)
            widths, heights = [], []
            font_names: set[str] = set()
            for page in reader.pages:
                width = float(page.mediabox.width)
                height = float(page.mediabox.height)
                widths.append(width)
                heights.append(height)
                resources = page.get("/Resources")
                if resources:
                    fonts = resources.get("/Font", {})
                    if hasattr(fonts, "get_object"):
                        fonts = fonts.get_object()
                    for font_ref in fonts.values():
                        font = font_ref.get_object()
                        base_font = font.get("/BaseFont")
                        if base_font is not None:
                            font_names.add(str(base_font))
            metadata = reader.metadata or {}
            title = str(metadata.get("/Title", "")).strip()
            author = str(metadata.get("/Author", "")).strip()
            a4_portrait = all(
                abs(width - 595.28) < 3 and abs(height - 841.89) < 3
                for width, height in zip(widths, heights, strict=True)
            )
            results.append(
                {
                    "language": language,
                    "file": pdf.name,
                    "bytes": pdf.stat().st_size,
                    "pages": page_count,
                    "title": title,
                    "author": author,
                    "a4_portrait": a4_portrait,
                    "fonts": sorted(font_names),
                }
            )
            checks[f"{language}:{pdf.name}:nonempty"] = pdf.stat().st_size > 10_000
            checks[f"{language}:{pdf.name}:pages"] = page_count >= 3
            checks[f"{language}:{pdf.name}:a4"] = a4_portrait
            checks[f"{language}:{pdf.name}:title"] = bool(title)
            checks[f"{language}:{pdf.name}:author"] = author == "Xue Zhi Xin (ICS-TEC)"
            if language == "english":
                checks[f"{language}:{pdf.name}:times-new-roman"] = any(
                    "TimesNewRoman" in name for name in font_names
                )
            else:
                checks[f"{language}:{pdf.name}:chinese-serif"] = any(
                    marker in name
                    for name in font_names
                    for marker in ("FangSong", "SourceHan", "NotoSerif")
                )
            checks[f"{language}:{pdf.name}:no-orbitron-body"] = not any(
                "Orbitron" in name for name in font_names
            )
    return {
        "gate": "ics_manual_pdf_layout",
        "date": date.today().isoformat(),
        "summary": {
            "checks": len(checks),
            "passed": sum(checks.values()),
            "failed": len(checks) - sum(checks.values()),
        },
        "checks": checks,
        "documents": results,
        "claim_boundary": (
            "The gate verifies PDF presence, page count, A4 page geometry and "
            "metadata. Visual review is recorded separately."
        ),
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output")
    args = parser.parse_args()
    report = run_gate()
    text = json.dumps(report, ensure_ascii=False, indent=2) + "\n"
    if args.output:
        Path(args.output).write_text(text, encoding="utf-8")
    print(text, end="")
    return 0 if report["summary"]["failed"] == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
