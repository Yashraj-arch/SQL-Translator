"""SQLAlchemy engine and connection helpers."""

from contextlib import contextmanager
from typing import Iterator

from sqlalchemy import create_engine, text
from sqlalchemy.engine import Connection, Engine
from sqlalchemy.exc import SQLAlchemyError

from app.config import Settings, get_settings
from app.core.exceptions import DatabaseConnectionError


def create_db_engine(db_url: str | None = None, settings: Settings | None = None) -> Engine:
    """Create a SQLAlchemy engine for the target database URL."""
    cfg = settings or get_settings()
    resolved_url = (db_url or cfg.target_db_url or "").strip()
    if not resolved_url:
        raise DatabaseConnectionError(
            "No target database URL configured. Provide db_url or set TARGET_DB_URL in .env."
        )

    connect_args: dict[str, object] = {}
    if resolved_url.startswith("mysql"):
        connect_args["connect_timeout"] = cfg.db_query_timeout_seconds
    elif resolved_url.startswith("sqlite"):
        connect_args["check_same_thread"] = False

    try:
        return create_engine(resolved_url, pool_pre_ping=True, connect_args=connect_args)
    except Exception as exc:
        raise DatabaseConnectionError(f"Failed to initialize SQLAlchemy engine: {exc}") from exc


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
        raise DatabaseConnectionError(f"Database operation failed: {exc}") from exc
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
        raise DatabaseConnectionError(f"Database ping failed: {exc}") from exc
