from __future__ import annotations

import subprocess
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
PDF_ROOT = ROOT / "output/manuals-v2"
REVIEW_ROOT = PDF_ROOT / "review" / "contact-source"
OUTPUT_ROOT = PDF_ROOT / "review"
PDFTOPPM = (
    Path.home() / ".cache/codex-runtimes/codex-primary-runtime/dependencies/native/"
    "poppler/Library/bin/pdftoppm.exe"
)


def rendered_pages(language: str) -> list[Path]:
    source_dir = REVIEW_ROOT / language
    source_dir.mkdir(parents=True, exist_ok=True)
    pages: list[Path] = []
    for pdf in sorted((PDF_ROOT / language).glob("*_v2.pdf")):
        prefix = source_dir / pdf.stem
        result = subprocess.run(
            [
                str(PDFTOPPM),
                "-f",
                "1",
                "-l",
                "1",
                "-png",
                "-r",
                "72",
                str(pdf),
                str(prefix),
            ],
            check=False,
            capture_output=True,
            text=True,
        )
        if result.returncode != 0:
            raise RuntimeError(
                f"Could not render {pdf.name}: {result.stderr or result.stdout}"
            )
        page = prefix.with_name(prefix.name + "-1.png")
        if not page.exists():
            raise RuntimeError(f"Expected render missing: {page}")
        pages.append(page)
    return pages


def contact_sheet(pages: list[Path], output: Path) -> None:
    if len(pages) != 9:
        raise ValueError(f"Expected 9 cover pages, found {len(pages)}")
    thumb_width = 300
    margin = 24
    gap = 20
    with Image.open(pages[0]) as sample:
        thumb_height = round(sample.height * thumb_width / sample.width)
    sheet = Image.new(
        "RGB",
        (
            margin * 2 + thumb_width * 3 + gap * 2,
            margin * 2 + thumb_height * 3 + gap * 2,
        ),
        "#dfe5ec",
    )
    draw = ImageDraw.Draw(sheet)
    for index, page in enumerate(pages):
        with Image.open(page) as image:
            thumbnail = image.convert("RGB").resize(
                (thumb_width, thumb_height),
                Image.Resampling.LANCZOS,
            )
        column = index % 3
        row = index // 3
        x = margin + column * (thumb_width + gap)
        y = margin + row * (thumb_height + gap)
        sheet.paste(thumbnail, (x, y))
        draw.rectangle((x, y, x + thumb_width, y + thumb_height), outline="#8796a8")
    sheet.save(output, quality=92)


def main() -> int:
    for language in ("english", "chinese"):
        pages = rendered_pages(language)
        contact_sheet(
            pages,
            OUTPUT_ROOT / f"manual-covers-{language}.jpg",
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
