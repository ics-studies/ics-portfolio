from __future__ import annotations

import hashlib
import http.client
import ipaddress
import socket
import sqlite3
import ssl
import urllib.error
import urllib.parse
import urllib.request
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

import yaml

from .change_monitor import monitor_document_versions
from .change_monitor_models import (
    MonitorRunItem,
    MonitorRunResult,
    MonitorSourceConfig,
    MonitorSourceDefinition,
)
from .change_monitor_report import render_change_monitor_json

MAX_SOURCE_BYTES = 10 * 1024 * 1024
MAX_REDIRECTS = 3
FETCH_TIMEOUT_SECONDS = 20
USER_AGENT = "ics-ai-reversibility-monitor/0.7"
SNAPSHOTS_TO_RETAIN = 3

_CONTENT_TYPE_EXTENSIONS = {
    "text/plain": ".txt",
    "text/markdown": ".md",
    "text/html": ".html",
    "application/xhtml+xml": ".html",
    "application/pdf": ".pdf",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document": ".docx",
}


@dataclass(frozen=True)
class FetchedSource:
    data: bytes
    filename: str
    content_type: str
    source_url: str | None
    collected_at: datetime


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


class _PinnedHTTPSConnection(http.client.HTTPSConnection):
    def __init__(
        self,
        hostname: str,
        port: int,
        addresses: list[tuple[int, int, int, tuple]],
        *,
        timeout: int,
    ) -> None:
        super().__init__(
            hostname,
            port,
            timeout=timeout,
            context=ssl.create_default_context(),
        )
        self._addresses = addresses

    def connect(self) -> None:
        last_error: OSError | None = None
        for family, socktype, proto, address in self._addresses:
            sock = socket.socket(family, socktype, proto)
            try:
                sock.settimeout(self.timeout)
                sock.connect(address)
                self.sock = self._context.wrap_socket(
                    sock,
                    server_hostname=self.host,
                )
                return
            except OSError as exc:
                last_error = exc
                sock.close()
        if last_error is not None:
            raise last_error
        raise OSError("No validated address was available for the monitor host.")


def load_monitor_config(path: str | Path) -> MonitorSourceConfig:
    config_path = Path(path).resolve()
    if not config_path.is_file():
        raise ValueError(f"Monitor configuration not found: {config_path}")
    data = yaml.safe_load(config_path.read_text(encoding="utf-8"))
    config = MonitorSourceConfig.model_validate(data)
    ids = [source.id for source in config.sources]
    if len(ids) != len(set(ids)):
        raise ValueError("Monitor source IDs must be unique.")
    for source in config.sources:
        if bool(source.url) == bool(source.path):
            raise ValueError(
                f"Source '{source.id}' must define exactly one of url or path."
            )
    return config


def _resolve_public_url(
    url: str,
) -> tuple[
    urllib.parse.ParseResult,
    list[tuple[int, int, int, tuple]],
]:
    parsed = urllib.parse.urlsplit(url)
    if parsed.scheme != "https":
        raise ValueError("Monitor URLs must use HTTPS.")
    if parsed.username or parsed.password:
        raise ValueError("Monitor URLs must not include credentials.")
    if not parsed.hostname:
        raise ValueError("Monitor URL must include a hostname.")
    if parsed.port not in {None, 443}:
        raise ValueError("Monitor URLs must use the default HTTPS port.")
    try:
        addresses = socket.getaddrinfo(
            parsed.hostname,
            parsed.port or 443,
            type=socket.SOCK_STREAM,
        )
    except OSError as exc:
        raise ValueError(f"Could not resolve monitor host: {parsed.hostname}") from exc
    if not addresses:
        raise ValueError(f"Monitor host has no addresses: {parsed.hostname}")
    resolved: list[tuple[int, int, int, tuple]] = []
    for family, socktype, proto, _canonical_name, address in addresses:
        ip = ipaddress.ip_address(address[0])
        if not ip.is_global:
            raise ValueError(f"Monitor URL resolves to a non-public address: {ip}")
        resolved.append((family, socktype, proto, address))
    return parsed, resolved


def _validate_public_url(url: str) -> urllib.parse.ParseResult:
    parsed, _addresses = _resolve_public_url(url)
    return parsed


