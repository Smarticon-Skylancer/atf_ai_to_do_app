"""SQLAlchemy engine and database session helpers."""

from __future__ import annotations

from contextlib import contextmanager
import time
from threading import Lock
from typing import Iterator

import streamlit as st
from sqlalchemy import create_engine, event, inspect, text
from sqlalchemy.engine import Engine
from sqlalchemy.exc import IntegrityError, ProgrammingError
from sqlalchemy.orm import Session, sessionmaker

from core.config import DATABASE_URL

_INIT_DB_ADVISORY_LOCK_ID = 719_458_231
_INIT_DB_LOCK = Lock()


@st.cache_resource
def get_engine() -> Engine:
    """Create and cache the application database engine."""
    engine = create_engine(DATABASE_URL, pool_pre_ping=True)
    if engine.url.get_backend_name() == "sqlite":
        @event.listens_for(engine, "connect")
        def enable_sqlite_foreign_keys(dbapi_connection, _connection_record) -> None:
            cursor = dbapi_connection.cursor()
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.close()
    return engine


def _create_tables(engine: Engine, metadata) -> None:
    """Create tables under a Postgres transaction-level advisory lock."""
    with engine.begin() as connection:
        if engine.dialect.name == "postgresql":
            connection.execute(
                text("SELECT pg_advisory_xact_lock(:lock_id)"),
                {"lock_id": _INIT_DB_ADVISORY_LOCK_ID},
            )
        metadata.create_all(bind=connection)


def _all_tables_exist(engine: Engine, table_names: set[str]) -> bool:
    """Check that every application table exists in the configured schema."""
    return table_names.issubset(set(inspect(engine).get_table_names()))


def _is_existing_relation_error(exc: Exception) -> bool:
    """Return whether a DBAPI error indicates a relation or sequence collision."""
    message = str(exc).lower()
    return (
        "already exists" in message
        and any(word in message for word in ("relation", "sequence", "table", "index"))
    ) or (
        "pg_class_relname_nsp_index" in message
        and "duplicate key" in message
    )


@contextmanager
def db_session() -> Iterator[Session]:
    """Yield a transactional SQLAlchemy session."""
    factory = sessionmaker(bind=get_engine(), expire_on_commit=False)
    session = factory()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


@st.cache_resource
def init_db() -> None:
    """Create database tables once per process, safely across app sessions."""
    from core.models import Base

    engine = get_engine()
    table_names = set(Base.metadata.tables)
    with _INIT_DB_LOCK:
        try:
            _create_tables(engine, Base.metadata)
            return
        except (IntegrityError, ProgrammingError) as exc:
            if not _is_existing_relation_error(exc):
                raise
            if _all_tables_exist(engine, table_names):
                return

            time.sleep(0.2)
            try:
                _create_tables(engine, Base.metadata)
            except (IntegrityError, ProgrammingError) as retry_exc:
                if (
                    not _is_existing_relation_error(retry_exc)
                    or not _all_tables_exist(engine, table_names)
                ):
                    raise
