"""Streamlit application entry point."""

from __future__ import annotations

import logging
import re
from urllib.parse import urlparse

import streamlit as st
from sqlalchemy.exc import OperationalError

from core.config import COOKIE_NAME, SESSION_MAX_HOURS
from core.cookie_state import (
    apply_pending_cookie_operation,
    queue_cookie_removal,
    queue_cookie_write,
)
from core.db import init_db
from services.auth_service import validate_session
from ui.account_page import render_account_page
from ui.auth_page import render_auth_page
from ui.components import inject_css
from ui.items_view import render_items_view
from ui.lists_page import render_lists_page
from streamlit.runtime.scriptrunner_utils.exceptions import RerunException, StopException


st.set_page_config(
    page_title="To-do",
    page_icon="✓",
    layout="centered",
)
inject_css()

logger = logging.getLogger("todo_app")


def _redact_database_details(message: str) -> str:
    """Remove connection URLs and password fields before logging DB errors."""
    redacted = re.sub(
        r"(?i)\b(?:postgres(?:ql)?|sqlite|mysql)://[^\s'\"<>]+",
        "<database URL>",
        message,
    )
    return re.sub(
        r"(?i)\b(password|passwd)\s*=\s*[^\s,;]+",
        r"\1=<redacted>",
        redacted,
    )


def set_cookie(raw_token: str) -> None:
    """Queue the persistent session cookie for the next app run."""
    queue_cookie_write(st.session_state, raw_token)


def remove_cookie(raw_token: str | None = None) -> None:
    """Queue removal of the persistent session cookie."""
    queue_cookie_removal(st.session_state)


def render_cookie_script(script: str) -> None:
    """Render a same-origin cookie update and browser reload."""
    st.html(script, unsafe_allow_javascript=True)


def lists_page() -> None:
    """Render the lists page."""
    selected = st.session_state.get("selected_list_id")
    if selected is not None:
        render_items_view(user.id, int(selected))
    else:
        render_lists_page(user.id)


def account_page() -> None:
    """Render the account page."""
    render_account_page(user, remove_cookie)


def login_page() -> None:
    """Render the logged-out login page."""
    if st.session_state.pop("session_expired", False):
        st.error("Your session expired. Please sign in again.")
    render_auth_page(set_cookie)


def main() -> None:
    """Restore authentication and render the route set for the current auth state."""
    init_db()
    cookie_data = st.context.cookies
    if apply_pending_cookie_operation(
        st.session_state,
        cookie_data,
        COOKIE_NAME,
        SESSION_MAX_HOURS * 60 * 60,
        bool(st.context.url and urlparse(st.context.url).scheme == "https"),
        render_cookie_script,
    ):
        st.stop()

    global user
    if "user" not in st.session_state:
        raw_token = cookie_data.get(COOKIE_NAME)
        if raw_token:
            user = validate_session(raw_token)
            if user:
                st.session_state["user"] = user
                st.session_state["raw_token"] = raw_token
            else:
                queue_cookie_removal(st.session_state)
                st.session_state["session_expired"] = True
                st.rerun()

    user = st.session_state.get("user")
    if not user:
        navigation = st.navigation(
            [
                st.Page(
                    login_page,
                    title="Log in",
                    icon=":material/login:",
                    url_path="",
                    default=True,
                )
            ],
            position="hidden",
        )
        navigation.run()
        st.stop()

    navigation = st.navigation(
        [
            st.Page(
                lists_page,
                title="Lists",
                icon=":material/checklist:",
                url_path="",
                default=True,
            ),
            st.Page(
                account_page,
                title="Account",
                icon=":material/person:",
                url_path="account",
            ),
        ],
        position="top",
    )
    navigation.run()


try:
    main()
except (StopException, RerunException):
    raise
except OperationalError as exc:
    logger.error(
        "Database unavailable during startup (%s): %s",
        type(exc).__name__,
        _redact_database_details(str(exc)),
    )
    st.error("The service is temporarily unavailable. Please try again in a moment.")
    st.stop()
except Exception as exc:
    logger.exception(
        "Unhandled application error",
        exc_info=(type(exc), exc, exc.__traceback__),
    )
    st.error("Something went wrong. Please refresh and try again.")
