"""Shared local CLI commands for the MIT-Arbiter governance module."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .mit_arbiter import (
    assess_mit_arbiter_bundle,
    load_sealed_or_open_bundle,
    run_mit_arbiter_pressure_tests,
    seal_mit_arbiter_bundle,
)
from .mit_arbiter_monitor import compare_mit_arbiter_bundles
from .mit_arbiter_products import (
    MitArbiterProductAdapter,
    get_mit_arbiter_product,
)
from .mit_arbiter_report import (
    render_mit_arbiter_change_json,
    render_mit_arbiter_change_markdown,
    render_mit_arbiter_json,
    render_mit_arbiter_markdown,
    render_pressure_tests_json,
)


def add_mit_arbiter_commands(
    subparsers: argparse._SubParsersAction,
    product_id: str,
) -> None:
    """Register the fixed local MIT-Arbiter command family."""

    adapter = get_mit_arbiter_product(product_id)
    parser = subparsers.add_parser(
        "mit-arbiter",
        help="Assess, compare or pressure-test MIT-Arbiter governance records",
    )
    parser.set_defaults(
        _mit_arbiter_product_id=adapter.product_id,
        _mit_arbiter_product_name=adapter.display_name,
    )
    command_parsers = parser.add_subparsers(
        dest="mit_arbiter_command",
        required=True,
    )

    assess = command_parsers.add_parser(
        "assess",
        help="Assess one MIT-Arbiter JSON or YAML bundle",
    )
    assess.add_argument("bundle", type=Path)
    assess.add_argument(
        "--format",
        choices=("markdown", "json"),
        default="markdown",
        dest="output_format",
    )
    assess.add_argument("--output", type=Path)

    compare = command_parsers.add_parser(
        "compare",
        help="Compare two MIT-Arbiter bundles",
    )
    compare.add_argument("previous", type=Path)
    compare.add_argument("current", type=Path)
    compare.add_argument(
        "--format",
        choices=("markdown", "json"),
        default="markdown",
        dest="output_format",
    )
    compare.add_argument("--output", type=Path)

    pressure = command_parsers.add_parser(
        "pressure-test",
        help="Run deterministic multi-agent pressure scenarios",
    )
    pressure.add_argument("bundle", type=Path)
    pressure.add_argument(
        "--format",
        choices=("json",),
        default="json",
        dest="output_format",
    )
    pressure.add_argument("--output", type=Path)
    pressure.add_argument(
        "--external-customer-record-used",
        action="store_true",
        help="Mark the submitted bundle as using authorized external customer records.",
    )

    seal = command_parsers.add_parser(
        "seal",
        help="Write a sealed MIT-Arbiter bundle with SHA-256",
    )
    seal.add_argument("bundle", type=Path)
    seal.add_argument("--output", type=Path)


def _product_context(adapter: MitArbiterProductAdapter) -> dict[str, object]:
    return adapter.as_dict()


def _inject_json_context(
    rendered: str,
    adapter: MitArbiterProductAdapter,
) -> str:
    payload = json.loads(rendered)
    payload["product_context"] = _product_context(adapter)
    return json.dumps(payload, ensure_ascii=False, indent=2)


def _inject_markdown_context(
    rendered: str,
    adapter: MitArbiterProductAdapter,
) -> str:
    heading = (
        f"> Product context: **{adapter.display_name}** "
        f"(`{adapter.product_id}`)  \n"
        f"> Domain: {adapter.domain_label}\n\n"
    )
    return heading + rendered


def _emit(
    rendered: str,
    *,
    output: Path | None,
    extension: str,
    adapter: MitArbiterProductAdapter,
    command: str,
) -> int:
    if output is None:
        print(rendered)
        return 0
    final_output = (
        output if output.suffix.lower() == extension else output.with_suffix(extension)
    )
    final_output.parent.mkdir(parents=True, exist_ok=True)
    final_output.write_text(rendered + "\n", encoding="utf-8")
    print(
        json.dumps(
            {
                "product_id": adapter.product_id,
                "product_name": adapter.display_name,
                "command": command,
                "output": str(final_output.resolve()),
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0


def _validate_product(
    args: argparse.Namespace,
    product_id: str,
) -> MitArbiterProductAdapter:
    adapter = get_mit_arbiter_product(product_id)
    configured = getattr(args, "_mit_arbiter_product_id", None)
    if configured is not None and configured != adapter.product_id:
        raise ValueError("MIT-Arbiter arguments belong to a different product adapter.")
    return adapter


def run_mit_arbiter_command(
    args: argparse.Namespace,
    product_id: str,
) -> int:
    """Execute one parsed local MIT-Arbiter command."""

    try:
        adapter = _validate_product(args, product_id)
        command = getattr(args, "mit_arbiter_command", None)
        if command == "assess":
            bundle, _sealed_hash = load_sealed_or_open_bundle(args.bundle)
            report = assess_mit_arbiter_bundle(bundle)
            if args.output_format == "json":
                rendered = _inject_json_context(
                    render_mit_arbiter_json(report),
                    adapter,
                )
                extension = ".json"
            else:
                rendered = _inject_markdown_context(
                    render_mit_arbiter_markdown(report),
                    adapter,
                )
                extension = ".md"
            return _emit(
                rendered,
                output=args.output,
                extension=extension,
                adapter=adapter,
                command=command,
            )
        if command == "compare":
            previous, _previous_hash = load_sealed_or_open_bundle(args.previous)
            current, _current_hash = load_sealed_or_open_bundle(args.current)
            report = compare_mit_arbiter_bundles(previous, current)
            if args.output_format == "json":
                rendered = _inject_json_context(
                    render_mit_arbiter_change_json(report),
                    adapter,
                )
                extension = ".json"
            else:
                rendered = _inject_markdown_context(
                    render_mit_arbiter_change_markdown(report),
                    adapter,
                )
                extension = ".md"
            return _emit(
                rendered,
                output=args.output,
                extension=extension,
                adapter=adapter,
                command=command,
            )
        if command == "pressure-test":
            bundle, _sealed_hash = load_sealed_or_open_bundle(args.bundle)
            results = run_mit_arbiter_pressure_tests(
                bundle,
                external_customer_record_used=args.external_customer_record_used,
            )
            rendered = _inject_json_context(
                render_pressure_tests_json(results),
                adapter,
            )
            return _emit(
                rendered,
                output=args.output,
                extension=".json",
                adapter=adapter,
                command=command,
            )
        if command == "seal":
            output = seal_mit_arbiter_bundle(args.bundle, args.output)
            print(
                json.dumps(
                    {
                        "product_id": adapter.product_id,
                        "product_name": adapter.display_name,
                        "command": command,
                        "output": str(output.resolve()),
                    },
                    ensure_ascii=False,
                    indent=2,
                )
            )
            return 0
        raise ValueError("Unknown MIT-Arbiter command.")
    except Exception as error:  # noqa: BLE001
        print(f"MIT-Arbiter command failed: {error}", file=sys.stderr)
        return 2
