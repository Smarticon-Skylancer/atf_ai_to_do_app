"""Authentication, throttling, and server-side session management."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Optional

from core.config import (
    CAPTCHA_AFTER_FAILS,
    LOCKOUT_MINUTES,
    MAX_FAILED_LOGINS,
    SESSION_IDLE_MINUTES,
    SESSION_MAX_HOURS,
)
from core.db import db_session
from core.models import LoginAttempt, Session, User
from core.security import (
    SecurityValidationError,
    dummy_verify,
    generate_session_token,
    hash_password,
    hash_token,
    normalize_email,
    validate_email,
    validate_password,
    verify_password,
)


class AuthError(ValueError):
    """Base exception for authentication failures."""


class DuplicateEmailError(AuthError):
    """Raised when signup uses an existing account."""


class InvalidCredentialsError(AuthError):
    """Raised for incorrect login credentials."""


class CaptchaRequiredError(AuthError):
    """Raised when a login attempt requires a captcha."""


class AccountLockedError(AuthError):
    """Raised when an identifier is temporarily locked."""


@dataclass(frozen=True)
class AuthResult:
    """Successful authentication result."""

    user: User
    raw_token: str


def utc_now(value: datetime | None = None) -> datetime:
    """Return timezone-aware UTC now or normalize a supplied timestamp."""
    if value is None:
        return datetime.now(timezone.utc)
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


def signup(email: str, password: str, confirm_password: str) -> AuthResult:
    """Create an account and establish a session."""
    if not email or not email.strip():
        raise AuthError("Enter your email address.")
    if not password:
        raise AuthError("Enter your password.")
    if password != confirm_password:
        raise AuthError("Passwords do not match.")

    normalized = validate_email(email)
    validate_password(password)

    with db_session() as db:
        existing = db.query(User).filter(User.email == normalized).first()
        if existing:
            raise DuplicateEmailError("An account with this email already exists.")
        user = User(email=normalized, password_hash=hash_password(password))
        db.add(user)
        db.flush()
        raw_token = create_session(user.id, db=db)
        db.expunge(user)
    return AuthResult(user=user, raw_token=raw_token)


def login(
    email: str,
    password: str,
    captcha_answer: Optional[str] = None,
    now: datetime | None = None,
) -> AuthResult:
    """Authenticate credentials and apply login throttling."""
    current = utc_now(now)
    if not email or not email.strip():
        raise AuthError("Enter your email address.")
    if not password:
        raise AuthError("Enter your password.")

    identifier = normalize_email(email)
    with db_session() as db:
        attempt = db.query(LoginAttempt).filter(LoginAttempt.identifier == identifier).first()
        if attempt and attempt.locked_until:
            locked_until = utc_now(attempt.locked_until)
            if locked_until > current:
                remaining = max(1, int((locked_until - current).total_seconds() // 60) + (1 if (locked_until - current).total_seconds() % 60 else 0))
                raise AccountLockedError(f"Too many failed attempts. Try again in {remaining} minute(s).")
            attempt.locked_until = None
            attempt.failed_count = 0

        if attempt and attempt.failed_count >= CAPTCHA_AFTER_FAILS:
            if captcha_answer is None:
                raise CaptchaRequiredError("Complete the captcha before trying again.")

        user = db.query(User).filter(User.email == identifier).first()
        password_valid = False
        if user:
            try:
                password_valid = verify_password(password, user.password_hash)
            except SecurityValidationError as exc:
                raise AuthError(str(exc)) from exc
        else:
            dummy_verify()

        if not password_valid:
            if attempt is None:
                attempt = LoginAttempt(identifier=identifier, failed_count=0)
                db.add(attempt)
            attempt.failed_count = (attempt.failed_count or 0) + 1
            attempt.last_failed_at = current
            if attempt.failed_count >= MAX_FAILED_LOGINS:
                attempt.locked_until = current + timedelta(minutes=LOCKOUT_MINUTES)
                db.flush()
                failure = "locked"
            else:
                failure = "invalid"
        else:
            failure = None
            attempt = db.query(LoginAttempt).filter(LoginAttempt.identifier == identifier).first()
            if attempt:
                db.delete(attempt)
            raw_token = create_session(user.id, now=current, db=db)
            db.expunge(user)

    if failure == "locked":
        raise AccountLockedError(f"Too many failed attempts. Try again in {LOCKOUT_MINUTES} minute(s).")
    if failure == "invalid":
        raise InvalidCredentialsError("Incorrect email or password.")
    return AuthResult(user=user, raw_token=raw_token)


def create_session(
    user_id: int,
    now: datetime | None = None,
    db=None,
) -> str:
    """Create a database-backed session and return its raw cookie token."""
    current = utc_now(now)
    raw_token = generate_session_token()
    record = Session(
        user_id=user_id,
        token_hash=hash_token(raw_token),
        created_at=current,
        last_seen_at=current,
        expires_at=current + timedelta(hours=SESSION_MAX_HOURS),
    )
    if db is not None:
        db.add(record)
        db.flush()
        return raw_token
    with db_session() as db:
        db.add(record)
    return raw_token


def validate_session(raw_token: str, now: datetime | None = None) -> User | None:
    """Validate and slide a session, or return None if expired or invalid."""
    if not raw_token:
        return None
    current = utc_now(now)
    with db_session() as db:
        db.query(Session).filter(
            Session.expires_at < current
        ).delete(synchronize_session=False)

        record = db.query(Session).filter(Session.token_hash == hash_token(raw_token)).first()
        if record is None:
            return None
        absolute_expiry = utc_now(record.expires_at)
        last_seen = utc_now(record.last_seen_at)
        if current >= absolute_expiry or current - last_seen >= timedelta(minutes=SESSION_IDLE_MINUTES):
            db.delete(record)
            return None
        if current - last_seen >= timedelta(seconds=60):
            record.last_seen_at = current
        db.flush()
        db.expunge(record)
        user = db.query(User).filter(User.id == record.user_id).first()
        if user:
            db.expunge(user)
        return user


def logout(raw_token: str) -> None:
    """Delete the server-side session row for a raw token."""
    if not raw_token:
        return
    with db_session() as db:
        db.query(Session).filter(Session.token_hash == hash_token(raw_token)).delete(synchronize_session=False)
