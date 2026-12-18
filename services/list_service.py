"""User-scoped list operations."""

from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy import case, func
from sqlalchemy.orm import aliased

from core.db import db_session
from core.models import Item, List


class NotFoundError(LookupError):
    """Raised when an owned record cannot be found."""


@dataclass(frozen=True)
class ListSummary:
    """A list with open and total item counts."""

    id: int
    name: str
    open_count: int
    total_count: int


def _validate_name(name: str) -> str:
    """Trim and validate a list name."""
    cleaned = name.strip()
    if not cleaned:
        raise ValueError("List name is required.")
    if len(cleaned) > 100:
        raise ValueError("List name must be 100 characters or fewer.")
    return cleaned


def _owned_list(db, user_id: int, list_id: int) -> List:
    """Fetch a list strictly scoped to its owner."""
    result = db.query(List).filter(List.id == list_id, List.user_id == user_id).first()
    if result is None:
        raise NotFoundError("The requested list was not found.")
    return result


def create_list(user_id: int, name: str) -> ListSummary:
    """Create a list owned by user_id."""
    cleaned = _validate_name(name)
    with db_session() as db:
        record = List(user_id=user_id, name=cleaned)
        db.add(record)
        db.flush()
        record_id = record.id
        record_name = record.name
    return ListSummary(record_id, record_name, 0, 0)


def rename_list(user_id: int, list_id: int, name: str) -> ListSummary:
    """Rename an owned list."""
    cleaned = _validate_name(name)
    with db_session() as db:
        record = _owned_list(db, user_id, list_id)
        record.name = cleaned
        db.flush()
        record_id = record.id
        record_name = record.name
    return ListSummary(record_id, record_name, 0, 0)


def delete_list(user_id: int, list_id: int) -> None:
    """Delete an owned list and its items."""
    with db_session() as db:
        record = _owned_list(db, user_id, list_id)
        db.delete(record)


def get_lists_with_counts(user_id: int) -> list[ListSummary]:
    """Return owned lists and counts in one grouped query."""
    with db_session() as db:
        rows = (
            db.query(
                List.id,
                List.name,
                func.count(Item.id),
                func.sum(case((Item.done.is_(False), 1), else_=0)),
            )
            .outerjoin(Item, Item.list_id == List.id)
            .filter(List.user_id == user_id)
            .group_by(List.id, List.name)
            .order_by(List.created_at.asc())
            .all()
        )
    return [
        ListSummary(
            id=row[0],
            name=row[1],
            open_count=int(row[3] or 0),
            total_count=int(row[2] or 0),
        )
        for row in rows
    ]
