from __future__ import annotations

from pathlib import Path

from esg_commitment_audit.api import audit_revisability_bytes
from esg_commitment_audit.benchmark import audit_revisability_benchmark

ROOT = Path(__file__).resolve().parents[1]
BENCHMARK_ROOT = ROOT / "benchmarks/ai_revisability_external_2026_11_28"


def test_external_multi_format_gate_passes() -> None:
    report = audit_revisability_benchmark(
        BENCHMARK_ROOT / "dataset.yaml",
        BENCHMARK_ROOT,
    )

    assert report.overall.total_decisions == 112
    assert report.overall.positive_precision == 1.0
    assert report.overall.positive_recall == 1.0
    assert report.overall.exact_grade_accuracy >= 0.90
    assert report.evaluation.positive_precision >= 0.90
    assert report.evaluation.positive_recall >= 0.85
    assert report.gate.passed is True


def test_external_documents_are_classified_by_format() -> None:
    expected = {
        "sources/nist-ai-rmf-1.0.txt": "governance_framework",
        "sources/formal-strong-policy.md": "policy",
        "sources/meta-llama-3.2-model-card.md": "model_card",
        "sources/mistral-7b-instruct-v0.3-model-card.md": "model_card",
    }
    for relative_path, document_kind in expected.items():
        path = BENCHMARK_ROOT / relative_path
        report = audit_revisability_bytes(path.read_bytes(), path.name)
        assert report.document_kind == document_kind
