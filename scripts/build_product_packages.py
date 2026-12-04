from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import sysconfig
import tempfile
import uuid
import zipfile
from dataclasses import dataclass
from datetime import UTC, date, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


@dataclass(frozen=True)
class PythonProduct:
    distribution: str
    version: str
    package: str
    mit_arbiter_product_id: str
    description: str
    documentation: Path
    dependencies: tuple[str, ...]
    scripts: tuple[tuple[str, str], ...]
    smoke_commands: tuple[tuple[str, ...], ...]


@dataclass(frozen=True)
class PluginProduct:
    name: str
    version: str
    source: Path
    include_runtime_wheel: bool = False


PYTHON_PRODUCTS = (
    PythonProduct(
        distribution="ics-cre-os",
        version="1.1.0",
        package="ics_cre_os",
        mit_arbiter_product_id="cre-os",
        description=(
            "ICS shared evidence, uncertainty, metric and version-governance core"
        ),
        documentation=ROOT / "docs/CRE_OS_CORE.md",
        dependencies=("pydantic>=2.6,<3", "PyYAML>=6,<7"),
        scripts=(
            ("ics-cre-os", "ics_cre_os.cli:main"),
            ("ics-cre-os-api", "ics_cre_os.api:main"),
        ),
        smoke_commands=(
            ("ics-cre-os", "--version"),
            ("ics-cre-os", "status"),
            (
                "ics-cre-os",
                "mit-arbiter",
                "assess",
                "examples/mit-arbiter/bundle.yaml",
                "--format",
                "json",
            ),
        ),
    ),
    PythonProduct(
        distribution="ics-ds-eos",
        version="0.3.0",
        package="ics_ds_eos",
        mit_arbiter_product_id="ds-eos",
        description=("Deep Space Ethics Operating System local five-module reference"),
        documentation=ROOT / "docs/DS_EOS_SYSTEM.md",
        dependencies=("ics-cre-os==1.1.0",),
        scripts=(
            ("ds-eos", "ics_ds_eos.cli_unified:main"),
            ("ds-eos-pp-grader", "ics_ds_eos.cli:main"),
        ),
        smoke_commands=(
            ("ds-eos", "status"),
            (
                "ds-eos",
                "mit-arbiter",
                "assess",
                "examples/mit-arbiter/bundle.yaml",
                "--format",
                "json",
            ),
        ),
    ),
    PythonProduct(
        distribution="ics-fcp-stack",
        version="0.2.0",
        package="ics_fcp_stack",
        mit_arbiter_product_id="fcp-stack",
        description="First Contact Protocol Stack local reference protocol",
        documentation=ROOT / "docs/FCP_STACK.md",
        dependencies=("ics-cre-os==1.1.0",),
        scripts=(("fcp-stack", "ics_fcp_stack.cli:main"),),
        smoke_commands=(
            ("fcp-stack", "status"),
            (
                "fcp-stack",
                "mit-arbiter",
                "assess",
                "examples/mit-arbiter/bundle.yaml",
                "--format",
                "json",
            ),
        ),
    ),
    PythonProduct(
        distribution="ics-igt-sovereign",
        version="0.1.0",
        package="ics_igt_sovereign",
        mit_arbiter_product_id="igt-sovereign",
        description="Intergenerational decision-governance evidence workbench",
        documentation=ROOT / "docs/IGT_SOVEREIGN.md",
        dependencies=("ics-cre-os==1.1.0",),
        scripts=(("igt-sovereign", "ics_igt_sovereign.cli:main"),),
        smoke_commands=(
            ("igt-sovereign", "status"),
            (
                "igt-sovereign",
                "mit-arbiter",
                "assess",
                "examples/mit-arbiter/bundle.yaml",
                "--format",
                "json",
            ),
        ),
    ),
    PythonProduct(
        distribution="ics-synbio-guardian",
        version="0.1.0",
        package="ics_synbio_guardian",
        mit_arbiter_product_id="synbio-guardian",
        description=(
            "Controlled biosafety evidence and defensive governance workbench"
        ),
        documentation=ROOT / "docs/SYNBIO_GUARDIAN.md",
        dependencies=("ics-cre-os==1.1.0",),
        scripts=(("synbio-guardian", "ics_synbio_guardian.cli:main"),),
        smoke_commands=(
            ("synbio-guardian", "status"),
            (
                "synbio-guardian",
                "mit-arbiter",
                "assess",
                "examples/mit-arbiter/bundle.yaml",
                "--format",
                "json",
            ),
        ),
    ),
    PythonProduct(
        distribution="ics-memetic-firewall",
        version="0.1.0",
        package="ics_memetic_firewall",
        mit_arbiter_product_id="memetic-firewall",
        description=(
            "Neutral information-integrity provenance and correction workbench"
        ),
        documentation=ROOT / "docs/MEMETIC_FIREWALL.md",
        dependencies=("ics-cre-os==1.1.0",),
        scripts=(("memetic-firewall", "ics_memetic_firewall.cli:main"),),
        smoke_commands=(
            ("memetic-firewall", "status"),
            (
                "memetic-firewall",
                "mit-arbiter",
                "assess",
                "examples/mit-arbiter/bundle.yaml",
                "--format",
                "json",
            ),
        ),
    ),
)

