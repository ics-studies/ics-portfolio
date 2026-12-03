from __future__ import annotations

import argparse
import html
import json
import sys
import threading
import webbrowser
from pathlib import Path

from ics_cre_os.mit_arbiter_cli import (
    add_mit_arbiter_commands,
    run_mit_arbiter_command,
)

from . import __version__
from .api import audit_revisability_bytes, audit_revisability_version_bytes
from .benchmark import audit_revisability_benchmark
from .benchmark_report import render_benchmark_json, render_benchmark_markdown
from .change_monitor import monitor_document_versions
from .change_monitor_models import MonitorRunResult
from .change_monitor_report import (
    render_change_monitor_html,
    render_change_monitor_json,
    render_change_monitor_markdown,
)
from .change_monitor_state import MonitorStateStore, run_monitor_config
from .evidence_pack import audit_evidence_pack_bundle, seal_evidence_pack_manifest
from .evidence_pack_report import (
    render_evidence_pack_html,
    render_evidence_pack_json,
    render_evidence_pack_markdown,
)
from .exit_assurance import audit_exit_bundle, seal_exit_manifest
from .exit_assurance_report import (
    render_exit_assurance_html,
    render_exit_assurance_json,
    render_exit_assurance_markdown,
)
from .mit_arbiter import assess_mit_arbiter_bundle, load_sealed_or_open_bundle
from .mit_arbiter_report import render_mit_arbiter_markdown
from .revisability_report import (
    render_revisability_html,
    render_revisability_json,
    render_revisability_markdown,
)
from .revisability_version_report import (
    render_version_trace_html,
    render_version_trace_json,
    render_version_trace_markdown,
)
from .suite_models import suite_capabilities

PROFILES = (
    "general",
    "news_media",
    "advertising",
    "insurance",
    "industrial_design",
)


