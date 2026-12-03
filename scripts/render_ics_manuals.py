from __future__ import annotations

import argparse
import html
import io
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE_ROOT = (
    ROOT / ".esg-commitment-audit-service/confidential/2027-program/"
    "brand-system-v1/manual-sources-v2"
)
OUTPUT_ROOT = ROOT / "output/manuals-v2"
HTML_ROOT = OUTPUT_ROOT / "html"
CHROME = Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe")

PRODUCTS = {
    "01": {
        "en_title": "AI Alignment Revisability Audit",
        "slug": "ai-alignment-revisability-audit",
        "en_subtitle": "Revision authority, rollback and operating evidence for AI governance",
        "zh_subtitle": "审查 AI 治理中的修订权限、回滚路径与运行证据",
        "accent": "#A78BFA",
        "accent2": "#22D3EE",
        "public": True,
    },
    "02": {
        "en_title": "ESG Commitment Audit",
        "slug": "esg-commitment-audit",
        "en_subtitle": "Source-linked review of ESG and climate commitments",
        "zh_subtitle": "以原文证据审查 ESG 与气候承诺结构",
        "accent": "#22D3EE",
        "accent2": "#FBBF24",
        "public": True,
    },
    "03": {
        "en_title": "CRE-OS",
        "slug": "cre-os",
        "en_subtitle": "Evidence, uncertainty, constraints and version governance",
        "zh_subtitle": "证据、不确定性、约束与版本治理的共同核心",
        "accent": "#7C3AED",
        "accent2": "#06B6D4",
        "public": True,
    },
    "04": {
        "en_title": "DS-EOS Deep Space Ethics Operating System",
        "slug": "ds-eos",
        "en_subtitle": "Structured review before irreversible deep-space decisions",
        "zh_subtitle": "在不可逆深空决定之前完成结构化审查",
        "accent": "#22D3EE",
        "accent2": "#60A5FA",
        "public": True,
    },
    "05": {
        "en_title": "FCP-Stack First Contact Protocol Stack",
        "slug": "fcp-stack",
        "en_subtitle": "Open evidence, translation and coordination protocols",
        "zh_subtitle": "开放的证据、翻译与协调协议",
        "accent": "#06B6D4",
        "accent2": "#FBBF24",
        "public": True,
    },
    "06": {
        "en_title": "IGT-Sovereign",
        "slug": "igt-sovereign",
        "en_subtitle": "Evidence for duties owed to future beneficiaries",
        "zh_subtitle": "让面向未来受益人的责任留下证据",
        "accent": "#A78BFA",
        "accent2": "#FBBF24",
        "public": False,
    },
    "07": {
        "en_title": "SynBio-Guardian",
        "slug": "synbio-guardian",
        "en_subtitle": "Controlled biosafety review and evidence governance",
        "zh_subtitle": "受控的生物安全审查与证据治理",
        "accent": "#22D3EE",
        "accent2": "#FBBF24",
        "public": False,
    },
    "08": {
        "en_title": "Memetic Firewall",
        "slug": "memetic-firewall",
        "en_subtitle": "Provenance, amplification and correction evidence",
        "zh_subtitle": "来源、算法放大与纠错证据",
        "accent": "#7C3AED",
        "accent2": "#FBBF24",
        "public": False,
    },
    "09": {
        "en_title": "MIT-Arbiter",
        "slug": "mit-arbiter",
        "en_subtitle": "Authority and responsibility across multi-agent systems",
        "zh_subtitle": "记录多智能体系统中的权限与责任",
        "accent": "#06B6D4",
        "accent2": "#A78BFA",
        "public": False,
    },
}


