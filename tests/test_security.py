"""Security helper tests."""

from core.security import (
    SecurityValidationError,
    generate_session_token,
    hash_password,
    hash_token,
    normalize_email,
    validate_password,
    verify_password,
)
import pytest


def test_password_hash_and_verify():
    hashed = hash_password("StrongPass123")
    assert hashed != "StrongPass123"
    assert verify_password("StrongPass123", hashed)
    assert not verify_password("WrongPass123", hashed)


def test_password_length_rules():
    validate_password("12345678")
    with pytest.raises(SecurityValidationError):
        validate_password("123")
    with pytest.raises(SecurityValidationError):
        validate_password("x" * 73)


def test_password_validation_messages():
    with pytest.raises(SecurityValidationError, match="Password must be at least 8 characters"):
        validate_password("short")
    with pytest.raises(SecurityValidationError, match="maximum 72 bytes"):
        validate_password("x" * 73)


def test_email_normalization():
    assert normalize_email("  Test@Example.COM ") == "test@example.com"


def test_session_token_is_hash_only():
    token = generate_session_token()
    assert len(token) >= 32
    assert hash_token(token) == hash_token(token)
    assert hash_token(token) != token