def _configure_utf8_stdout() -> None:
    reconfigure = getattr(sys.stdout, "reconfigure", None)
    if reconfigure is not None:
        try:
            reconfigure(encoding="utf-8")
        except (AttributeError, ValueError):
            pass


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="ai-revisability-audit",
        description="AI Alignment Revisability Audit workbench",
    )
    parser.add_argument("--version", action="version", version=__version__)
    subparsers = parser.add_subparsers(dest="command", required=True)

    audit_parser = subparsers.add_parser(
        "audit",
        help="Audit one AI policy, constitution, model card, or governance document",
    )
    audit_parser.add_argument("input", type=Path)
    audit_parser.add_argument("--profile", choices=PROFILES, default="general")
    audit_parser.add_argument(
        "--scope",
        choices=("single_system", "vendor_portfolio", "multi_agent"),
        default="single_system",
    )
    audit_parser.add_argument(
        "--format",
        choices=("markdown", "json", "html"),
        default="markdown",
        dest="output_format",
    )
    audit_parser.add_argument("--output", type=Path)
    audit_parser.add_argument("--mit-arbiter-bundle", type=Path)

    review_parser = subparsers.add_parser(
        "review",
        help="Alias for the Review workflow for one AI governance document",
    )
    review_parser.add_argument("input", type=Path)
    review_parser.add_argument("--profile", choices=PROFILES, default="general")
    review_parser.add_argument(
        "--scope",
        choices=("single_system", "vendor_portfolio", "multi_agent"),
        default="single_system",
    )
    review_parser.add_argument(
        "--format",
        choices=("markdown", "json", "html"),
        default="markdown",
        dest="output_format",
    )
    review_parser.add_argument("--output", type=Path)
    review_parser.add_argument("--mit-arbiter-bundle", type=Path)

    compare_parser = subparsers.add_parser(
        "compare",
        help="Compare a previous and current AI governance document",
    )
    compare_parser.add_argument("previous", type=Path)
    compare_parser.add_argument("current", type=Path)
    compare_parser.add_argument("--profile", choices=PROFILES, default="general")
    compare_parser.add_argument(
        "--scope",
        choices=("single_system", "vendor_portfolio", "multi_agent"),
        default="single_system",
    )
    compare_parser.add_argument(
        "--format",
        choices=("markdown", "json", "html"),
        default="markdown",
        dest="output_format",
    )
    compare_parser.add_argument("--output", type=Path)

    evidence_parser = subparsers.add_parser(
        "evidence-pack",
        help="Validate a manifest or ZIP evidence pack and propose grade upgrades",
    )
    evidence_parser.add_argument("manifest_or_zip", type=Path)
    evidence_parser.add_argument(
        "--format",
        choices=("markdown", "json", "html"),
        default="markdown",
        dest="output_format",
    )
    evidence_parser.add_argument("--output", type=Path)

    evidence_seal_parser = subparsers.add_parser(
        "evidence-pack-seal",
        help="Compute and pin SHA-256 hashes in a new sealed manifest",
    )
    evidence_seal_parser.add_argument("manifest", type=Path)
    evidence_seal_parser.add_argument("--output", type=Path)

    monitor_parser = subparsers.add_parser(
        "monitor",
        help="Compare policy, model-card, contract or regulatory snapshots",
    )
    monitor_subparsers = monitor_parser.add_subparsers(
        dest="monitor_command",
        required=True,
    )
    monitor_compare = monitor_subparsers.add_parser(
        "compare",
        help="Compare two local snapshots",
    )
    monitor_compare.add_argument("previous", type=Path)
    monitor_compare.add_argument("current", type=Path)
    monitor_compare.add_argument("--source-id", default="local-source")
    monitor_compare.add_argument("--source-label", default="Local source")
    monitor_compare.add_argument("--profile", choices=PROFILES, default="general")
    monitor_compare.add_argument(
        "--scope",
        choices=("single_system", "vendor_portfolio", "multi_agent"),
        default="single_system",
    )
    monitor_compare.add_argument(
        "--format",
        choices=("markdown", "json", "html"),
        default="markdown",
        dest="output_format",
    )
    monitor_compare.add_argument("--output", type=Path)

    monitor_run = monitor_subparsers.add_parser(
        "run",
        help="Collect configured source snapshots and report changes",
    )
    monitor_run.add_argument("--config", required=True, type=Path)
    monitor_run.add_argument("--state", required=True, type=Path)
    monitor_run.add_argument(
        "--format",
        choices=("markdown", "json"),
        default="markdown",
        dest="output_format",
    )
    monitor_run.add_argument("--output", type=Path)

    monitor_status = monitor_subparsers.add_parser(
        "status",
        help="Show local monitored-source state",
    )
    monitor_status.add_argument("--state", required=True, type=Path)
    monitor_status.add_argument(
        "--format",
        choices=("markdown", "json"),
        default="markdown",
        dest="output_format",
    )
    monitor_status.add_argument("--output", type=Path)

    monitor_changes = monitor_subparsers.add_parser(
        "changes",
        help="List persisted local monitor change reports",
    )
    monitor_changes.add_argument("--state", required=True, type=Path)
    monitor_changes.add_argument("--limit", type=int, default=20)
    monitor_changes.add_argument(
        "--format",
        choices=("markdown", "json"),
        default="markdown",
        dest="output_format",
    )
    monitor_changes.add_argument("--output", type=Path)

    exit_parser = subparsers.add_parser(
        "exit-assurance",
        help="Assess a sealed exit-assurance manifest, directory or ZIP",
    )
    exit_parser.add_argument("bundle", type=Path)
    exit_parser.add_argument(
        "--format",
        choices=("markdown", "json", "html"),
        default="markdown",
        dest="output_format",
    )
    exit_parser.add_argument("--output", type=Path)

    exit_seal_parser = subparsers.add_parser(
        "exit-manifest-seal",
        help="Compute and pin SHA-256 hashes for an exit-assurance manifest",
    )
    exit_seal_parser.add_argument("manifest", type=Path)
    exit_seal_parser.add_argument("--output", type=Path)

    suite_status_parser = subparsers.add_parser(
        "suite-status",
        help="Show product modes and optional plan capabilities",
    )
    suite_status_parser.add_argument("--plan")

    add_mit_arbiter_commands(subparsers, "ai-alignment-revisability-audit")

    benchmark_parser = subparsers.add_parser(
        "benchmark",
        help="Score the frozen real-policy benchmark and evaluate release gates",
    )
    benchmark_parser.add_argument("dataset", type=Path)
    benchmark_parser.add_argument(
        "--sources",
        type=Path,
        help="Directory containing source snapshots; defaults to dataset directory",
    )
    benchmark_parser.add_argument(
        "--format",
        choices=("markdown", "json"),
        default="markdown",
        dest="output_format",
    )
    benchmark_parser.add_argument("--output", type=Path)
    benchmark_parser.add_argument(
        "--strict",
        action="store_true",
        help="Exit with status 1 when a benchmark gate fails",
    )

    serve_parser = subparsers.add_parser(
        "serve",
        help="Open the local AI Revisability Audit workbench",
    )
    serve_parser.add_argument("--host", default="127.0.0.1")
    serve_parser.add_argument("--port", default=8765, type=int)
    serve_parser.add_argument(
        "--no-browser",
        action="store_true",
        help="Do not open the default browser automatically",
    )
    return parser


