from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import venv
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


PYTHON_PRODUCTS = (
    PythonProduct(
        distribution="ics-cre-os",
        version="1.0.1",
        package="ics_cre_os",
        description=(
            "ICS shared evidence, uncertainty, metric and version-governance core"
        ),
        documentation=ROOT / "docs/CRE_OS_CORE.md",
        dependencies=(),
        scripts=(
            ("ics-cre-os", "ics_cre_os.cli:main"),
            ("ics-cre-os-api", "ics_cre_os.api:main"),
        ),
        smoke_commands=(("ics-cre-os", "--version"), ("ics-cre-os", "status")),
    ),
    PythonProduct(
        distribution="ics-ds-eos",
        version="0.2.1",
        package="ics_ds_eos",
        description=("Deep Space Ethics Operating System local five-module reference"),
        documentation=ROOT / "docs/DS_EOS_SYSTEM.md",
        dependencies=("ics-cre-os==1.0.1",),
        scripts=(
            ("ds-eos", "ics_ds_eos.cli_unified:main"),
            ("ds-eos-pp-grader", "ics_ds_eos.cli:main"),
        ),
        smoke_commands=(("ds-eos", "status"),),
    ),
    PythonProduct(
        distribution="ics-fcp-stack",
        version="0.1.1",
        package="ics_fcp_stack",
        description="First Contact Protocol Stack local reference protocol",
        documentation=ROOT / "docs/FCP_STACK.md",
        dependencies=("ics-cre-os==1.0.1",),
        scripts=(("fcp-stack", "ics_fcp_stack.cli:main"),),
        smoke_commands=(("fcp-stack", "status"),),
    ),
)

PLUGIN_PRODUCTS = (
    PluginProduct(
        name="ai-alignment-revisability-audit",
        version="0.6.4",
        source=ROOT / "plugins/ai-alignment-revisability-audit",
    ),
    PluginProduct(
        name="esg-commitment-audit",
        version="0.6.4",
        source=ROOT / "plugins/esg-commitment-audit",
    ),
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


def build_plugin(
    product: PluginProduct,
    destination: Path,
    source_date_epoch: int,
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
    return archive


def verify_wheel(archive: Path, product: PythonProduct) -> None:
    with zipfile.ZipFile(archive) as wheel:
        names = set(wheel.namelist())
    required = {
        f"{product.package}/__init__.py",
    }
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
    missing = required - names
    if missing:
        raise RuntimeError(f"{archive.name}: missing plugin files {sorted(missing)}")
    run(["node", "--check", str(product.source / "server.mjs")])


def smoke_test_wheels(wheels: list[Path], smoke_root: Path) -> dict[str, str]:
    environment = smoke_root / "venv"
    venv.EnvBuilder(with_pip=True, clear=True).create(environment)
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
    output: dict[str, str] = {}
    for product in PYTHON_PRODUCTS:
        for command in product.smoke_commands:
            executable = environment / (
                f"Scripts/{command[0]}.exe" if os.name == "nt" else f"bin/{command[0]}"
            )
            result = run([str(executable), *command[1:]])
            output[" ".join(command)] = result.stdout.strip()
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
    wheels = [
        build_wheel(product, wheel_dir, smoke_root, source_date_epoch)
        for product in PYTHON_PRODUCTS
    ]
    plugins = [
        build_plugin(product, plugin_dir, source_date_epoch)
        for product in PLUGIN_PRODUCTS
    ]

    for product, wheel in zip(PYTHON_PRODUCTS, wheels, strict=True):
        verify_wheel(wheel, product)
    for product, plugin in zip(PLUGIN_PRODUCTS, plugins, strict=True):
        verify_plugin(plugin, product)

    smoke = smoke_test_wheels(wheels, smoke_root)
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
            for product, wheel in zip(PYTHON_PRODUCTS, wheels, strict=True)
        ],
        "plugin_products": [
            {
                "name": product.name,
                "version": product.version,
                "artifact": plugin.name,
                "sha256": sha256(plugin),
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
            "The Wheel smoke environment uses only the three locally built wheels.",
            "The plugin archives are checked for manifest, MCP config, server file",
            "and JavaScript syntax.",
            "",
        ]
    )
    (output_root / "MANIFEST.md").write_text("\n".join(lines), encoding="utf-8")
    print(json.dumps(manifest, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
