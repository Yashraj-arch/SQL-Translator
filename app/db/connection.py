"""SQLAlchemy engine and connection helpers with URL, SSRF, and credential-redaction guards."""

from contextlib import contextmanager
import ipaddress
import re
from typing import Iterator
from urllib.parse import urlparse

from sqlalchemy import create_engine, text
from sqlalchemy.engine import Connection, Engine
from sqlalchemy.exc import SQLAlchemyError

from app.config import Settings, get_settings
from app.core.audit_logger import log_security_event
from app.core.exceptions import DatabaseConnectionError, UnsafeDatabaseURLError

ALLOWED_DB_SCHEMES = {
    "mysql",
    "mysql+pymysql",
    "postgresql",
    "postgresql+psycopg2",
    "postgres",
    "sqlite",
}

BLOCKED_METADATA_HOSTS = {
    "169.254.169.254",
    "100.100.100.200",
    "metadata.google.internal",
    "metadata.goog",
}

_URL_SECRET_RE = re.compile(r"://([^:/\s]+):([^@/\s]+)@")


def redact_db_secrets(message: str) -> str:
    """Mask embedded passwords inside SQLAlchemy connection URLs before logging/returning."""
    return _URL_SECRET_RE.sub(r"://\1:***@", message)


def validate_db_url(raw_url: str, settings: Settings, is_client_override: bool = False) -> str:
    """Validate database URL scheme, SSRF metadata targets, and client override policy."""
    url = (raw_url or "").strip()
    if not url:
        raise DatabaseConnectionError(
            "No target database URL configured. Provide db_url or set TARGET_DB_URL in .env."
        )

    if is_client_override and not settings.allow_client_db_url:
        log_security_event(
            event_type="UNSAFE_DB_URL_BLOCKED",
            detail="Client-supplied db_url rejected by server policy.",
        )
        raise UnsafeDatabaseURLError("Client-supplied database URLs are disabled on this server.")

    parsed = urlparse(url)
    scheme = (parsed.scheme or "").lower()
    if scheme not in ALLOWED_DB_SCHEMES:
        raise UnsafeDatabaseURLError(
            f"Unsupported database scheme '{scheme}'. Allowed: mysql+pymysql, postgresql+psycopg2, sqlite."
        )

    if scheme == "sqlite":
        if is_client_override and not settings.allow_local_sqlite:
            raise UnsafeDatabaseURLError("Client-supplied SQLite URLs are disabled.")
        return url

    host = (parsed.hostname or "").strip().lower()
    if not host or host in BLOCKED_METADATA_HOSTS:
        log_security_event(
            event_type="UNSAFE_DB_URL_BLOCKED",
            detail="Blocked missing or metadata IP host in db_url.",
            severity="HIGH",
        )
        raise UnsafeDatabaseURLError("Database host is blocked by security policy.")

    try:
        ip_obj = ipaddress.ip_address(host)
        if ip_obj.is_link_local or ip_obj.is_multicast:
            raise UnsafeDatabaseURLError("Link-local or multicast database hosts are not permitted.")
    except ValueError:
        pass

    if is_client_override and settings.allowed_db_hosts:
        allowed = {h.strip().lower() for h in settings.allowed_db_hosts}
        if host not in allowed:
            raise UnsafeDatabaseURLError("Database host is not in the server's ALLOWED_DB_HOSTS list.")

    return url


def create_db_engine(db_url: str | None = None, settings: Settings | None = None) -> Engine:
    """Create a SQLAlchemy engine for the validated target database URL."""
    cfg = settings or get_settings()
    is_override = bool(db_url and db_url.strip())
    resolved_url = validate_db_url(
        db_url if is_override else cfg.target_db_url,
        settings=cfg,
        is_client_override=is_override,
    )

    connect_args: dict[str, object] = {}
    if resolved_url.startswith("mysql"):
        connect_args["connect_timeout"] = cfg.db_query_timeout_seconds
    elif resolved_url.startswith("postgresql"):
        connect_args["connect_timeout"] = cfg.db_query_timeout_seconds
    elif resolved_url.startswith("sqlite"):
        connect_args["check_same_thread"] = False

    try:
        return create_engine(resolved_url, pool_pre_ping=True, connect_args=connect_args)
    except Exception as exc:
        raise DatabaseConnectionError(
            f"Failed to initialize SQLAlchemy engine: {redact_db_secrets(str(exc))}"
        ) from exc


def apply_session_timeout(conn: Connection, timeout_seconds: int) -> None:
    """Best-effort per-session query timeout for MySQL and PostgreSQL connections."""
    dialect = conn.dialect.name.lower()
    timeout_ms = max(1, int(timeout_seconds)) * 1000
    try:
        if dialect.startswith("mysql"):
            conn.execute(text(f"SET SESSION MAX_EXECUTION_TIME = {timeout_ms}"))
        elif dialect.startswith("postgres"):
            conn.execute(text(f"SET LOCAL statement_timeout = {timeout_ms}"))
    except SQLAlchemyError:
        # Fallback cleanly on dialects or permissions that disallow session variables
        pass


@contextmanager
def open_db_connection(
    db_url: str | None = None,
    settings: Settings | None = None,
    engine: Engine | None = None,
) -> Iterator[Connection]:
    """Yield an active SQLAlchemy connection and dispose temporary engines cleanly."""
    owns_engine = engine is None
    active_engine = engine or create_db_engine(db_url=db_url, settings=settings)
    try:
        with active_engine.connect() as conn:
            yield conn
    except SQLAlchemyError as exc:
        raise DatabaseConnectionError(
            f"Database operation failed: {redact_db_secrets(str(exc))}"
        ) from exc
    finally:
        if owns_engine:
            active_engine.dispose()


def ping_database(engine: Engine) -> bool:
    """Verify database connectivity with a lightweight SELECT 1."""
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        return True
    except SQLAlchemyError as exc:
        raise DatabaseConnectionError(
            f"Database ping failed: {redact_db_secrets(str(exc))}"
        ) from exc