def _render_audit(report, output_format: str) -> tuple[str, str]:
    if output_format == "json":
        return render_revisability_json(report), ".json"
    if output_format == "html":
        return render_revisability_html(report), ".html"
    return render_revisability_markdown(report), ".md"


def _render_compare(report, output_format: str) -> tuple[str, str]:
    if output_format == "json":
        return render_version_trace_json(report), ".json"
    if output_format == "html":
        return render_version_trace_html(report), ".html"
    return render_version_trace_markdown(report), ".md"


def _emit(rendered: str, output: Path | None, extension: str) -> int:
    if output is None:
        print(rendered)
        return 0
    final_output = (
        output if output.suffix.lower() == extension else output.with_suffix(extension)
    )
    final_output.parent.mkdir(parents=True, exist_ok=True)
    final_output.write_text(rendered, encoding="utf-8")
    print(final_output.resolve())
    return 0


def _run_audit(args: argparse.Namespace) -> int:
    if not args.input.is_file():
        print(f"Input file not found: {args.input}", file=sys.stderr)
        return 2
    try:
        report = audit_revisability_bytes(
            args.input.read_bytes(),
            args.input.name,
            profile=args.profile,
            scope=args.scope,
        )
    except Exception as exc:  # noqa: BLE001
        print(f"Revisability audit failed: {exc}", file=sys.stderr)
        return 2
    bundle_path = getattr(args, "mit_arbiter_bundle", None)
    if bundle_path is not None:
        if args.scope != "multi_agent":
            print(
                "--mit-arbiter-bundle requires --scope multi_agent",
                file=sys.stderr,
            )
            return 2
        if not bundle_path.is_file():
            print(f"MIT-Arbiter bundle not found: {bundle_path}", file=sys.stderr)
            return 2
        try:
            bundle, _sealed_hash = load_sealed_or_open_bundle(bundle_path)
            mit_report = assess_mit_arbiter_bundle(bundle)
        except Exception as exc:  # noqa: BLE001
            print(f"MIT-Arbiter assessment failed: {exc}", file=sys.stderr)
            return 2
        if args.output_format == "json":
            rendered = json.dumps(
                {
                    "review": report.model_dump(mode="json"),
                    "mit_arbiter": mit_report.model_dump(mode="json"),
                },
                ensure_ascii=False,
                indent=2,
            )
            extension = ".json"
        elif args.output_format == "html":
            mit_markdown = render_mit_arbiter_markdown(mit_report)
            section = (
                "<section><h2>MIT-Arbiter Assessment</h2><pre>"
                + html.escape(mit_markdown)
                + "</pre></section>"
            )
            base_html = render_revisability_html(report)
            rendered = (
                base_html.replace("</body>", f"{section}\n</body>", 1)
                if "</body>" in base_html
                else base_html + section
            )
            extension = ".html"
        else:
            rendered = (
                render_revisability_markdown(report)
                + "\n\n"
                + render_mit_arbiter_markdown(mit_report)
            )
            extension = ".md"
        return _emit(rendered, args.output, extension)
    rendered, extension = _render_audit(report, args.output_format)
    return _emit(rendered, args.output, extension)


def _run_compare(args: argparse.Namespace) -> int:
    for path in (args.previous, args.current):
        if not path.is_file():
            print(f"Input file not found: {path}", file=sys.stderr)
            return 2
    try:
        report = audit_revisability_version_bytes(
            args.previous.read_bytes(),
            args.previous.name,
            args.current.read_bytes(),
            args.current.name,
            profile=args.profile,
            scope=args.scope,
        )
    except Exception as exc:  # noqa: BLE001
        print(f"Version comparison failed: {exc}", file=sys.stderr)
        return 2
    rendered, extension = _render_compare(report, args.output_format)
    return _emit(rendered, args.output, extension)


