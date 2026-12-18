"""Database initialization tests."""

from concurrent.futures import ThreadPoolExecutor

from sqlalchemy import create_engine, inspect

import core.db as db_module
from core.models import Base


def test_init_db_is_idempotent_and_thread_safe(monkeypatch, tmp_path):
    database_path = tmp_path / "init-db.sqlite"
    engine = create_engine(
        f"sqlite:///{database_path}",
        connect_args={"check_same_thread": False},
        pool_pre_ping=True,
    )
    monkeypatch.setattr(db_module, "get_engine", lambda: engine)
    db_module.init_db.clear()

    try:
        db_module.init_db()
        db_module.init_db()
        with ThreadPoolExecutor(max_workers=2) as workers:
            futures = [workers.submit(db_module.init_db) for _ in range(2)]
            for future in futures:
                future.result()

        assert set(Base.metadata.tables).issubset(set(inspect(engine).get_table_names()))
    finally:
        db_module.init_db.clear()
        engine.dispose()