PLUGIN_PRODUCTS = (
    PluginProduct(
        name="ai-alignment-revisability-audit",
        version="0.7.0",
        source=ROOT / "plugins/ai-alignment-revisability-audit",
        include_runtime_wheel=True,
    ),
    PluginProduct(
        name="esg-commitment-audit",
        version="0.7.0",
        source=ROOT / "plugins/esg-commitment-audit",
        include_runtime_wheel=True,
    ),
)

MIT_ARBITER_WHEEL_FILES = (
    "mit_arbiter.py",
    "mit_arbiter_cli.py",
    "mit_arbiter_models.py",
    "mit_arbiter_monitor.py",
    "mit_arbiter_pressure.py",
    "mit_arbiter_products.py",
    "mit_arbiter_report.py",
)

SMOKE_RUNTIME_DEPENDENCIES = (
    "_yaml",
    "annotated_types",
    "pydantic",
    "pydantic_core",
    "typing_extensions.py",
    "typing_inspection",
    "yaml",
)


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def run(
    command: list[str],
    *,
    cwd: Path | None = None,
    env: dict[str, str] | None = None,
) -> subprocess.CompletedProcess[str]:
    result = subprocess.run(
        command,
        cwd=cwd,
        env=env,
        text=True,
        capture_output=True,
        check=False,
    )
    if result.returncode != 0:
        raise RuntimeError(
            f"command failed ({result.returncode}): {' '.join(command)}\n"
            f"stdout:\n{result.stdout}\nstderr:\n{result.stderr}"
        )
    return result


def pyproject(product: PythonProduct) -> str:
    dependencies = ", ".join(json.dumps(item) for item in product.dependencies)
    scripts = "\n".join(f'{name} = "{target}"' for name, target in product.scripts)
    return f"""\
[build-system]
requires = ["setuptools>=68", "wheel"]
build-backend = "setuptools.build_meta"

[project]
name = {json.dumps(product.distribution)}
version = {json.dumps(product.version)}
description = {json.dumps(product.description)}
readme = "README.md"
requires-python = ">=3.11"
license = {{ file = "LICENSE" }}
authors = [{{ name = "Xue Zhi Xin (ICS-TEC)" }}]
dependencies = [{dependencies}]

[project.scripts]
{scripts}

[tool.setuptools]
package-dir = {{ "" = "src" }}
include-package-data = true

[tool.setuptools.packages.find]
where = ["src"]
"""


def stage_python_product(product: PythonProduct, stage: Path) -> None:
    source = ROOT / "src" / product.package
    target = stage / "src" / product.package
    shutil.copytree(source, target)
    shutil.copy2(ROOT / "LICENSE", stage / "LICENSE")
    shutil.copy2(ROOT / "NOTICE", stage / "NOTICE")
    shutil.copy2(product.documentation, stage / "README.md")
    (stage / "pyproject.toml").write_text(pyproject(product), encoding="utf-8")


def _normalize_mtimes(root: Path, timestamp: int) -> None:
    for path in sorted(root.rglob("*"), reverse=True):
        os.utime(path, (timestamp, timestamp))
    os.utime(root, (timestamp, timestamp))


def _source_date_epoch(build_date: str) -> int:
    parsed = datetime.strptime(build_date, "%Y-%m-%d").replace(tzinfo=UTC)
    return int(parsed.timestamp())


