from __future__ import annotations

from datetime import UTC, datetime

import pytest

from ics_cre_os.models import SourceRef
from ics_cre_os.version import SemVer
from ics_cre_os.vgt import (
    ApprovalRecord,
    ArtifactDependency,
    ChangeKind,
    DependencyRelation,
    VersionDependencyGraph,
    VersionEntry,
    VersionRegistry,
)

REVIEWED_AT = datetime(2026, 11, 25, 1, 0, tzinfo=UTC)


def entry(
    version: str,
    snapshot: str,
    kind: ChangeKind,
    *parents: str,
) -> VersionEntry:
    return VersionEntry(
        version=SemVer.parse(version),
        snapshot_hash=snapshot,
        change_kind=kind,
        rationale="test change",
        actor="author",
        approved_by="governance",
        parents=tuple(SemVer.parse(parent) for parent in parents),
        sources=(SourceRef(1, "10", "10.5.5"),),
    )


def test_registry_accepts_strict_sequence() -> None:
    registry = VersionRegistry()
    registry.add(entry("2.0.0", "a", ChangeKind.MAJOR))
    registry.add(entry("2.1.0", "b", ChangeKind.MINOR, "2.0.0"))
    registry.add(entry("2.1.1", "c", ChangeKind.PATCH, "2.1.0"))
    assert [str(item.version) for item in registry.history()] == [
        "2.0.0",
        "2.1.0",
        "2.1.1",
    ]


def test_registry_rejects_four_part_and_wrong_kind() -> None:
    with pytest.raises(ValueError):
        SemVer.parse("2.1.3.5")

    registry = VersionRegistry()
    registry.add(entry("2.0.0", "a", ChangeKind.MAJOR))
    with pytest.raises(ValueError, match="change_kind=minor"):
        registry.add(entry("2.1.0", "b", ChangeKind.PATCH, "2.0.0"))


def test_rollback_creates_a_new_forward_version() -> None:
    registry = VersionRegistry()
    registry.add(entry("2.0.0", "root", ChangeKind.MAJOR))
    registry.add(entry("2.0.1", "bad", ChangeKind.PATCH, "2.0.0"))

    result = registry.rollback(
        "2.0.0",
        actor="author",
        approved_by="governance",
        rationale="restore stable state",
    )
    assert str(result.entry.version) == "2.0.2"
    assert result.entry.snapshot_hash == "root"
    assert result.entry.rollback_of == SemVer.parse("2.0.0")
    assert registry.latest == result.entry


def test_registry_rejects_non_monotonic_versions() -> None:
    registry = VersionRegistry()
    registry.add(entry("2.1.0", "a", ChangeKind.MAJOR))
    with pytest.raises(ValueError, match="must be greater"):
        registry.add(entry("2.0.1", "b", ChangeKind.PATCH, "2.1.0"))


def test_registry_round_trips_through_json_compatible_dict() -> None:
    registry = VersionRegistry()
    registry.add(entry("2.0.0", "root", ChangeKind.MAJOR))
    registry.add(entry("2.1.0", "next", ChangeKind.MINOR, "2.0.0"))
    restored = VersionRegistry.from_dict(registry.to_dict())
    assert restored.to_dict() == registry.to_dict()


def test_registry_supports_prerelease_then_release() -> None:
    registry = VersionRegistry()
    registry.add(entry("2.0.0-alpha.1", "a", ChangeKind.MAJOR))
    registry.add(entry("2.0.0-alpha.2", "b", ChangeKind.PRERELEASE, "2.0.0-alpha.1"))
    registry.add(entry("2.0.0", "release", ChangeKind.RELEASE, "2.0.0-alpha.2"))
    assert str(registry.latest.version) == "2.0.0"


def test_dependency_graph_reports_shortest_transitive_impacts() -> None:
    graph = VersionDependencyGraph()
    graph.add_dependency(
        ArtifactDependency("api", "schema", DependencyRelation.REQUIRES)
    )
    graph.add_dependency(ArtifactDependency("ui", "api", DependencyRelation.REQUIRES))
    graph.add_dependency(
        ArtifactDependency("report", "schema", DependencyRelation.REFERENCES)
    )

    report = graph.analyze(["schema"])
    assert report.status == "complete"
    assert report.requires_review is True
    assert report.impacted_artifacts == ("api", "report", "ui")
    paths = {item.artifact_id: item for item in report.impacted}
    assert paths["api"].depth == 1
    assert paths["report"].depth == 1
    assert paths["ui"].path == ("schema", "api", "ui")
    assert paths["ui"].relations == (
        DependencyRelation.REQUIRES,
        DependencyRelation.REQUIRES,
    )


def test_dependency_graph_detects_cycles_and_unresolved_artifacts() -> None:
    graph = VersionDependencyGraph()
    graph.add_dependency(
        ArtifactDependency("api", "schema", DependencyRelation.REQUIRES)
    )
    graph.add_dependency(
        ArtifactDependency("schema", "api", DependencyRelation.DERIVES)
    )
    cyclic = graph.analyze(["schema"])
    assert cyclic.status == "cycle_detected"
    assert cyclic.cycles

    incomplete = graph.analyze(["not-in-graph"])
    assert incomplete.status == "incomplete"
    assert incomplete.unresolved_artifacts == ("not-in-graph",)
    assert incomplete.requires_review is True


