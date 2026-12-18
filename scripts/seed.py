"""Idempotently seed a demo account and sample lists."""

from __future__ import annotations

import os
import sys
from pathlib import Path
from datetime import date, timedelta

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

load_dotenv()

from core.models import Base, Item, List, User
from core.security import hash_password, normalize_email


def seed() -> None:
    """Create or reuse the demo account and sample data."""
    database_url = os.getenv("DATABASE_URL", "sqlite:///user.db")
    if database_url.startswith("postgres://"):
        database_url = "postgresql://" + database_url[len("postgres://") :]
    engine = create_engine(database_url, pool_pre_ping=True)
    Base.metadata.create_all(engine)
    email = normalize_email(os.getenv("SEED_EMAIL", "demo@example.com"))
    password = os.getenv("SEED_PASSWORD", "Demo@12345")

    factory = sessionmaker(bind=engine, expire_on_commit=False)
    with factory() as db:
        user = db.query(User).filter(User.email == email).first()
        if user is None:
            user = User(email=email, password_hash=hash_password(password))
            db.add(user)
            db.flush()

        if not db.query(List).filter(List.user_id == user.id).first():
            work = List(user_id=user.id, name="Work")
            personal = List(user_id=user.id, name="Personal")
            db.add_all([work, personal])
            db.flush()
            db.add_all([
                Item(list_id=work.id, text="Prepare weekly review", done=False, due_date=date.today() + timedelta(days=2)),
                Item(list_id=work.id, text="Reply to team updates", done=True),
                Item(list_id=personal.id, text="Buy groceries", done=False, due_date=date.today() - timedelta(days=1)),
                Item(list_id=personal.id, text="Water the plants", done=False),
            ])
        db.commit()


if __name__ == "__main__":
    seed()