def _extension_for_response(
    url: str,
    content_type: str,
) -> str:
    media_type = content_type.split(";", 1)[0].strip().lower()
    if media_type in _CONTENT_TYPE_EXTENSIONS:
        return _CONTENT_TYPE_EXTENSIONS[media_type]
    suffix = Path(urllib.parse.urlsplit(url).path).suffix.lower()
    if suffix in {".txt", ".md", ".markdown", ".html", ".htm", ".pdf", ".docx"}:
        return ".md" if suffix == ".markdown" else suffix
    if media_type == "application/octet-stream":
        raise ValueError("Monitor response type cannot be determined.")
    raise ValueError(f"Unsupported monitor response type: {media_type}")


def fetch_public_source(
    url: str,
    *,
    opener: Callable[..., object] | None = None,
) -> FetchedSource:
    current_url = url
    for redirect_count in range(MAX_REDIRECTS + 1):
        parsed, addresses = _resolve_public_url(current_url)
        if opener is not None:
            response = _open_with_injected_handler(opener, current_url)
        else:
            connection = _PinnedHTTPSConnection(
                parsed.hostname or "",
                parsed.port or 443,
                addresses,
                timeout=FETCH_TIMEOUT_SECONDS,
            )
            path = urllib.parse.urlunsplit(
                ("", "", parsed.path or "/", parsed.query, "")
            )
            try:
                connection.request(
                    "GET",
                    path,
                    headers={
                        "User-Agent": USER_AGENT,
                        "Accept": "text/html,text/plain,text/markdown,"
                        "application/pdf,application/vnd.openxmlformats-"
                        "officedocument.wordprocessingml.document",
                    },
                )
                response = connection.getresponse()
            except Exception:
                connection.close()
                raise
        status = getattr(response, "status", None) or getattr(response, "code", 0)
        headers = response.headers
        if status in {301, 302, 303, 307, 308}:
            location = headers.get("Location")
            response.close()
            if opener is None:
                connection.close()
            if not location:
                raise ValueError("Monitor redirect has no Location header.")
            current_url = urllib.parse.urljoin(current_url, location)
            if redirect_count >= MAX_REDIRECTS:
                raise ValueError("Monitor source exceeded the redirect limit.")
            continue
        if status >= 400:
            response.close()
            if opener is None:
                connection.close()
            raise ValueError(f"Monitor source returned HTTP {status}.")
        content_type = headers.get_content_type()
        extension = _extension_for_response(current_url, content_type)
        data = response.read(MAX_SOURCE_BYTES + 1)
        response.close()
        if opener is None:
            connection.close()
        if len(data) > MAX_SOURCE_BYTES:
            raise ValueError("Monitor source exceeds the 10 MB limit.")
        path = urllib.parse.urlsplit(current_url).path
        stem = Path(path).name or "source"
        if "." in stem:
            stem = ".".join(stem.split(".")[:-1]) or "source"
        filename = f"{stem[:120]}{extension}"
        return FetchedSource(
            data=data,
            filename=filename,
            content_type=content_type,
            source_url=current_url,
            collected_at=datetime.now(UTC),
        )
    raise ValueError("Monitor source exceeded the redirect limit.")


