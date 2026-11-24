from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import UTC, datetime
from enum import Enum
from typing import Any

from .models import SourceRef
from .serialization import to_jsonable
from .version import SemVer


class ChangeKind(str, Enum):
    MAJOR = "major"
    MINOR = "minor"
    PATCH = "patch"
    PRERELEASE = "prerelease"
    RELEASE = "release"


@dataclass(frozen=True)
class VersionEntry:
    version: SemVer
    snapshot_hash: str
    change_kind: ChangeKind
    rationale: str
    actor: str
    approved_by: str
    sources: tuple[SourceRef, ...] = ()
    parents: tuple[SemVer, ...] = ()
    rollback_of: SemVer | None = None
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))
    metadata: dict[str, str] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        payload = asdict(self)
        payload["version"] = str(self.version)
        payload["parents"] = [str(parent) for parent in self.parents]
        payload["rollback_of"] = str(self.rollback_of) if self.rollback_of else None
        return to_jsonable(payload)


@dataclass(frozen=True)
class RollbackResult:
    entry: VersionEntry
    restored_snapshot_hash: str
    superseded_version: SemVer

    def to_dict(self) -> dict[str, Any]:
        payload = asdict(self)
        payload["entry"]["version"] = str(self.entry.version)
        payload["entry"]["parents"] = [str(parent) for parent in self.entry.parents]
        payload["entry"]["rollback_of"] = (
            str(self.entry.rollback_of) if self.entry.rollback_of else None
        )
        payload["superseded_version"] = str(self.superseded_version)
        return to_jsonable(payload)


class VersionRegistry:
    """Append-only governance ledger for a versioned normative object."""

    def __init__(self) -> None:
        self._entries: list[VersionEntry] = []
        self._by_version: dict[tuple[int, int, int, str | None], VersionEntry] = {}

    @staticmethod
    def _key(version: SemVer) -> tuple[int, int, int, str | None]:
        return (*version.core, version.prerelease)

    def add(self, entry: VersionEntry) -> None:
        if not entry.snapshot_hash.strip():
            raise ValueError("snapshot_hash is required")
        if not entry.rationale.strip():
            raise ValueError("rationale is required")
        if not entry.actor.strip() or not entry.approved_by.strip():
            raise ValueError("actor and approved_by are required")
        key = self._key(entry.version)
        if key in self._by_version:
            raise ValueError(f"version already exists: {entry.version}")

        if self._entries:
            previous = self._entries[-1].version
            if entry.version <= previous:
                raise ValueError(
                    f"new version {entry.version} must be greater than {previous}"
                )
            expected_kind = _required_change_kind(previous, entry.version)
            if entry.change_kind != expected_kind:
                raise ValueError(
                    f"{entry.version} requires change_kind={expected_kind.value}"
                )
            if previous not in entry.parents:
                raise ValueError("new entry must name the current version as a parent")
        elif entry.parents:
            raise ValueError("first version must not declare parents")

        self._entries.append(entry)
        self._by_version[key] = entry

    def get(self, version: SemVer | str) -> VersionEntry:
        parsed = version if isinstance(version, SemVer) else SemVer.parse(version)
        try:
            return self._by_version[self._key(parsed)]
        except KeyError as exc:
            raise KeyError(f"unknown version: {parsed}") from exc

    @property
    def latest(self) -> VersionEntry:
        if not self._entries:
            raise ValueError("registry is empty")
        return self._entries[-1]

    def history(self) -> tuple[VersionEntry, ...]:
        return tuple(self._entries)

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema_version": "1.0.0",
            "entries": [entry.to_dict() for entry in self._entries],
        }

    @classmethod
    def from_dict(cls, payload: dict[str, Any]) -> VersionRegistry:
        if payload.get("schema_version") != "1.0.0":
            raise ValueError("unsupported version-ledger schema")
        registry = cls()
        for raw in payload.get("entries", []):
            created_at = raw.get("created_at")
            registry.add(
                VersionEntry(
                    version=SemVer.parse(raw["version"]),
                    snapshot_hash=raw["snapshot_hash"],
                    change_kind=ChangeKind(raw["change_kind"]),
                    rationale=raw["rationale"],
                    actor=raw["actor"],
                    approved_by=raw["approved_by"],
                    sources=tuple(
                        SourceRef(**source) for source in raw.get("sources", [])
                    ),
                    parents=tuple(
                        SemVer.parse(version) for version in raw.get("parents", [])
                    ),
                    rollback_of=(
                        SemVer.parse(raw["rollback_of"])
                        if raw.get("rollback_of")
                        else None
                    ),
                    created_at=datetime.fromisoformat(created_at)
                    if created_at
                    else datetime.now(UTC),
                    metadata=dict(raw.get("metadata", {})),
                )
            )
        return registry

    def rollback(
        self,
        target: SemVer | str,
        *,
        actor: str,
        approved_by: str,
        rationale: str,
        change_kind: ChangeKind | None = None,
        metadata: dict[str, str] | None = None,
    ) -> RollbackResult:
        current = self.latest
        target_entry = self.get(target)
        kind = change_kind or ChangeKind.PATCH
        if kind == ChangeKind.PRERELEASE:
            raise ValueError("rollback cannot target an unreleased prerelease")
        if kind == ChangeKind.PATCH:
            next_version = current.version.bump_patch()
        elif kind == ChangeKind.MINOR:
            next_version = current.version.bump_minor()
        else:
            next_version = current.version.bump_major()

        entry = VersionEntry(
            version=next_version,
            snapshot_hash=target_entry.snapshot_hash,
            change_kind=kind,
            rationale=rationale,
            actor=actor,
            approved_by=approved_by,
            sources=target_entry.sources,
            parents=(current.version,),
            rollback_of=target_entry.version,
            metadata={
                "operation": "rollback",
                "restored_from": str(target_entry.version),
                **(metadata or {}),
            },
        )
        self.add(entry)
        return RollbackResult(
            entry=entry,
            restored_snapshot_hash=target_entry.snapshot_hash,
            superseded_version=current.version,
        )


def _required_change_kind(previous: SemVer, current: SemVer) -> ChangeKind:
    if current.core == previous.core:
        if previous.prerelease and current.prerelease is None:
            return ChangeKind.RELEASE
        if previous.prerelease and current.prerelease:
            return ChangeKind.PRERELEASE
        raise ValueError("same-core version transition is not a forward release")
    if current.major != previous.major:
        if (current.minor, current.patch) != (0, 0):
            raise ValueError("major version bump must reset minor and patch to zero")
        if current.prerelease:
            return ChangeKind.PRERELEASE
        return ChangeKind.MAJOR
    if current.minor != previous.minor:
        if current.patch != 0:
            raise ValueError("minor version bump must reset patch to zero")
        if current.prerelease:
            return ChangeKind.PRERELEASE
        return ChangeKind.MINOR
    if current.patch != previous.patch:
        if current.prerelease:
            return ChangeKind.PRERELEASE
        return ChangeKind.PATCH
    raise ValueError("version did not increase")