def build_wheel(
    product: PythonProduct,
    wheel_dir: Path,
    smoke_root: Path,
    source_date_epoch: int,
) -> Path:
    with tempfile.TemporaryDirectory(
        prefix=f"{product.distribution}-", dir=smoke_root
    ) as tmp:
        stage = Path(tmp)
        stage_python_product(product, stage)
        _normalize_mtimes(stage, source_date_epoch)
        wheel_output = stage / "wheel-output"
        wheel_output.mkdir()
        environment = os.environ.copy()
        environment["SOURCE_DATE_EPOCH"] = str(source_date_epoch)
        run(
            [
                sys.executable,
                "-m",
                "pip",
                "wheel",
                "--no-cache-dir",
                "--no-deps",
                "--no-build-isolation",
                str(stage),
                "-w",
                str(wheel_output),
            ],
            env=environment,
        )
        created = set(wheel_output.glob("*.whl"))
        if len(created) != 1:
            raise RuntimeError(
                f"{product.distribution}: expected one new wheel, found {len(created)}"
            )
        built = created.pop()
        destination = wheel_dir / built.name
        shutil.copy2(built, destination)
        return destination


def build_root_wheel(
    wheel_dir: Path,
    source_date_epoch: int,
) -> Path:
    environment = os.environ.copy()
    environment["SOURCE_DATE_EPOCH"] = str(source_date_epoch)
    run(
        [
            sys.executable,
            "-m",
            "pip",
            "wheel",
            "--no-cache-dir",
            "--no-deps",
            "--no-build-isolation",
            str(ROOT),
            "-w",
            str(wheel_dir),
        ],
        env=environment,
    )
    candidates = sorted(wheel_dir.glob("esg_commitment_audit-0.7.0-*.whl"))
    if len(candidates) != 1:
        raise RuntimeError(
            f"Expected one esg-commitment-audit wheel, found {len(candidates)}"
        )
    return candidates[0]


def build_plugin(
    product: PluginProduct,
    destination: Path,
    source_date_epoch: int,
    runtime_wheel: Path | None,
) -> Path:
    archive = destination / f"{product.name}-{product.version}-plugin.zip"
    date_time = datetime.fromtimestamp(source_date_epoch, UTC).timetuple()[:6]
    with zipfile.ZipFile(archive, "w", compression=zipfile.ZIP_DEFLATED) as bundle:
        for path in sorted(product.source.rglob("*")):
            if not path.is_file():
                continue
            relative = Path(product.name) / path.relative_to(product.source)
            info = zipfile.ZipInfo(relative.as_posix(), date_time=date_time)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            bundle.writestr(info, path.read_bytes())
        if product.include_runtime_wheel:
            if runtime_wheel is None:
                raise RuntimeError(f"{product.name}: runtime wheel is missing")
            relative = Path(product.name) / "runtime" / runtime_wheel.name
            info = zipfile.ZipInfo(relative.as_posix(), date_time=date_time)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            bundle.writestr(info, runtime_wheel.read_bytes())
    return archive


def verify_wheel(archive: Path, product: PythonProduct) -> None:
    with zipfile.ZipFile(archive) as wheel:
        names = set(wheel.namelist())
    required = {
        f"{product.package}/__init__.py",
    }
    if product.package == "ics_cre_os":
        required.update(f"ics_cre_os/{name}" for name in MIT_ARBITER_WHEEL_FILES)
    missing = required - names
    if missing:
        raise RuntimeError(f"{archive.name}: missing wheel files {sorted(missing)}")
    entry_points = [name for name in names if name.endswith("entry_points.txt")]
    if len(entry_points) != 1:
        raise RuntimeError(f"{archive.name}: entry_points.txt is missing")


def verify_plugin(archive: Path, product: PluginProduct) -> None:
    with zipfile.ZipFile(archive) as bundle:
        names = set(bundle.namelist())
    required = {
        f"{product.name}/.codex-plugin/plugin.json",
        f"{product.name}/.mcp.json",
        f"{product.name}/server.mjs",
    }
    if product.include_runtime_wheel:
        required.add(
            f"{product.name}/runtime/esg_commitment_audit-0.7.0-py3-none-any.whl"
        )
    missing = required - names
    if missing:
        raise RuntimeError(f"{archive.name}: missing plugin files {sorted(missing)}")
    run(["node", "--check", str(product.source / "server.mjs")])