def inline_markup(text: str) -> str:
    placeholders: list[str] = []

    def hold_code(match: re.Match[str]) -> str:
        placeholders.append(f"<code>{html.escape(match.group(1))}</code>")
        return f"@@CODE{len(placeholders) - 1}@@"

    text = re.sub(r"`([^`]+)`", hold_code, text)
    links: list[str] = []

    def hold_link(match: re.Match[str]) -> str:
        label = html.escape(match.group(1))
        url = html.escape(match.group(2), quote=True)
        links.append(f'<a href="{url}">{label}</a>')
        return f"@@LINK{len(links) - 1}@@"

    text = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", hold_link, text)
    text = html.escape(text)
    text = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", text)
    text = re.sub(r"(?<!\*)\*([^*]+)\*(?!\*)", r"<em>\1</em>", text)
    for index, value in enumerate(placeholders):
        text = text.replace(f"@@CODE{index}@@", value)
    for index, value in enumerate(links):
        text = text.replace(f"@@LINK{index}@@", value)
    return text


def _is_table_start(lines: list[str], index: int) -> bool:
    return (
        index + 1 < len(lines)
        and lines[index].strip().startswith("|")
        and bool(
            re.fullmatch(
                r"\|(?:\s*:?-{3,}:?\s*\|)+",
                lines[index + 1].strip(),
            )
        )
    )


def _table_cells(line: str) -> list[str]:
    return [cell.strip() for cell in line.strip().strip("|").split("|")]


def render_table(lines: list[str], index: int) -> tuple[str, int]:
    header = _table_cells(lines[index])
    rows: list[list[str]] = []
    index += 2
    while index < len(lines) and lines[index].strip().startswith("|"):
        rows.append(_table_cells(lines[index]))
        index += 1
    head = "".join(f"<th>{inline_markup(cell)}</th>" for cell in header)
    body = []
    for row in rows:
        row += [""] * (len(header) - len(row))
        cells = "".join(
            f"<td>{inline_markup(cell)}</td>" for cell in row[: len(header)]
        )
        body.append(f"<tr>{cells}</tr>")
    return (
        '<div class="table-wrap"><table><thead><tr>'
        + head
        + "</tr></thead><tbody>"
        + "".join(body)
        + "</tbody></table></div>",
        index,
    )


def markdown_to_html(markdown: str) -> tuple[str, list[str], str]:
    lines = markdown.replace("\r\n", "\n").split("\n")
    title = ""
    cover_lines: list[str] = []
    out: list[str] = []
    index = 0
    seen_h2 = False

    while index < len(lines):
        line = lines[index]
        stripped = line.strip()
        if not stripped:
            index += 1
            continue

        if stripped.startswith("```"):
            index += 1
            code_lines: list[str] = []
            while index < len(lines) and not lines[index].strip().startswith("```"):
                code_lines.append(lines[index])
                index += 1
            index += 1
            out.append(
                "<pre><code>" + html.escape("\n".join(code_lines)) + "</code></pre>"
            )
            continue

        if stripped.startswith("# ") and not title:
            title = stripped[2:].strip()
            seen_h2 = False
            index += 1
            continue

        if stripped.startswith("### "):
            seen_h2 = True
            out.append(f"<h3>{inline_markup(stripped[4:].strip())}</h3>")
            index += 1
            continue

        if stripped.startswith("## "):
            seen_h2 = True
            out.append(f"<h2>{inline_markup(stripped[3:].strip())}</h2>")
            index += 1
            continue

        if not seen_h2 and not out:
            cover_lines.append(stripped)
            index += 1
            continue

        if stripped == "---":
            out.append("<hr>")
            index += 1
            continue

        if _is_table_start(lines, index):
            table_html, index = render_table(lines, index)
            out.append(table_html)
            continue

        if stripped.startswith("- "):
            items: list[str] = []
            while index < len(lines):
                candidate = lines[index].strip()
                if candidate.startswith("- "):
                    items.append(inline_markup(candidate[2:].strip()))
                    index += 1
                elif candidate.startswith("  ") and items:
                    items[-1] += " " + inline_markup(candidate.strip())
                    index += 1
                else:
                    break
            out.append("<ul>" + "".join(f"<li>{item}</li>" for item in items) + "</ul>")
            continue

        if re.match(r"^\d+\.\s+", stripped):
            items = []
            while index < len(lines):
                candidate = lines[index].strip()
                match = re.match(r"^\d+\.\s+(.*)$", candidate)
                if match:
                    items.append(inline_markup(match.group(1)))
                    index += 1
                elif candidate.startswith("  ") and items:
                    items[-1] += " " + inline_markup(candidate.strip())
                    index += 1
                else:
                    break
            out.append("<ol>" + "".join(f"<li>{item}</li>" for item in items) + "</ol>")
            continue

        if stripped.startswith(">"):
            quote_lines = []
            while index < len(lines) and lines[index].strip().startswith(">"):
                quote_lines.append(lines[index].strip()[1:].strip())
                index += 1
            out.append(
                "<blockquote>"
                + "<br>".join(inline_markup(item) for item in quote_lines)
                + "</blockquote>"
            )
            continue

        paragraph = [stripped]
        index += 1
        while index < len(lines):
            candidate = lines[index].strip()
            if (
                not candidate
                or candidate.startswith(("#", "- ", ">", "```", "|"))
                or re.match(r"^\d+\.\s+", candidate)
                or candidate == "---"
            ):
                break
            paragraph.append(candidate)
            index += 1
        out.append(f"<p>{inline_markup(' '.join(paragraph))}</p>")

    return title or "ICS Product Manual", cover_lines, "\n".join(out)


