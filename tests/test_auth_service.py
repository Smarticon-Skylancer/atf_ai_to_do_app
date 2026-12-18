"""Authentication service tests."""

from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy import create_engine
from sqlalchemy import text

import core.db as db_module
from core.models import Base
from services.auth_service import (
    AccountLockedError,
    CaptchaRequiredError,
    DuplicateEmailError,
    InvalidCredentialsError,
    login,
    signup,
    validate_session,
)
from core.security import SecurityValidationError
from ui.auth_page import friendly_auth_error


@pytest.fixture
def db(monkeypatch):
    engine = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False})
    Base.metadata.create_all(engine)
    monkeypatch.setattr(db_module, "get_engine", lambda: engine)
    yield engine


def test_signup_duplicate(db):
    signup("Test@Example.com", "StrongPass123", "StrongPass123")
    with pytest.raises(DuplicateEmailError):
        signup("test@example.com", "StrongPass123", "StrongPass123")


def test_signup_bad_email(db):
    with pytest.raises(SecurityValidationError, match="Enter a valid email address"):
        signup("not-an-email", "StrongPass123", "StrongPass123")


def test_signup_short_password(db):
    with pytest.raises(SecurityValidationError, match="Password must be at least 8 characters"):
        signup("short@example.com", "1234567", "1234567")


def test_signup_mismatched_confirmation(db):
    with pytest.raises(Exception, match="Passwords do not match"):
        signup("mismatch@example.com", "StrongPass123", "DifferentPass123")


def test_signup_empty_fields(db):
    with pytest.raises(Exception, match="Enter your email address"):
        signup("", "StrongPass123", "StrongPass123")
    with pytest.raises(Exception, match="Enter your password"):
        signup("empty@example.com", "", "")


def test_friendly_auth_error_mapping(db):
    assert friendly_auth_error(SecurityValidationError("Enter a valid email address.")) == "Enter a valid email address."


def test_wrong_password_generic(db):
    signup("wrong@example.com", "StrongPass123", "StrongPass123")
    with pytest.raises(InvalidCredentialsError):
        login("wrong@example.com", "BadPassword")


def test_lockout_after_five(db):
    signup("lock@example.com", "StrongPass123", "StrongPass123")
    now = datetime.now(timezone.utc)
    for attempt_number in range(5):
        try:
            captcha = "ABCDE" if attempt_number >= 2 else None
            login("lock@example.com", "BadPassword", captcha_answer=captcha, now=now)
        except (InvalidCredentialsError, AccountLockedError, CaptchaRequiredError):
            pass
    with pytest.raises(AccountLockedError):
        login("lock@example.com", "StrongPass123", now=now)


def test_session_absolute_expiry(db):
    result = signup("session@example.com", "StrongPass123", "StrongPass123")
    now = datetime.now(timezone.utc)
    assert validate_session(result.raw_token, now=now) is not None
    assert validate_session(result.raw_token, now=now + timedelta(hours=25)) is None
