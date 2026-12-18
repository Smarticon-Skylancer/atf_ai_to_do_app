"""SQLAlchemy engine and database session helpers."""

from __future__ import annotations

from contextlib import contextmanager
from typing import Iterator

import streamlit as st
from sqlalchemy import create_engine, event
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

from core.config import DATABASE_URL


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


def init_db() -> None:
    """Create all database tables that do not already exist."""
    from core.models import Base

    Base.metadata.create_all(get_engine())