def _run_evidence_pack(args: argparse.Namespace) -> int:
    try:
        report = audit_evidence_pack_bundle(args.manifest_or_zip)
    except Exception as exc:  # noqa: BLE001
        print(f"Evidence-pack assessment failed: {exc}", file=sys.stderr)
        return 2
    if args.output_format == "json":
        rendered = render_evidence_pack_json(report)
        extension = ".json"
    elif args.output_format == "html":
        rendered = render_evidence_pack_html(report)
        extension = ".html"
    else:
        rendered = render_evidence_pack_markdown(report)
        extension = ".md"
    return _emit(rendered, args.output, extension)


def _run_evidence_pack_seal(args: argparse.Namespace) -> int:
    try:
        output = seal_evidence_pack_manifest(args.manifest, args.output)
    except Exception as exc:  # noqa: BLE001
        print(f"Evidence-pack sealing failed: {exc}", file=sys.stderr)
        return 2
    print(output)
    return 0


def _run_exit_assurance(args: argparse.Namespace) -> int:
    try:
        report = audit_exit_bundle(args.bundle)
    except Exception as exc:  # noqa: BLE001
        print(f"Exit-assurance assessment failed: {exc}", file=sys.stderr)
        return 2
    if args.output_format == "json":
        rendered = render_exit_assurance_json(report)
        extension = ".json"
    elif args.output_format == "html":
        rendered = render_exit_assurance_html(report)
        extension = ".html"
    else:
        rendered = render_exit_assurance_markdown(report)
        extension = ".md"
    return _emit(rendered, args.output, extension)


def _run_exit_manifest_seal(args: argparse.Namespace) -> int:
    try:
        output = seal_exit_manifest(args.manifest, args.output)
    except Exception as exc:  # noqa: BLE001
        print(f"Exit-manifest sealing failed: {exc}", file=sys.stderr)
        return 2
    print(output)
    return 0


def _render_monitor_rows_markdown(rows: list[dict[str, object]]) -> str:
    lines = ["# Local Monitor State", ""]
    if not rows:
        lines.append("No records.")
        return "\n".join(lines)
    keys = list(rows[0])
    lines.append("| " + " | ".join(keys) + " |")
    lines.append("|" + "|".join("---" for _ in keys) + "|")
    for row in rows:
        values = []
        for key in keys:
            value = row.get(key)
            values.append(str(value if value is not None else "—").replace("|", "\\|"))
        lines.append("| " + " | ".join(values) + " |")
    return "\n".join(lines) + "\n"


def _emit_monitor_run(
    result: MonitorRunResult,
    output_format: str,
    output: Path | None,
) -> int:
    if output_format == "json":
        rendered = result.model_dump_json(indent=2)
        extension = ".json"
    else:
        lines = [
            "# AI Reversibility Monitor Run",
            "",
            f"- Sources: {result.source_count}",
            f"- Baselines created: {result.baseline_count}",
            f"- Unchanged: {result.unchanged_count}",
            f"- Changed: {result.changed_count}",
            f"- Failed: {result.failed_count}",
            "",
            "| Source | Status | SHA-256 | Report or error |",
            "|---|---|---|---|",
        ]
        for item in result.items:
            detail = item.report_path or item.error or "—"
            escaped_detail = detail.replace("|", "\\|")
            lines.append(
                f"| {item.label} (`{item.source_id}`) | `{item.status}` | "
                f"`{item.current_sha256 or '—'}` | {escaped_detail} |"
            )
        rendered = "\n".join(lines) + "\n"
        extension = ".md"
    return _emit(rendered, output, extension)


def _run_monitor(args: argparse.Namespace) -> int:
    if args.monitor_command == "compare":
        for path in (args.previous, args.current):
            if not path.is_file():
                print(f"Input file not found: {path}", file=sys.stderr)
                return 2
        try:
            report = monitor_document_versions(
                args.previous.read_bytes(),
                args.previous.name,
                args.current.read_bytes(),
                args.current.name,
                source_id=args.source_id,
                source_label=args.source_label,
                profile=args.profile,
                scope=args.scope,
            )
        except Exception as exc:  # noqa: BLE001
            print(f"Monitor comparison failed: {exc}", file=sys.stderr)
            return 2
        if args.output_format == "json":
            rendered = render_change_monitor_json(report)
            extension = ".json"
        elif args.output_format == "html":
            rendered = render_change_monitor_html(report)
            extension = ".html"
        else:
            rendered = render_change_monitor_markdown(report)
            extension = ".md"
        return _emit(rendered, args.output, extension)

    if args.monitor_command == "run":
        try:
            result = run_monitor_config(args.config, args.state)
        except Exception as exc:  # noqa: BLE001
            print(f"Monitor run failed: {exc}", file=sys.stderr)
            return 2
        return _emit_monitor_run(result, args.output_format, args.output)

    if args.monitor_command in {"status", "changes"}:
        store = MonitorStateStore(args.state)
        rows = (
            store.status()
            if args.monitor_command == "status"
            else store.recent_changes(max(1, min(args.limit, 500)))
        )
        rendered = (
            json.dumps(rows, ensure_ascii=False, indent=2)
            if args.output_format == "json"
            else _render_monitor_rows_markdown(rows)
        )
        return _emit(
            rendered,
            args.output,
            ".json" if args.output_format == "json" else ".md",
        )
    return 2