def smoke_test_wheels(wheels: list[Path], smoke_root: Path) -> dict[str, str]:
    environment = smoke_root / f"venv-{uuid.uuid4().hex}"
    run(
        [
            sys.executable,
            "-m",
            "venv",
            "--clear",
            str(environment),
        ]
    )
    python = environment / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    run(
        [
            str(python),
            "-m",
            "pip",
            "install",
            "--no-cache-dir",
            "--no-deps",
            *map(str, wheels),
        ]
    )
    dependency_environment = os.environ.copy()
    dependency_root = stage_smoke_dependencies(
        smoke_root / f"runtime-dependencies-{uuid.uuid4().hex}"
    )
    dependency_environment["PYTHONPATH"] = str(dependency_root)
    output: dict[str, str] = {}
    origin_check = run(
        [
            str(python),
            "-c",
            (
                "import importlib.util, pathlib, sys; "
                "prefix = pathlib.Path(sys.prefix).resolve(); "
                "names = ('ics_cre_os', 'ics_ds_eos', 'ics_fcp_stack', "
                "'ics_igt_sovereign', 'ics_synbio_guardian', "
                "'ics_memetic_firewall'); "
                "origins = [pathlib.Path(importlib.util.find_spec(name).origin)"
                ".resolve() for name in names]; "
                "assert all(prefix in origin.parents for origin in origins), origins; "
                "print('passed')"
            ),
        ],
        env=dependency_environment,
    )
    output["wheel module origins"] = origin_check.stdout.strip()
    for product in PYTHON_PRODUCTS:
        for command in product.smoke_commands:
            executable = environment / (
                f"Scripts/{command[0]}.exe" if os.name == "nt" else f"bin/{command[0]}"
            )
            result = run(
                [str(executable), *command[1:]],
                env=dependency_environment,
            )
            label = " ".join(command)
            if "mit-arbiter" in command:
                payload = json.loads(result.stdout)
                actual_product = payload.get("product_context", {}).get("product_id")
                if actual_product != product.mit_arbiter_product_id:
                    raise RuntimeError(
                        f"{product.distribution}: MIT-Arbiter product context "
                        f"was {actual_product!r}, expected "
                        f"{product.mit_arbiter_product_id!r}"
                    )
                if payload.get("report_type") != "mit-arbiter-assessment":
                    raise RuntimeError(
                        f"{product.distribution}: MIT-Arbiter smoke did not "
                        "return an assessment report"
                    )
                output[label] = "passed"
            else:
                output[label] = result.stdout.strip()
    return output


def stage_smoke_dependencies(destination: Path) -> Path:
    """Stage only host runtime dependencies for an isolated wheel smoke test."""

    destination.mkdir(parents=True, exist_ok=True)
    runtime_site = Path(sysconfig.get_paths()["purelib"])
    for name in SMOKE_RUNTIME_DEPENDENCIES:
        source = runtime_site / name
        target = destination / name
        if source.is_dir():
            shutil.copytree(source, target)
        elif source.is_file():
            shutil.copy2(source, target)
        else:
            raise RuntimeError(
                f"Smoke runtime dependency is missing from the build interpreter: "
                f"{name}"
            )
    return destination


