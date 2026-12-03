from __future__ import annotations

import hashlib
import json
import shutil
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BRAND_ROOT = ROOT / "brand/github/repositories"
RELEASE_DATE = "2026-12-04"
RELEASE_SLUG = f"{RELEASE_DATE}-v070"
OUTPUT_ROOT = ROOT / f"build/github-repositories-{RELEASE_SLUG}"
DIST_ROOT = ROOT / f"dist-independent-{RELEASE_DATE}-release-final3"
WHEEL_ROOT = DIST_ROOT / "wheels"
PLUGIN_ROOT = DIST_ROOT / "plugins"


@dataclass(frozen=True)
class RepositorySpec:
    name: str
    examples: tuple[str, ...]
    artifacts: tuple[Path, ...]
    plugin_source: Path | None = None
    support_docs: tuple[tuple[str, str], ...] = ()


SPECS = (
    RepositorySpec(
        name="ai-alignment-revisability-audit",
        plugin_source=ROOT / "plugins/ai-alignment-revisability-audit",
        examples=(
            "examples/revisability_strong_policy.md",
            "examples/revisability_policy_v1.md",
            "examples/revisability_policy_v2.md",
        ),
        artifacts=(PLUGIN_ROOT / "ai-alignment-revisability-audit-0.7.0-plugin.zip",),
        support_docs=(
            ("docs/PLUGIN_RELEASE_NOTES_AI_V070.md", "docs/release-notes.md"),
            ("docs/COMMERCIAL_REFUND_POLICY_2026-11-27.md", "docs/refund-policy.md"),
        ),
    ),
    RepositorySpec(
        name="esg-commitment-audit",
        plugin_source=ROOT / "plugins/esg-commitment-audit",
        examples=(
            "examples/strong_commitment.txt",
            "examples/vague_statement.txt",
            "examples/conflicting_commitments.txt",
        ),
        artifacts=(PLUGIN_ROOT / "esg-commitment-audit-0.7.0-plugin.zip",),
        support_docs=(
            ("docs/PRODUCT_GUIDE.md", "docs/customer-guide.md"),
            ("docs/PLUGIN_RELEASE_NOTES_ESG_V070.md", "docs/release-notes.md"),
            ("docs/COMMERCIAL_REFUND_POLICY_2026-11-27.md", "docs/refund-policy.md"),
        ),
    ),
    RepositorySpec(
        name="cre-os",
        examples=("examples/ndss_decision.json",),
        artifacts=(WHEEL_ROOT / "ics_cre_os-1.1.0-py3-none-any.whl",),
        support_docs=(
            ("docs/CRE_OS_COMPLETION.md", "docs/completion.md"),
            ("docs/CRE_OS_CORE.md", "docs/core-contract.md"),
        ),
    ),
    RepositorySpec(
        name="ds-eos",
        examples=("examples/pp_grader_mars_sample.json",),
        artifacts=(WHEEL_ROOT / "ics_ds_eos-0.3.0-py3-none-any.whl",),
        support_docs=(
            ("docs/DS_EOS_SYSTEM.md", "docs/system-contract.md"),
            ("docs/DS_EOS_PP_GRADER.md", "docs/pp-grader.md"),
        ),
    ),
    RepositorySpec(
        name="fcp-stack",
        examples=("examples/event.json",),
        artifacts=(WHEEL_ROOT / "ics_fcp_stack-0.2.0-py3-none-any.whl",),
        support_docs=(),
    ),
)


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def copy_file(relative_source: str, relative_destination: str, repo_root: Path) -> None:
    source = ROOT / relative_source
    if not source.is_file():
        raise FileNotFoundError(source)
    destination = repo_root / relative_destination
    destination.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source, destination)


def build_repository(spec: RepositorySpec) -> dict[str, object]:
    source = BRAND_ROOT / spec.name
    destination = OUTPUT_ROOT / spec.name
    if not source.is_dir():
        raise FileNotFoundError(source)
    shutil.copytree(source, destination)

    if spec.plugin_source is not None:
        plugin_destination = destination / "plugins" / spec.name
        shutil.copytree(
            spec.plugin_source,
            plugin_destination,
            ignore=shutil.ignore_patterns("__pycache__", "*.pyc"),
        )

    for relative_path in spec.examples:
        copy_file(relative_path, relative_path, destination)
    for source_document, destination_document in spec.support_docs:
        copy_file(source_document, destination_document, destination)

    artifact_records = []
    for artifact in spec.artifacts:
        if not artifact.is_file():
            raise FileNotFoundError(artifact)
        destination_artifact = destination / "dist" / artifact.name
        destination_artifact.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(artifact, destination_artifact)
        artifact_records.append(
            {
                "file": destination_artifact.name,
                "sha256": sha256(destination_artifact),
            }
        )

    (destination / ".gitignore").write_text(
        ".venv/\n__pycache__/\n*.py[cod]\n.DS_Store\n",
        encoding="utf-8",
    )
    forbidden = [
        path.relative_to(destination).as_posix()
        for path in destination.rglob("*")
        if path.is_file()
        and (
            path.name.endswith("_ZH.pdf")
            or path.suffix.lower() in {".docx", ".pem", ".key", ".p12", ".pfx"}
            or path.name in {".env", ".dev.vars", "service.sqlite3"}
        )
    ]
    if forbidden:
        raise RuntimeError(f"{spec.name}: forbidden public files {forbidden}")

    return {
        "name": spec.name,
        "files": sum(1 for path in destination.rglob("*") if path.is_file()),
        "artifacts": artifact_records,
    }


def main() -> int:
    if OUTPUT_ROOT.exists():
        raise FileExistsError(
            f"{OUTPUT_ROOT} already exists; choose a new reviewed output directory"
        )
    OUTPUT_ROOT.mkdir(parents=True)
    manifest = {
        "date": RELEASE_DATE,
        "organization": "ics-studies",
        "public_language": (
            "English manuals only; source-language test examples may be retained"
        ),
        "repositories": [build_repository(spec) for spec in SPECS],
    }
    (OUTPUT_ROOT / "MANIFEST.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(json.dumps(manifest, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
