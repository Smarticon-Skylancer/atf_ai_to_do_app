"""Application settings loaded from environment, Streamlit secrets, or defaults."""

from __future__ import annotations

import os

import streamlit as st
from dotenv import load_dotenv

load_dotenv()


def _get_setting(name: str, default: str | int) -> str | int:
    """Read a setting using environment -> Streamlit secrets -> default priority."""
    env_value = os.getenv(name)
    if env_value is not None:
        return env_value
    try:
        secret_value = st.secrets.get(name)
        if secret_value is not None:
            return secret_value
    except Exception:
        pass
    return default


DATABASE_URL = str(_get_setting("DATABASE_URL", "sqlite:///user.db"))
if DATABASE_URL.startswith("postgres://"):
    DATABASE_URL = "postgresql://" + DATABASE_URL[len("postgres://") :]

SESSION_IDLE_MINUTES = int(_get_setting("SESSION_IDLE_MINUTES", 30))
SESSION_MAX_HOURS = int(_get_setting("SESSION_MAX_HOURS", 24))
MAX_FAILED_LOGINS = int(_get_setting("MAX_FAILED_LOGINS", 5))
CAPTCHA_AFTER_FAILS = int(_get_setting("CAPTCHA_AFTER_FAILS", 3))
LOCKOUT_MINUTES = int(_get_setting("LOCKOUT_MINUTES", 5))
COOKIE_NAME = "todo_session"
