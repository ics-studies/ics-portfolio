from __future__ import annotations

import html
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "brand" / "assets" / "github"
HTML_OUTPUT = OUTPUT / "source"
FONT_CSS = ROOT / "brand" / "visual-system" / "fonts" / "fonts.css"
CHROME = Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe")

ASSETS = (
    {
        "slug": "ics-studies",
        "label": "INTERSTELLAR CIVILIZATION STUDIES",
        "accent": "#A78BFA",
        "accent2": "#22D3EE",
        "title": "Research at the scale<br>of civilization.",
        "subtitle": "Evidence-linked governance for AI, climate, deep space and long-horizon decisions.",
        "meta": "AI AUDIT  /  ESG AUDIT  /  CRE-OS  /  DS-EOS  /  FCP-STACK",
        "signal": "ICS",
    },
    {
        "slug": "ai-alignment-revisability-audit",
        "label": "AI GOVERNANCE  /  REVISABILITY",
        "accent": "#A78BFA",
        "accent2": "#22D3EE",
        "title": "Can an AI policy change<br>without locking people in?",
        "subtitle": "Review revision authority, challenge routes, rollback and operating evidence.",
        "meta": "28 WRITTEN CONTROLS  /  EVIDENCE PACKS  /  MCP + CODEX",
        "signal": "01",
    },
    {
        "slug": "esg-commitment-audit",
        "label": "ESG  /  CLIMATE COMMITMENTS",
        "accent": "#22D3EE",
        "accent2": "#FBBF24",
        "title": "Trace every promise<br>back to its source.",
        "subtitle": "Turn long sustainability reports into a source-linked commitment evidence matrix.",
        "meta": "TARGETS  /  BASELINES  /  OWNERS  /  REMEDIES  /  REVIEW ROUTES",
        "signal": "02",
    },
    {
        "slug": "cre-os",
        "label": "SHARED NORMATIVE INFRASTRUCTURE",
        "accent": "#7C3AED",
        "accent2": "#22D3EE",
        "title": "One evidence core.<br>Many long-horizon decisions.",
        "subtitle": "Evidence, uncertainty, red-line constraints, portable audit records and version governance.",
        "meta": "SIX METRICS  /  UNCERTAINTY ENGINE  /  CR-CSP  /  NDSS  /  VGT",
        "signal": "03",
    },
    {
        "slug": "ds-eos",
        "label": "DEEP-SPACE GOVERNANCE",
        "accent": "#22D3EE",
        "accent2": "#60A5FA",
        "title": "Review the mission before<br>the decision becomes irreversible.",
        "subtitle": "Planetary protection, cosmic-scale impact, reversibility, fairness and institutional review.",
        "meta": "PP-GRADER  /  CSIA-DEEP  /  REV-CHECK  /  SRE-FAIR  /  C-IRB-SPACE",
        "signal": "04",
    },
    {
        "slug": "fcp-stack",
        "label": "FIRST CONTACT PROTOCOLS",
        "accent": "#06B6D4",
        "accent2": "#FBBF24",
        "title": "A protocol for what<br>remains uncertain.",
        "subtitle": "Signal verification, biosignature evidence, translation, public response and coordination.",
        "meta": "VERIFY  /  PRESERVE  /  INTERPRET  /  COMMUNICATE  /  COORDINATE",
        "signal": "05",
    },
)