def test_dependency_graph_round_trips() -> None:
    graph = VersionDependencyGraph()
    graph.add_dependency(
        ArtifactDependency("api", "schema", DependencyRelation.IMPLEMENTS)
    )
    restored = VersionDependencyGraph.from_dict(graph.to_dict())
    assert restored.to_dict() == graph.to_dict()


def test_registry_records_and_round_trips_version_impact_report() -> None:
    registry = VersionRegistry()
    registry.add(entry("2.0.0", "root", ChangeKind.MAJOR))
    registry.add(entry("2.1.0", "next", ChangeKind.MINOR, "2.0.0"))
    graph = VersionDependencyGraph()
    graph.add_dependency(
        ArtifactDependency("api", "schema", DependencyRelation.REQUIRES)
    )
    report = graph.analyze(["schema"])
    registry.record_impact("2.1.0", report)

    assert registry.impact_for("2.1.0") == report
    restored = VersionRegistry.from_dict(registry.to_dict())
    assert restored.impact_for("2.1.0") == report
    assert restored.to_dict() == registry.to_dict()
    json_report = registry.to_dict()["impacts"][0]["impact"]
    assert json_report["impacted"][0]["relations"] == ["requires"]

    with pytest.raises(ValueError, match="already exists"):
        registry.record_impact("2.1.0", report)
    with pytest.raises(KeyError, match="no impact report"):
        registry.impact_for("2.0.0")


def test_branch_from_copies_only_the_selected_history() -> None:
    main = VersionRegistry()
    main.add(entry("2.0.0", "root", ChangeKind.MAJOR))
    main.add(entry("2.1.0", "main", ChangeKind.MINOR, "2.0.0"))
    main.add(entry("2.2.0", "later-main", ChangeKind.MINOR, "2.1.0"))
    branch = main.branch_from("2.1.0")
    assert [str(item.version) for item in branch.history()] == ["2.0.0", "2.1.0"]
    branch.add(entry("2.1.1", "branch-fix", ChangeKind.PATCH, "2.1.0"))
    assert str(main.latest.version) == "2.2.0"
    assert str(branch.latest.version) == "2.1.1"


def test_merge_requires_approval_and_records_impact() -> None:
    main = VersionRegistry()
    main.add(entry("2.0.0", "root", ChangeKind.MAJOR))
    branch = main.branch_from("2.0.0")
    branch.add(entry("2.0.1", "branch", ChangeKind.PATCH, "2.0.0"))
    main.add(entry("2.1.0", "main", ChangeKind.MINOR, "2.0.0"))

    graph = VersionDependencyGraph()
    graph.add_dependency(
        ArtifactDependency("api", "schema", DependencyRelation.REQUIRES)
    )
    impact = graph.analyze(["schema"])
    approval = ApprovalRecord(
        "governance-board",
        "approval:merge-42",
        REVIEWED_AT,
    )
    merged = main.merge(
        branch.latest,
        source_branch="fix/rollback-path",
        snapshot_hash="merged-snapshot",
        rationale="Merge the reviewed rollback-path fix.",
        actor="release-engineer",
        change_kind=ChangeKind.PATCH,
        approval=approval,
        impact=impact,
    )
    assert str(merged.entry.version) == "2.1.1"
    assert merged.entry.parents == (
        SemVer.parse("2.1.0"),
        SemVer.parse("2.0.1"),
    )
    assert merged.entry.merge_sources == (SemVer.parse("2.0.1"),)
    assert merged.entry.metadata["approval_ref"] == "approval:merge-42"
    assert main.impact_for(merged.entry.version) == impact
    assert merged.to_dict()["entry"]["version"] == "2.1.1"
    assert merged.to_dict()["source_branch"] == "fix/rollback-path"

    restored = VersionRegistry.from_dict(main.to_dict())
    assert restored.latest == merged.entry
    assert restored.impact_for("2.1.1") == impact

    with pytest.raises(ValueError, match="already been merged"):
        main.merge(
            branch.latest,
            source_branch="fix/rollback-path",
            snapshot_hash="duplicate",
            rationale="duplicate",
            actor="release-engineer",
            change_kind=ChangeKind.PATCH,
            approval=approval,
            impact=impact,
        )

    higher_minor = main.branch_from("2.1.1")
    higher_minor.add(entry("2.2.0", "higher-minor", ChangeKind.MINOR, "2.1.1"))
    with pytest.raises(ValueError, match="at least minor"):
        main.merge(
            higher_minor.latest,
            source_branch="feature/higher-minor",
            snapshot_hash="understated",
            rationale="understated release",
            actor="release-engineer",
            change_kind=ChangeKind.PATCH,
            approval=approval,
            impact=impact,
        )


def test_merge_rejects_missing_approval_reference() -> None:
    with pytest.raises(ValueError, match="approval_ref"):
        ApprovalRecord("governance", "", REVIEWED_AT)
