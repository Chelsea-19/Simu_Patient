"""
Database engine and session management.

SQLModel tables are created automatically on first startup via init_db().
"""

from __future__ import annotations

from typing import Generator

from sqlalchemy import inspect, text
from sqlmodel import Session, SQLModel, create_engine

from app.core.config import get_settings
from app.core.logging import get_logger

logger = get_logger("db")

_engine = None


def _get_engine():
    """Create or return the cached database engine."""
    global _engine
    if _engine is None:
        settings = get_settings()
        connect_args = {}
        if settings.DATABASE_URL.startswith("sqlite"):
            connect_args["check_same_thread"] = False
        _engine = create_engine(
            settings.DATABASE_URL,
            echo=settings.DEBUG,
            connect_args=connect_args,
        )
        logger.info("Database engine created: %s", _engine.dialect.name)
    return _engine


def ensure_action_trace_sequence_column(engine) -> None:
    """Backfill sequence_number column and unique index on legacy SQLite databases."""
    inspector = inspect(engine)
    if "action_trace" not in inspector.get_table_names():
        return
    columns = {col["name"] for col in inspector.get_columns("action_trace")}
    with engine.begin() as conn:
        if "sequence_number" not in columns:
            conn.execute(text("ALTER TABLE action_trace ADD COLUMN sequence_number INTEGER"))
        conn.execute(
            text(
                "CREATE UNIQUE INDEX IF NOT EXISTS uq_action_trace_session_seq "
                "ON action_trace (session_id, sequence_number)"
            )
        )


def init_db() -> None:
    """
    Create all tables that do not exist yet.

    Model imports register tables with SQLModel metadata.
    """
    import app.models  # noqa: F401

    engine = _get_engine()
    SQLModel.metadata.create_all(engine)
    ensure_action_trace_sequence_column(engine)
    logger.info("Database tables initialized")


def get_session() -> Generator[Session, None, None]:
    """Yield a database session and ensure proper cleanup."""
    engine = _get_engine()
    with Session(engine) as session:
        yield session
