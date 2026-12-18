"""Cross-user isolation tests."""

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

import core.db as db_module
from core.models import Base
from services.auth_service import signup
from services.item_service import (
    NotFoundError as ItemNotFound,
    add_item,
    delete_item,
    edit_item,
    get_items,
    set_done,
)
from services.list_service import (
    NotFoundError as ListNotFound,
    create_list,
    delete_list,
    get_lists_with_counts,
    rename_list,
)


@pytest.fixture
def db(monkeypatch):
    engine = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False})
    Base.metadata.create_all(engine)
    monkeypatch.setattr(db_module, "get_engine", lambda: engine)
    yield engine


def test_cross_user_list_and_item_isolation(db):
    user_a = signup("a@example.com", "StrongPass123", "StrongPass123").user
    user_b = signup("b@example.com", "StrongPass123", "StrongPass123").user
    list_a = create_list(user_a.id, "Private")
    item_a = add_item(user_a.id, list_a.id, "Secret")

    assert get_lists_with_counts(user_b.id) == []
    with pytest.raises(ItemNotFound):
        get_items(user_b.id, list_a.id)
    with pytest.raises(ListNotFound):
        rename_list(user_b.id, list_a.id, "Hijacked")
    with pytest.raises(ListNotFound):
        delete_list(user_b.id, list_a.id)
    with pytest.raises(ItemNotFound):
        edit_item(user_b.id, item_a.id, "Hijacked")
    with pytest.raises(ItemNotFound):
        set_done(user_b.id, item_a.id, True)
    with pytest.raises(ItemNotFound):
        delete_item(user_b.id, item_a.id)
