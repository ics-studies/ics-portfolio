from __future__ import annotations

import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RELEASE_DATE = "2026-12-04"
RELEASE_SLUG = f"{RELEASE_DATE}-institutional-v010-r2"
OUTPUT = ROOT / f"build/github-portfolio-public-{RELEASE_SLUG}-release"

ROOT_FILES = (
    ".gitattributes",
    ".gitignore",
    "CHANGELOG.md",
    "LICENSE",
    "NOTICE",
    "README.md",
    "pyproject.toml",
)
ROOT_DIRECTORIES = (
    ".agents",
    ".codex-plugin",
    "adapters",
    "assets",
    "examples",
    "plugins",
    "scripts",
    "src",
)
PUBLIC_DOCS = (
    "AI_ALIGNMENT_REVISABILITY_AUDIT.md",
    "AI_REVISABILITY_REAL_WORLD_VALIDATION_V070.md",
    "CODEX_PLUGIN.md",
    "COMMERCIAL_DEPLOYMENT.md",
    "CRE_OS_COMPLETION.md",
    "CRE_OS_CORE.md",
    "CRE_OS_V1_REWRITE.md",
    "CROSS_CLIENT_DISTRIBUTION.md",
    "CRV_OBSERVATION.md",
    "DS_EOS_PP_GRADER.md",
    "DS_EOS_SYSTEM.md",
    "EVIDENCE_PACK_WORKFLOW.md",
    "FCP_STACK.md",
    "IGT_SOVEREIGN.md",
    "INSTITUTIONAL_PILOT_OFFER.md",
    "MEMETIC_FIREWALL.md",
    "SYNBIO_GUARDIAN.md",
    "LIMITATIONS.md",
    "METHODOLOGY.md",
    "EXTERNAL_AI_VALIDATION_V064.md",
    "PLUGIN_RELEASE_NOTES_V064.md",
    "PLUGIN_RELEASE_NOTES_AI_V065.md",
    "PLUGIN_RELEASE_NOTES_ESG_V065.md",
    "PLUGIN_RELEASE_NOTES_V065.md",
    "PLUGIN_RELEASE_NOTES_AI_V070.md",
    "PLUGIN_RELEASE_NOTES_ESG_V070.md",
    "PLUGIN_RELEASE_NOTES_V070.md",
    "PORTFOLIO_COMMERCIAL_TRACKS_2026-11-27.md",
    "PORTFOLIO_STATUS.md",
    "PRODUCT_GUIDE.md",
    "RECURSIVE_FREEDOM_AUDIT.md",
    "RELEASE_CHECK_V065.md",
    "RELEASE_CHECK_V070.md",
)
PUBLIC_MANUALS = tuple(
    f"{index:02d}_{name}_EN_v2.pdf"
    for index, name in (
        (1, "AI_ALIGNMENT_REVISABILITY_AUDIT"),
        (2, "ESG_COMMITMENT_AUDIT"),
        (3, "CRE_OS"),
        (4, "DS_EOS"),
        (5, "FCP_STACK"),
        (6, "IGT_SOVEREIGN"),
        (7, "SYNBIO_GUARDIAN"),
        (8, "MEMETIC_FIREWALL"),
    )
)


def copy_directory(
    relative_source: str,
    *,
    destination: Path | None = None,
    ignore_patterns: tuple[str, ...] = (),
) -> None:
    source = ROOT / relative_source
    if not source.is_dir():
        raise FileNotFoundError(source)
    target = destination or OUTPUT / relative_source
    shutil.copytree(
        source,
        target,
        ignore=shutil.ignore_patterns(*ignore_patterns),
    )


def preflight() -> None:
    required_files = [
        *(ROOT / relative_path for relative_path in ROOT_FILES),
        *(ROOT / "docs" / filename for filename in PUBLIC_DOCS),
        *(ROOT / "output/manuals-v2/english" / filename for filename in PUBLIC_MANUALS),
    ]
    missing_files = [path for path in required_files if not path.is_file()]
    required_directories = [ROOT / relative_path for relative_path in ROOT_DIRECTORIES]
    missing_directories = [path for path in required_directories if not path.is_dir()]
    if missing_files or missing_directories:
        missing = [*missing_files, *missing_directories]
        formatted = "\n".join(f"- {path.relative_to(ROOT)}" for path in missing)
        raise FileNotFoundError(
            f"Public portfolio preflight failed; missing required sources:\n{formatted}"
        )


def main() -> int:
    preflight()
    if OUTPUT.exists():
        raise FileExistsError(f"{OUTPUT} already exists")
    OUTPUT.mkdir(parents=True)

    for relative_path in ROOT_FILES:
        source = ROOT / relative_path
        shutil.copy2(source, OUTPUT / relative_path)
    for relative_path in ROOT_DIRECTORIES:
        copy_directory(relative_path, ignore_patterns=("__pycache__", "*.pyc"))

    copy_directory(
        "cloudflare",
        ignore_patterns=(
            ".dev.vars",
            ".wrangler",
            "__pycache__",
            "*.pyc",
            "container-dist",
            "node_modules",
        ),
    )
    workflow_root = OUTPUT / ".github/workflows"
    workflow_root.mkdir(parents=True)
    shutil.copy2(
        ROOT / ".github/workflows/production-health.yml",
        workflow_root / "production-health.yml",
    )

    docs_root = OUTPUT / "docs"
    docs_root.mkdir()
    for filename in PUBLIC_DOCS:
        source = ROOT / "docs" / filename
        if not source.is_file():
            raise FileNotFoundError(source)
        shutil.copy2(source, docs_root / filename)

    manuals_root = docs_root / "manuals/english"
    manuals_root.mkdir(parents=True)
    for filename in PUBLIC_MANUALS:
        source = ROOT / "output/manuals-v2/english" / filename
        if not source.is_file():
            raise FileNotFoundError(source)
        shutil.copy2(source, manuals_root / filename)

    forbidden = []
    for path in OUTPUT.rglob("*"):
        if not path.is_file():
            continue
        relative = path.relative_to(OUTPUT).as_posix()
        if (
            path.suffix.lower() in {".docx", ".key", ".pem", ".p12", ".pfx"}
            or path.name in {"AGENTS.md", ".env", ".dev.vars", "service.sqlite3"}
            or path.name.endswith("_ZH.pdf")
            or "/calibration/" in f"/{relative}/"
            or "/holdout" in f"/{relative}/"
        ):
            forbidden.append(relative)
    if forbidden:
        raise RuntimeError(f"Forbidden public files: {sorted(forbidden)}")

    manifest = {
        "date": RELEASE_DATE,
        "status": "sanitized_public_subset",
        "public_language": (
            "English manuals; source-language test excerpts may be retained "
            "where required for methodological fidelity"
        ),
        "included_products": [
            "ai-alignment-revisability-audit",
            "esg-commitment-audit",
            "cre-os",
            "ds-eos",
            "fcp-stack",
            "igt-sovereign",
            "synbio-guardian",
            "memetic-firewall",
        ],
        "excluded": [
            "internal calibration data and expected-grade splits",
            "holdout registries and private benchmarks",
            "Chinese manuals and bilingual controlled masters",
            "internal legal, commercial and release-review notes",
            "customer data, credentials and unpublished manuscripts",
        ],
        "file_count": sum(1 for path in OUTPUT.rglob("*") if path.is_file()),
    }
    (OUTPUT / "PUBLIC_SCOPE.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(json.dumps(manifest, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