def _open_with_injected_handler(
    opener: Callable[..., object],
    current_url: str,
):
    request = urllib.request.Request(
        current_url,
        headers={
            "User-Agent": USER_AGENT,
            "Accept": "text/html,text/plain,text/markdown,application/pdf,"
            "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        },
    )
    try:
        return opener(request, timeout=FETCH_TIMEOUT_SECONDS)
    except urllib.error.HTTPError as exc:
        if exc.code in {301, 302, 303, 307, 308}:
            return exc
        raise ValueError(f"Monitor source returned HTTP {exc.code}.") from exc


def fetch_configured_source(source: MonitorSourceDefinition) -> FetchedSource:
    if source.url:
        return fetch_public_source(source.url)
    if source.path:
        path = Path(source.path).resolve()
        if not path.is_file():
            raise ValueError(f"Monitor source file not found: {path}")
        data = path.read_bytes()
        if len(data) > MAX_SOURCE_BYTES:
            raise ValueError("Monitor source exceeds the 10 MB limit.")
        return FetchedSource(
            data=data,
            filename=path.name,
            content_type="application/octet-stream",
            source_url=None,
            collected_at=datetime.now(UTC),
        )
    raise ValueError(f"Source '{source.id}' has no URL or path.")


class MonitorStateStore:
    def __init__(self, state_dir: str | Path) -> None:
        self.root = Path(state_dir).resolve()
        self.root.mkdir(parents=True, exist_ok=True)
        self.snapshot_dir = self.root / "snapshots"
        self.report_dir = self.root / "reports"
        self.snapshot_dir.mkdir(parents=True, exist_ok=True)
        self.report_dir.mkdir(parents=True, exist_ok=True)
        self.db_path = self.root / "monitor.sqlite3"
        self._initialize()

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.db_path, timeout=30)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA journal_mode = WAL")
        return connection

    def _initialize(self) -> None:
        with self._connect() as connection:
            connection.executescript(
                """
                CREATE TABLE IF NOT EXISTS sources (
                    source_id TEXT PRIMARY KEY,
                    label TEXT NOT NULL,
                    profile TEXT NOT NULL,
                    scope TEXT NOT NULL DEFAULT 'single_system',
                    source_url TEXT,
                    source_path TEXT,
                    enabled INTEGER NOT NULL,
                    updated_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS snapshots (
                    source_id TEXT NOT NULL,
                    sha256 TEXT NOT NULL,
                    filename TEXT NOT NULL,
                    content_type TEXT NOT NULL,
                    source_url TEXT,
                    snapshot_path TEXT NOT NULL,
                    collected_at TEXT NOT NULL,
                    PRIMARY KEY (source_id, sha256)
                );
                CREATE TABLE IF NOT EXISTS changes (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    source_id TEXT NOT NULL,
                    previous_sha256 TEXT NOT NULL,
                    current_sha256 TEXT NOT NULL,
                    report_path TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );
                """
            )
            columns = {
                row["name"] for row in connection.execute("PRAGMA table_info(sources)")
            }
            if "scope" not in columns:
                connection.execute(
                    "ALTER TABLE sources "
                    "ADD COLUMN scope TEXT NOT NULL DEFAULT 'single_system'"
                )

    def _upsert_source(
        self,
        connection: sqlite3.Connection,
        source: MonitorSourceDefinition,
    ) -> None:
        connection.execute(
            """
            INSERT INTO sources
              (source_id, label, profile, scope, source_url, source_path,
               enabled, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(source_id) DO UPDATE SET
              label = excluded.label,
              profile = excluded.profile,
              scope = excluded.scope,
              source_url = excluded.source_url,
              source_path = excluded.source_path,
              enabled = excluded.enabled,
              updated_at = excluded.updated_at
            """,
            (
                source.id,
                source.label,
                source.profile,
                source.scope,
                source.url,
                source.path,
                int(source.enabled),
                datetime.now(UTC).isoformat(),
            ),
        )

    def _latest_snapshot(
        self,
        connection: sqlite3.Connection,
        source_id: str,
    ) -> sqlite3.Row | None:
        return connection.execute(
            """
            SELECT * FROM snapshots
            WHERE source_id = ?
            ORDER BY collected_at DESC
            LIMIT 1
            """,
            (source_id,),
        ).fetchone()

    def record_snapshot(
        self,
        source: MonitorSourceDefinition,
        fetched: FetchedSource,
    ) -> tuple[str, Path | None, str]:
        sha256 = hashlib.sha256(fetched.data).hexdigest()
        with self._connect() as connection:
            self._upsert_source(connection, source)
            previous = self._latest_snapshot(connection, source.id)
            if previous is not None and previous["sha256"] == sha256:
                return "unchanged", None, sha256

            extension = Path(fetched.filename).suffix.lower() or ".txt"
            snapshot_path = self.snapshot_dir / source.id / f"{sha256}{extension}"
            snapshot_path.parent.mkdir(parents=True, exist_ok=True)
            snapshot_path.write_bytes(fetched.data)
            connection.execute(
                """
                INSERT OR IGNORE INTO snapshots
                  (source_id, sha256, filename, content_type, source_url,
                   snapshot_path, collected_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    source.id,
                    sha256,
                    fetched.filename,
                    fetched.content_type,
                    fetched.source_url,
                    str(snapshot_path),
                    fetched.collected_at.isoformat(),
                ),
            )

            if previous is None:
                self._retain_snapshots(connection, source.id)
                return "baseline_created", None, sha256

            previous_path = Path(previous["snapshot_path"])
            report = monitor_document_versions(
                previous_path.read_bytes(),
                previous["filename"],
                fetched.data,
                fetched.filename,
                source_id=source.id,
                source_label=source.label,
                profile=source.profile,
                scope=source.scope,
                previous_collected_at=datetime.fromisoformat(previous["collected_at"]),
                current_collected_at=fetched.collected_at,
                previous_source_url=previous["source_url"],
                current_source_url=fetched.source_url,
            )
            report_path = (
                self.report_dir
                / source.id
                / f"{fetched.collected_at:%Y%m%dT%H%M%SZ}-{sha256[:12]}.json"
            )
            report_path.parent.mkdir(parents=True, exist_ok=True)
            report_path.write_text(
                render_change_monitor_json(report),
                encoding="utf-8",
            )
            connection.execute(
                """
                INSERT INTO changes
                  (source_id, previous_sha256, current_sha256, report_path, created_at)
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    source.id,
                    previous["sha256"],
                    sha256,
                    str(report_path),
                    fetched.collected_at.isoformat(),
                ),
            )
            self._retain_snapshots(connection, source.id)
            return "change_detected", report_path, sha256

    def _retain_snapshots(
        self,
        connection: sqlite3.Connection,
        source_id: str,
    ) -> None:
        rows = connection.execute(
            """
            SELECT sha256, snapshot_path FROM snapshots
            WHERE source_id = ?
            ORDER BY collected_at DESC
            """,
            (source_id,),
        ).fetchall()
        for row in rows[SNAPSHOTS_TO_RETAIN:]:
            Path(row["snapshot_path"]).unlink(missing_ok=True)
            connection.execute(
                "DELETE FROM snapshots WHERE source_id = ? AND sha256 = ?",
                (source_id, row["sha256"]),
            )

    def status(self) -> list[dict[str, object]]:
        with self._connect() as connection:
            rows = connection.execute(
                """
                SELECT s.*, p.sha256 AS latest_sha256,
                       p.collected_at AS latest_collected_at
                FROM sources AS s
                LEFT JOIN snapshots AS p
                  ON p.source_id = s.source_id
                 AND p.collected_at = (
                   SELECT MAX(p2.collected_at)
                   FROM snapshots AS p2
                   WHERE p2.source_id = s.source_id
                 )
                ORDER BY s.source_id
                """
            ).fetchall()
        return [dict(row) for row in rows]

    def recent_changes(self, limit: int = 50) -> list[dict[str, object]]:
        with self._connect() as connection:
            rows = connection.execute(
                """
                SELECT * FROM changes
                ORDER BY created_at DESC
                LIMIT ?
                """,
                (limit,),
            ).fetchall()
        return [dict(row) for row in rows]