def smoke_test_plugin_runtime(
    runtime_wheel: Path,
    smoke_root: Path,
) -> dict[str, str]:
    target = smoke_root / f"ai-runtime-packages-{uuid.uuid4().hex}"
    target.mkdir(parents=True)
    run(
        [
            sys.executable,
            "-m",
            "pip",
            "install",
            "--no-cache-dir",
            "--no-deps",
            "--target",
            str(target),
            str(runtime_wheel),
        ]
    )
    environment = os.environ.copy()
    environment["PYTHONPATH"] = str(target)
    output: dict[str, str] = {}
    for module, product_id, label in (
        (
            "esg_commitment_audit.revisability_cli",
            "ai-alignment-revisability-audit",
            "ai-revisability-audit mit-arbiter assess",
        ),
        (
            "esg_commitment_audit.esg_cli",
            "esg-commitment-audit",
            "esg-commitment-audit mit-arbiter assess",
        ),
    ):
        result = run(
            [
                sys.executable,
                "-m",
                module,
                "mit-arbiter",
                "assess",
                str(ROOT / "examples/mit-arbiter/bundle.yaml"),
                "--format",
                "json",
            ],
            cwd=smoke_root,
            env=environment,
        )
        payload = json.loads(result.stdout)
        actual_product = payload.get("product_context", {}).get("product_id")
        if (
            payload.get("report_type") != "mit-arbiter-assessment"
            or actual_product != product_id
        ):
            raise RuntimeError(
                f"{label} returned report={payload.get('report_type')!r}, "
                f"product={actual_product!r}"
            )
        output[label] = "passed"
    return output


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--build-date", default=date.today().isoformat())
    parser.add_argument("--output-root", type=Path)
    args = parser.parse_args()
    datetime.strptime(args.build_date, "%Y-%m-%d")
    output_root = (
        args.output_root.resolve()
        if args.output_root is not None
        else ROOT / f"dist-independent-{args.build_date}"
    )
    wheel_dir = output_root / "wheels"
    plugin_dir = output_root / "plugins"
    smoke_root = output_root / "smoke"
    for directory in (output_root, wheel_dir, plugin_dir, smoke_root):
        directory.mkdir(parents=True, exist_ok=True)

    source_date_epoch = _source_date_epoch(args.build_date)
    local_wheels = [
        build_wheel(product, wheel_dir, smoke_root, source_date_epoch)
        for product in PYTHON_PRODUCTS
    ]
    root_wheel = build_root_wheel(wheel_dir, source_date_epoch)
    plugins = [
        build_plugin(
            product,
            plugin_dir,
            source_date_epoch,
            root_wheel if product.include_runtime_wheel else None,
        )
        for product in PLUGIN_PRODUCTS
    ]

    for product, wheel in zip(PYTHON_PRODUCTS, local_wheels, strict=True):
        verify_wheel(wheel, product)
    for product, plugin in zip(PLUGIN_PRODUCTS, plugins, strict=True):
        verify_plugin(plugin, product)

    smoke = smoke_test_wheels(local_wheels, smoke_root)
    smoke.update(smoke_test_plugin_runtime(root_wheel, smoke_root))
    manifest = {
        "build_date": args.build_date,
        "status": "local_only",
        "python_products": [
            {
                "distribution": product.distribution,
                "version": product.version,
                "artifact": wheel.name,
                "sha256": sha256(wheel),
                "dependencies": list(product.dependencies),
            }
            for product, wheel in zip(PYTHON_PRODUCTS, local_wheels, strict=True)
        ],
        "plugin_runtime_wheel": {
            "distribution": "esg-commitment-audit",
            "version": "0.7.0",
            "artifact": root_wheel.name,
            "sha256": sha256(root_wheel),
        },
        "plugin_products": [
            {
                "name": product.name,
                "version": product.version,
                "artifact": plugin.name,
                "sha256": sha256(plugin),
                "runtime_wheel": (
                    root_wheel.name if product.include_runtime_wheel else None
                ),
            }
            for product, plugin in zip(PLUGIN_PRODUCTS, plugins, strict=True)
        ],
        "smoke_tests": smoke,
    }
    (output_root / "MANIFEST.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    lines = [
        "# Independent Product Package Manifest",
        "",
        f"Build date: {args.build_date}",
        "",
        "Status: local-only build; do not publish without the separate external",
        "release authorization.",
        "",
        "## Python wheels",
        "",
        "| Product | Version | File | SHA-256 |",
        "|---|---|---|---|",
    ]
    for item in manifest["python_products"]:
        lines.append(
            f"| {item['distribution']} | {item['version']} | "
            f"`{item['artifact']}` | `{item['sha256']}` |"
        )
    runtime = manifest["plugin_runtime_wheel"]
    lines.extend(
        [
            "",
            "## Shared plugin runtime wheel",
            "",
            "| Product | Version | File | SHA-256 |",
            "|---|---|---|---|",
            (
                f"| {runtime['distribution']} | {runtime['version']} | "
                f"`{runtime['artifact']}` | `{runtime['sha256']}` |"
            ),
        ]
    )
    lines.extend(
        [
            "",
            "## Plugin packages",
            "",
            "| Product | Version | File | SHA-256 |",
            "|---|---|---|---|",
        ]
    )
    for item in manifest["plugin_products"]:
        lines.append(
            f"| {item['name']} | {item['version']} | "
            f"`{item['artifact']}` | `{item['sha256']}` |"
        )
    lines.extend(
        [
            "",
            "## Clean-environment smoke checks",
            "",
            "```text",
            *[f"{name}: passed" for name in smoke],
            "```",
            "",
            "The Wheel smoke environment installs the three locally built wheels",
            "without duplicating their code, then exposes the build interpreter's",
            "declared Pydantic and PyYAML runtime dependencies for command tests.",
            "The plugin runtime smoke installs the shared esg-commitment-audit",
            "wheel and executes a local MIT-Arbiter assessment through both",
            "product entry points.",
            "The plugin archives are checked for manifest, MCP config, server file",
            "JavaScript syntax and the shared runtime wheel.",
            "",
        ]
    )
    (output_root / "MANIFEST.md").write_text("\n".join(lines), encoding="utf-8")
    print(json.dumps(manifest, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
