"""Password, email, and session-token security helpers."""

from __future__ import annotations

import hashlib
import re
import secrets

import bcrypt


EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
DUMMY_PASSWORD_HASH = bcrypt.hashpw(b"dummy-password", bcrypt.gensalt(rounds=12))


class SecurityValidationError(ValueError):
    """Raised when security-sensitive input is invalid."""


def normalize_email(email: str) -> str:
    """Normalize an email address for storage and lookup."""
    return email.strip().lower()


def validate_email(email: str) -> str:
    """Validate and normalize an email address."""
    normalized = normalize_email(email)
    if not normalized:
        raise SecurityValidationError("Enter your email address.")
    if len(normalized) > 320 or not EMAIL_RE.fullmatch(normalized):
        raise SecurityValidationError("Enter a valid email address.")
    return normalized


def validate_password(password: str) -> None:
    """Validate password byte length."""
    if not password:
        raise SecurityValidationError("Enter your password.")
    length = len(password.encode("utf-8"))
    if length < 8:
        raise SecurityValidationError("Password must be at least 8 characters.")
    if length > 72:
        raise SecurityValidationError(
            "Password is too long (maximum 72 bytes; fewer characters if you use emojis or special symbols)."
        )


def hash_password(plain: str) -> str:
    """Hash a password with a fresh bcrypt salt."""
    validate_password(plain)
    return bcrypt.hashpw(plain.encode("utf-8"), bcrypt.gensalt(rounds=12)).decode("utf-8")


def verify_password(plain: str, hashed: str) -> bool:
    """Verify a password using bcrypt."""
    plain_bytes = plain.encode("utf-8")
    if len(plain_bytes) > 72:
        raise SecurityValidationError(
            "Password is too long (maximum 72 bytes; fewer characters if you use emojis or special symbols)."
        )
    return bcrypt.checkpw(plain_bytes, hashed.encode("utf-8"))


def generate_session_token() -> str:
    """Generate a cryptographically secure raw session token."""
    return secrets.token_urlsafe(32)


def hash_token(token: str) -> str:
    """Hash a raw session token for database storage."""
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def dummy_verify() -> None:
    """Perform a dummy bcrypt verification for unknown accounts."""
    bcrypt.checkpw(b"dummy-password", DUMMY_PASSWORD_HASH)