def page(asset: dict[str, str]) -> str:
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<link rel="stylesheet" href="{FONT_CSS.as_uri()}">
<style>
*{{box-sizing:border-box}}
html,body{{margin:0;width:1280px;height:640px;overflow:hidden}}
body{{
  color:#e2e8f0;
  font-family:'Inter',sans-serif;
  background:
    radial-gradient(circle at 82% 17%,{asset["accent2"]}29,transparent 25%),
    radial-gradient(circle at 10% 86%,{asset["accent"]}2e,transparent 32%),
    linear-gradient(135deg,#081426 0%,#132746 56%,#0c1e39 100%);
}}
.card{{position:relative;width:100%;height:100%;padding:58px 68px 44px;overflow:hidden}}
.grid{{
  position:absolute;inset:0;
  background-image:
    linear-gradient({asset["accent"]}0c 1px,transparent 1px),
    linear-gradient(90deg,{asset["accent"]}0c 1px,transparent 1px);
  background-size:64px 64px;
  mask-image:linear-gradient(90deg,transparent 18%,black 60%,transparent);
}}
.stars{{
  position:absolute;inset:0;
  background-image:
    radial-gradient(circle at 16% 22%,rgba(255,255,255,.72) 0 1px,transparent 1.5px),
    radial-gradient(circle at 74% 58%,rgba(34,211,238,.78) 0 1.4px,transparent 2px),
    radial-gradient(circle at 91% 33%,rgba(167,139,250,.7) 0 1px,transparent 1.6px),
    radial-gradient(circle at 53% 12%,rgba(255,255,255,.46) 0 1px,transparent 1.5px);
}}
.orbital{{
  position:absolute;
  width:470px;height:470px;
  right:-80px;top:86px;
  border:1px solid {asset["accent"]}55;
  border-radius:50%;
  box-shadow:0 0 0 56px {asset["accent"]}0d,0 0 0 108px {asset["accent2"]}09;
}}
.orbital::before{{
  content:"";position:absolute;inset:78px;border:1px solid {asset["accent2"]}4d;border-radius:50%;
}}
.orbital::after{{
  content:"";position:absolute;width:18px;height:18px;border-radius:50%;
  top:32px;right:92px;background:{asset["accent2"]};box-shadow:0 0 22px {asset["accent2"]};
}}
.path{{
  position:absolute;right:32px;top:258px;width:400px;height:1px;
  background:linear-gradient(90deg,transparent,{asset["accent"]}66,{asset["accent2"]}88,transparent);
  transform:rotate(-17deg);transform-origin:right;
}}
.brand{{display:flex;align-items:center;gap:16px;position:relative;z-index:2}}
.mark{{position:relative;width:42px;height:42px;border:1px solid {asset["accent"]}88;border-radius:50%}}
.mark::before{{content:"";position:absolute;inset:9px;border:1px solid {asset["accent2"]}66;border-radius:50%}}
.mark::after{{
  content:"";position:absolute;width:7px;height:7px;border-radius:50%;left:50%;top:-3px;
  transform:translateX(-50%);background:{asset["accent2"]};box-shadow:0 0 11px {asset["accent2"]};
}}
.brand-copy{{font-family:'Space Grotesk',sans-serif}}
.brand-copy strong{{
  display:block;font-family:'Orbitron',sans-serif;font-size:22px;letter-spacing:.13em;color:white
}}
.brand-copy span{{display:block;margin-top:2px;font-size:11px;letter-spacing:.11em;color:rgba(226,232,240,.55)}}
.content{{position:relative;z-index:2;width:800px;margin-top:74px}}
.label{{
  color:{asset["accent2"]};font-family:'Space Grotesk',sans-serif;font-size:15px;font-weight:600;
  letter-spacing:.17em
}}
h1{{
  margin:21px 0 20px;color:white;font-family:'Space Grotesk',sans-serif;
  font-size:58px;line-height:1.08;letter-spacing:-.035em;font-weight:600
}}
.subtitle{{max-width:760px;margin:0;color:rgba(226,232,240,.82);font-size:22px;line-height:1.52}}
.bottom{{
  position:absolute;z-index:2;left:68px;right:68px;bottom:34px;display:flex;
  justify-content:space-between;align-items:flex-end;border-top:1px solid rgba(255,255,255,.13);
  padding-top:14px;font-family:'Space Grotesk',sans-serif;font-size:12px;letter-spacing:.08em;
  color:rgba(226,232,240,.5)
}}
.signal{{
  position:absolute;z-index:2;right:72px;bottom:74px;color:{asset["accent2"]};
  font-family:'Orbitron',sans-serif;font-size:42px;letter-spacing:.08em;opacity:.78
}}
.gold{{color:{asset["accent2"]}}}
</style>
</head>
<body>
<main class="card">
  <div class="grid"></div><div class="stars"></div><div class="orbital"></div><div class="path"></div>
  <div class="brand">
    <span class="mark" aria-hidden="true"></span>
    <span class="brand-copy"><strong>ICS</strong><span>INTERSTELLAR CIVILIZATION STUDIES</span></span>
  </div>
  <div class="content">
    <div class="label">{html.escape(asset["label"])}</div>
    <h1>{asset["title"]}</h1>
    <p class="subtitle">{html.escape(asset["subtitle"])}</p>
  </div>
  <div class="signal">{html.escape(asset["signal"])}</div>
  <div class="bottom">
    <span>{html.escape(asset["meta"])}</span>
    <span>ICS-TEC · 2026</span>
  </div>
</main>
</body>
</html>"""


def main() -> int:
    HTML_OUTPUT.mkdir(parents=True, exist_ok=True)
    if not CHROME.exists():
        raise RuntimeError(f"Chrome not found: {CHROME}")
    for asset in ASSETS:
        html_path = HTML_OUTPUT / f"{asset['slug']}-social.html"
        html_path.write_text(page(asset), encoding="utf-8")
        png_path = OUTPUT / f"{asset['slug']}-social.png"
        command = [
            str(CHROME),
            "--headless=new",
            "--disable-gpu",
            "--disable-gpu-compositing",
            "--hide-scrollbars",
            "--no-first-run",
            "--no-sandbox",
            "--allow-file-access-from-files",
            "--force-device-scale-factor=1",
            "--window-size=1280,640",
            "--virtual-time-budget=3000",
            f"--user-data-dir={OUTPUT / '.chrome' / asset['slug']}",
            f"--screenshot={png_path}",
            html_path.resolve().as_uri(),
        ]
        result = subprocess.run(
            command,
            check=False,
            capture_output=True,
            encoding="utf-8",
            errors="replace",
            timeout=90,
        )
        if result.returncode != 0 or not png_path.exists():
            raise RuntimeError(
                f"Social-card generation failed for {asset['slug']}: "
                f"{result.stderr or result.stdout}"
            )
        print(f"created {png_path.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