def run_monitor_config(
    config_path: str | Path,
    state_dir: str | Path,
    *,
    fetcher: Callable[[MonitorSourceDefinition], FetchedSource] | None = None,
) -> MonitorRunResult:
    config = load_monitor_config(config_path)
    store = MonitorStateStore(state_dir)
    collect = fetcher or fetch_configured_source
    items: list[MonitorRunItem] = []
    counts = {
        "baseline_created": 0,
        "unchanged": 0,
        "change_detected": 0,
        "failed": 0,
    }
    for source in config.sources:
        if not source.enabled:
            continue
        try:
            fetched = collect(source)
            status, report_path, sha256 = store.record_snapshot(source, fetched)
            counts[status] += 1
            items.append(
                MonitorRunItem(
                    source_id=source.id,
                    label=source.label,
                    status=status,
                    current_sha256=sha256,
                    report_path=str(report_path) if report_path else None,
                )
            )
        except Exception as exc:  # noqa: BLE001
            counts["failed"] += 1
            items.append(
                MonitorRunItem(
                    source_id=source.id,
                    label=source.label,
                    status="failed",
                    error=f"{type(exc).__name__}: {exc}",
                )
            )
    return MonitorRunResult(
        generated_at=datetime.now(UTC),
        state_directory=str(store.root),
        source_count=sum(source.enabled for source in config.sources),
        baseline_count=counts["baseline_created"],
        unchanged_count=counts["unchanged"],
        changed_count=counts["change_detected"],
        failed_count=counts["failed"],
        items=items,
    )