def document_html(
    *,
    title: str,
    cover_lines: list[str],
    body: str,
    language: str,
    product_key: str,
) -> str:
    product = PRODUCTS[product_key]
    is_zh = language == "zh"
    subtitle = product["zh_subtitle"] if is_zh else product["en_subtitle"]
    edition_label = (
        "受控内部版"
        if is_zh and not product["public"]
        else (
            "Controlled internal edition"
            if not product["public"]
            else ("产品说明书" if is_zh else "Product Manual")
        )
    )
    cover_meta = "".join(f"<p>{inline_markup(line)}</p>" for line in cover_lines)
    document_label = (
        "ICS 标准化产品说明书系列" if is_zh else "ICS Standard Product Manual Series"
    )
    return f"""<!doctype html>
<html lang="{"zh-CN" if is_zh else "en"}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)}</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Noto+Serif+SC:wght@400;600;700&display=swap" rel="stylesheet">
<style>
@page {{
  size: A4;
  margin: 17mm 16mm 19mm 18mm;
}}
* {{ box-sizing: border-box; }}
html {{ -webkit-print-color-adjust: exact; print-color-adjust: exact; }}
body {{
  margin: 0;
  color: #102238;
  background: #f7f9fc;
  font-family: {"'FangSong','仿宋','FangSong_GB2312','STFangsong','Source Han Serif SC','Noto Serif SC',serif" if is_zh else "'Times New Roman',Times,serif"};
  font-size: {10.5 if is_zh else 11.2}pt;
  line-height: {1.72 if is_zh else 1.58};
  letter-spacing: {0.01 if is_zh else 0}em;
}}
.cover {{
  min-height: 252mm;
  page-break-after: always;
  position: relative;
  overflow: hidden;
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  padding: 17mm 15mm 14mm;
  color: #e2e8f0;
  border: 1px solid rgba(167,139,250,.28);
  border-radius: 0;
  background:
    radial-gradient(circle at 79% 18%, {product["accent2"]}29, transparent 24%),
    radial-gradient(circle at 8% 78%, {product["accent"]}34, transparent 31%),
    linear-gradient(142deg,#081426 0%,#132746 53%,#0d1f3c 100%);
}}
.cover::before {{
  content:"";
  position:absolute;
  width:96mm;
  height:96mm;
  right:-20mm;
  top:28mm;
  border:1px solid {product["accent"]}45;
  border-radius:50%;
  box-shadow:0 0 0 15mm {product["accent"]}12, 0 0 0 31mm {product["accent2"]}0d;
}}
.cover::after {{
  content:"";
  position:absolute;
  width:5mm;
  height:5mm;
  right:33mm;
  top:34mm;
  border-radius:50%;
  background:{product["accent2"]};
  box-shadow:0 0 14px {product["accent2"]};
}}
.cover-top,.cover-main,.cover-meta {{ position:relative; z-index:1; }}
.cover-brand {{
  display:flex;
  gap:5mm;
  align-items:center;
  font-family:'Times New Roman',Times,serif;
  font-size:8.8pt;
  font-weight:600;
  letter-spacing:.18em;
  color:#fff;
}}
.orbital {{
  width:11mm;
  height:11mm;
  border:1px solid rgba(167,139,250,.55);
  border-radius:50%;
  position:relative;
}}
.orbital::before {{
  content:"";
  position:absolute;
  inset:2.4mm;
  border:1px solid rgba(34,211,238,.45);
  border-radius:50%;
}}
.orbital::after {{
  content:"";
  position:absolute;
  width:1.6mm;
  height:1.6mm;
  top:-.6mm;
  left:50%;
  transform:translateX(-50%);
  border-radius:50%;
  background:#22d3ee;
  box-shadow:0 0 8px #22d3ee;
}}
.cover-kicker {{
  color:{product["accent2"]};
  font-family:'Times New Roman',Times,serif;
  font-size:9pt;
  font-weight:600;
  letter-spacing:.16em;
  text-transform:uppercase;
  margin-bottom:8mm;
}}
.cover h1 {{
  max-width:155mm;
  margin:0;
  border:0;
  padding:0;
  color:transparent;
  background:linear-gradient(135deg,#fff 10%,{product["accent"]} 55%,{product["accent2"]} 100%);
  background-clip:text;
  -webkit-background-clip:text;
  -webkit-text-fill-color:transparent;
  font-family:{"'Noto Serif SC','Source Han Serif SC',serif" if is_zh else "'Times New Roman',Times,serif"};
  font-size:{23 if is_zh else 24}pt;
  line-height:1.45;
  letter-spacing:{0.025 if is_zh else 0.01}em;
}}
.cover-en-title {{
  margin:4mm 0 0;
  color:rgba(255,255,255,.9);
  font-family:'Times New Roman',Times,serif;
  font-size:12.5pt;
  font-weight:700;
  letter-spacing:.035em;
}}
.cover-sub {{
  max-width:138mm;
  margin:8mm 0 0;
  color:#e2e8f0;
  font-family:{"FangSong,Noto Serif SC,serif" if is_zh else "'Times New Roman',Times,serif"};
  font-size:12pt;
  line-height:1.7;
}}
.cover-lines {{
  max-width:140mm;
  margin-top:10mm;
  padding-left:5mm;
  border-left:2px solid rgba(245,158,11,.72);
  color:rgba(226,232,240,.82);
  font-size:8.7pt;
}}
.cover-lines p {{ margin:1.2mm 0; text-align:left; }}
.cover-lines strong {{ color:#ffffff; }}
.cover-lines a {{ color:{product["accent2"]}; }}
.cover-meta {{
  display:flex;
  justify-content:space-between;
  align-items:end;
  border-top:1px solid rgba(167,139,250,.28);
  padding-top:5mm;
  font-size:8.2pt;
  letter-spacing:.06em;
  color:rgba(226,232,240,.68);
}}
.content {{ width:100%; }}
.content > h2:first-child {{ margin-top:0; }}
h1,h2,h3 {{ break-after:avoid-page; page-break-after:avoid; }}
h2 {{
  margin:8.5mm 0 4.5mm;
  padding:0 0 3mm 4mm;
  border-left:3px solid {product["accent"]};
  border-bottom:1px solid #cfdbea;
  color:#102238;
  font-family:{"Noto Serif SC,Source Han Serif SC,serif" if is_zh else "'Times New Roman',Times,serif"};
  font-size:{14.5 if is_zh else 15}pt;
  line-height:1.45;
  letter-spacing:.025em;
}}
h3 {{
  margin:6mm 0 2.4mm;
  color:#173b5b;
  font-family:{"Noto Serif SC,Source Han Serif SC,serif" if is_zh else "'Times New Roman',Times,serif"};
  font-size:11.8pt;
  line-height:1.5;
}}
p {{
  margin:0 0 3mm;
  text-align:{"justify" if is_zh else "left"};
  orphans:3;
  widows:3;
}}
strong {{ color:#0c304e; }}
ul,ol {{ margin:1mm 0 4mm; padding-left:7mm; }}
li {{ margin:0 0 1.6mm; break-inside:avoid; }}
blockquote {{
  margin:4mm 0;
  padding:3.4mm 5mm;
  border-left:3px solid {product["accent2"]};
  background:linear-gradient(90deg,{product["accent2"]}12,transparent);
  color:#29465e;
  font-family:{"FangSong,Noto Serif SC,serif" if is_zh else "'Times New Roman',Times,serif"};
  font-size:{10.8 if is_zh else 11.4}pt;
}}
hr {{ border:0; border-top:1px solid #cfdbea; margin:6mm 0; }}
code {{
  font-family:"Cascadia Mono","Consolas",monospace;
  font-size:8.8pt;
  color:#0f4c5c;
  background:#eaf2f5;
  padding:.2mm 1.2mm;
  border-radius:1.4mm;
}}
pre {{
  margin:3mm 0;
  padding:4mm;
  border:1px solid #cbdae4;
  border-radius:2.5mm;
  background:#eef4f7;
  white-space:pre-wrap;
  word-break:break-word;
  break-inside:avoid;
}}
pre code {{ background:none; padding:0; }}
.table-wrap {{ margin:3mm 0 5mm; break-inside:avoid; }}
table {{ width:100%; border-collapse:collapse; table-layout:fixed; font-size:8.4pt; line-height:1.55; }}
th,td {{ border:1px solid #c9d5df; padding:2.2mm 2.4mm; vertical-align:top; word-break:break-word; }}
th {{ color:#102238; background:#e9eff4; text-align:left; }}
tr:nth-child(even) td {{ background:#fbfcfe; }}
a {{ color:#176b78; text-decoration:none; }}
</style>
</head>
<body>
<section class="cover">
  <div class="cover-top">
    <div class="cover-brand">
      <span class="orbital" aria-hidden="true"></span>
      <span>ICS · INTERSTELLAR CIVILIZATION STUDIES</span>
    </div>
  </div>
  <div class="cover-main">
    <div class="cover-kicker">{document_label} · {edition_label}</div>
    <h1>{html.escape(title)}</h1>
    {f'<p class="cover-en-title">{html.escape(product["en_title"])}</p>' if is_zh else ""}
    <p class="cover-sub">{html.escape(subtitle)}</p>
    <div class="cover-lines">{cover_meta}</div>
  </div>
  <div class="cover-meta">
    <span>ICS-TEC · 2026</span>
    <span>{product["slug"]}</span>
  </div>
</section>
<main class="content">{body}</main>
</body>
</html>
"""