def _run_suite_status(args: argparse.Namespace) -> int:
    if args.plan:
        payload = suite_capabilities(args.plan).model_dump(mode="json")
        ai_plan = args.plan.startswith("ai-") or args.plan == "enterprise"
        payload["mit_arbiter"] = (
            {
                "included_with_review_monitor_exit": True,
                "separate_charge": False,
            }
            if ai_plan
            else {
                "included_with_review_monitor_exit": False,
                "separate_charge": False,
                "reason": "MIT-Arbiter is available only in AI Audit plans.",
            }
        )
    else:
        payload = {
            "version": __version__,
            "modes": [
                {
                    "capability": "review",
                    "commands": [
                        "audit",
                        "review",
                        "compare",
                        "evidence-pack",
                    ],
                },
                {
                    "capability": "monitor",
                    "commands": [
                        "monitor compare",
                        "monitor run",
                        "monitor status",
                        "monitor changes",
                    ],
                },
                {
                    "capability": "exit_assurance",
                    "commands": ["exit-assurance", "exit-manifest-seal"],
                },
                {
                    "capability": "mit_arbiter",
                    "commands": [
                        "mit-arbiter assess",
                        "mit-arbiter compare",
                        "mit-arbiter pressure-test",
                        "mit-arbiter seal",
                    ],
                    "separate_charge": False,
                },
            ],
        }
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0


def _run_benchmark(args: argparse.Namespace) -> int:
    sources = args.sources or args.dataset.resolve().parent / "sources"
    try:
        report = audit_revisability_benchmark(args.dataset, sources)
    except Exception as exc:  # noqa: BLE001
        print(f"Benchmark evaluation failed: {exc}", file=sys.stderr)
        return 2
    if args.output_format == "json":
        rendered = render_benchmark_json(report)
        extension = ".json"
    else:
        rendered = render_benchmark_markdown(report)
        extension = ".md"
    exit_code = _emit(rendered, args.output, extension)
    if exit_code != 0:
        return exit_code
    if args.strict and not report.gate.passed:
        return 1
    return 0


def _run_server(args: argparse.Namespace) -> int:
    import uvicorn

    url = f"http://{args.host}:{args.port}/revisability"
    print(f"AI Alignment Revisability Audit: {url}")
    print("Press Ctrl+C to stop.")
    if not args.no_browser:
        threading.Timer(0.8, lambda: webbrowser.open(url)).start()
    uvicorn.run(
        "esg_commitment_audit.web:app",
        host=args.host,
        port=args.port,
        log_level="info",
    )
    return 0


def main(argv: list[str] | None = None) -> int:
    _configure_utf8_stdout()
    args = _build_parser().parse_args(argv)
    if args.command in {"audit", "review"}:
        return _run_audit(args)
    if args.command == "compare":
        return _run_compare(args)
    if args.command == "evidence-pack":
        return _run_evidence_pack(args)
    if args.command == "evidence-pack-seal":
        return _run_evidence_pack_seal(args)
    if args.command == "monitor":
        return _run_monitor(args)
    if args.command == "exit-assurance":
        return _run_exit_assurance(args)
    if args.command == "exit-manifest-seal":
        return _run_exit_manifest_seal(args)
    if args.command == "suite-status":
        return _run_suite_status(args)
    if args.command == "mit-arbiter":
        return run_mit_arbiter_command(
            args,
            "ai-alignment-revisability-audit",
        )
    if args.command == "benchmark":
        return _run_benchmark(args)
    if args.command == "serve":
        return _run_server(args)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
