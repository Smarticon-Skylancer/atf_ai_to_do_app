"""User-scoped item operations."""

from __future__ import annotations

from datetime import date

from sqlalchemy import case

from core.db import db_session
from core.models import Item, List


class NotFoundError(LookupError):
    """Raised when an owned record cannot be found."""


def _validate_text(text: str) -> str:
    """Trim and validate item text."""
    cleaned = text.strip()
    if not cleaned:
        raise ValueError("Item text is required.")
    if len(cleaned) > 500:
        raise ValueError("Item text must be 500 characters or fewer.")
    return cleaned


def _owned_list(db, user_id: int, list_id: int) -> List:
    record = db.query(List).filter(List.id == list_id, List.user_id == user_id).first()
    if record is None:
        raise NotFoundError("The requested list was not found.")
    return record


def _owned_item(db, user_id: int, item_id: int) -> Item:
    record = (
        db.query(Item)
        .join(List, Item.list_id == List.id)
        .filter(Item.id == item_id, List.user_id == user_id)
        .first()
    )
    if record is None:
        raise NotFoundError("The requested item was not found.")
    return record


def add_item(user_id: int, list_id: int, text: str, due_date: date | None = None) -> Item:
    """Add an item to an owned list."""
    cleaned = _validate_text(text)
    with db_session() as db:
        _owned_list(db, user_id, list_id)
        record = Item(list_id=list_id, text=cleaned, done=False, due_date=due_date)
        db.add(record)
        db.flush()
        record_id = record.id
    with db_session() as db:
        return db.query(Item).filter(Item.id == record_id).first()


def edit_item(
    user_id: int,
    item_id: int,
    text: str,
    due_date: date | None = None,
) -> Item:
    """Edit text and due date for an owned item."""
    cleaned = _validate_text(text)
    with db_session() as db:
        record = _owned_item(db, user_id, item_id)
        record.text = cleaned
        record.due_date = due_date
        db.flush()
        record_id = record.id
    with db_session() as db:
        return db.query(Item).filter(Item.id == record_id).first()


def set_done(user_id: int, item_id: int, done: bool) -> Item:
    """Set completion status for an owned item."""
    with db_session() as db:
        record = _owned_item(db, user_id, item_id)
        record.done = bool(done)
        db.flush()
        record_id = record.id
    with db_session() as db:
        return db.query(Item).filter(Item.id == record_id).first()


def delete_item(user_id: int, item_id: int) -> None:
    """Delete an owned item."""
    with db_session() as db:
        record = _owned_item(db, user_id, item_id)
        db.delete(record)


def get_items(user_id: int, list_id: int) -> list[Item]:
    """Return owned list items ordered open first, then created time."""
    with db_session() as db:
        _owned_list(db, user_id, list_id)
        rows = (
            db.query(Item)
            .join(List, Item.list_id == List.id)
            .filter(Item.list_id == list_id, List.user_id == user_id)
            .order_by(case((Item.done.is_(False), 0), else_=1), Item.created_at.asc(), Item.id.asc())
            .all()
        )
        for row in rows:
            db.expunge(row)
        return rows


def clear_completed(user_id: int, list_id: int) -> int:
    """Delete completed items from an owned list and return the deleted count."""
    with db_session() as db:
        _owned_list(db, user_id, list_id)
        query = (
            db.query(Item)
            .join(List, Item.list_id == List.id)
            .filter(Item.list_id == list_id, List.user_id == user_id, Item.done.is_(True))
        )
        count = query.count()
        query.delete(synchronize_session=False)
        return count