def add_pdf_furniture(
    pdf_path: Path,
    *,
    title: str,
    language: str,
    product_key: str,
) -> None:
    try:
        from pypdf import PdfReader, PdfWriter
        from reportlab.lib.pagesizes import A4
        from reportlab.pdfgen import canvas
    except ModuleNotFoundError as exc:
        raise RuntimeError(
            "PDF post-processing requires pypdf and reportlab; run this script "
            "with the Codex bundled Python runtime"
        ) from exc

    reader = PdfReader(str(pdf_path))
    writer = PdfWriter()
    page_total = len(reader.pages)
    product = PRODUCTS[product_key]
    for page_index, source_page in enumerate(reader.pages):
        if page_index > 0:
            overlay_buffer = io.BytesIO()
            overlay_canvas = canvas.Canvas(overlay_buffer, pagesize=A4)
            width, _ = A4
            overlay_canvas.setStrokeColorRGB(0.78, 0.83, 0.88)
            overlay_canvas.setLineWidth(0.35)
            overlay_canvas.line(51, 39, width - 51, 39)
            overlay_canvas.setFillColorRGB(0.40, 0.47, 0.55)
            overlay_canvas.setFont("Times-Roman", 7.2)
            overlay_canvas.drawString(
                51,
                27,
                "ICS  ·  INTERSTELLAR CIVILIZATION STUDIES",
            )
            overlay_canvas.drawRightString(
                width - 51,
                27,
                f"{product_key}  /  {page_index + 1:02d}  /  {page_total:02d}",
            )
            overlay_canvas.save()
            overlay_buffer.seek(0)
            source_page.merge_page(PdfReader(overlay_buffer).pages[0], over=True)
        writer.add_page(source_page)

    writer.add_metadata(
        {
            "/Title": title,
            "/Author": "Xue Zhi Xin (ICS-TEC)",
            "/Subject": product["zh_subtitle"]
            if language == "zh"
            else product["en_subtitle"],
            "/Creator": "ICS Product Manual System",
        }
    )
    temporary_path = pdf_path.with_suffix(".numbered.pdf")
    with temporary_path.open("wb") as handle:
        writer.write(handle)
    temporary_path.replace(pdf_path)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--product-prefix",
        action="append",
        choices=tuple(PRODUCTS),
        help="Render only the selected product prefix; repeat for multiple products.",
    )
    args = parser.parse_args()
    selected = set(args.product_prefix or PRODUCTS)
    HTML_ROOT.mkdir(parents=True, exist_ok=True)
    if not CHROME.exists():
        raise RuntimeError(f"Chrome not found: {CHROME}")
    created = 0
    for language in ("english", "chinese"):
        source_dir = SOURCE_ROOT / language
        output_dir = OUTPUT_ROOT / language
        output_dir.mkdir(parents=True, exist_ok=True)
        lang = "zh" if language == "chinese" else "en"
        for source in sorted(source_dir.glob("*.md")):
            product_key = source.name[:2]
            if product_key not in PRODUCTS:
                raise RuntimeError(f"Unknown product prefix: {source.name}")
            if product_key not in selected:
                continue
            title, cover_lines, body = markdown_to_html(
                source.read_text(encoding="utf-8")
            )
            html_path = HTML_ROOT / f"{source.stem}.html"
            html_path.write_text(
                document_html(
                    title=title,
                    cover_lines=cover_lines,
                    body=body,
                    language=lang,
                    product_key=product_key,
                ),
                encoding="utf-8",
            )
            pdf_path = output_dir / f"{source.stem}_v2.pdf"
            command = [
                str(CHROME),
                "--headless=new",
                "--disable-gpu",
                "--disable-gpu-compositing",
                "--no-sandbox",
                "--allow-file-access-from-files",
                "--no-pdf-header-footer",
                "--run-all-compositor-stages-before-draw",
                "--virtual-time-budget=5000",
                f"--user-data-dir={OUTPUT_ROOT / '.chrome-' / source.stem}",
                f"--print-to-pdf={pdf_path}",
                html_path.resolve().as_uri(),
            ]
            result = subprocess.run(
                command,
                check=False,
                capture_output=True,
                encoding="utf-8",
                errors="replace",
                timeout=120,
            )
            if result.returncode != 0 or not pdf_path.exists():
                raise RuntimeError(
                    f"PDF generation failed for {source.name}: "
                    f"{result.stderr or result.stdout}"
                )
            add_pdf_furniture(
                pdf_path,
                title=title,
                language=lang,
                product_key=product_key,
            )
            print(f"created {pdf_path.relative_to(ROOT)}")
            created += 1
    expected = len(selected) * 2
    if created != expected:
        raise RuntimeError(f"Expected {expected} manuals, created {created}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
