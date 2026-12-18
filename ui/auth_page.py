"""Login and signup UI."""

from __future__ import annotations

import hashlib
import secrets

import streamlit as st
from captcha.image import ImageCaptcha

from core.config import CAPTCHA_AFTER_FAILS
from core.security import SecurityValidationError
from core.db import db_session
from core.models import LoginAttempt
from services.auth_service import (
    AccountLockedError,
    AuthError,
    CaptchaRequiredError,
    DuplicateEmailError,
    InvalidCredentialsError,
    login,
    signup,
)


def friendly_auth_error(exc: Exception) -> str:
    """Map an expected authentication or validation exception to a user message."""
    return str(exc) or "Unable to complete that request."


EXPECTED_AUTH_ERRORS = (
    SecurityValidationError,
    AuthError,
    DuplicateEmailError,
    InvalidCredentialsError,
    CaptchaRequiredError,
    AccountLockedError,
    ValueError,
)


def _captcha_required(email: str) -> bool:
    normalized = email.strip().lower()
    if not normalized:
        return False
    with db_session() as db:
        attempt = db.query(LoginAttempt).filter(LoginAttempt.identifier == normalized).first()
        return bool(attempt and attempt.failed_count >= CAPTCHA_AFTER_FAILS)


def _make_captcha() -> str:
    answer = "".join(secrets.choice("ABCDEFGHJKLMNPQRSTUVWXYZ23456789") for _ in range(5))
    st.session_state["captcha_answer_hash"] = hashlib.sha256(answer.lower().encode()).hexdigest()
    image = ImageCaptcha(width=240, height=90).generate(answer)
    st.session_state["captcha_image"] = image.getvalue()
    return answer


def _captcha_widget() -> str:
    if "captcha_image" not in st.session_state:
        _make_captcha()
    st.image(st.session_state["captcha_image"], width=240)
    if st.form_submit_button("New image", use_container_width=True):
        _make_captcha()
        st.rerun()
    return st.text_input("Captcha answer", key="captcha_answer", max_chars=5)


def render_auth_page(cookie_setter) -> None:
    """Render login and signup forms."""
    st.title("To-do", text_alignment="center")
    st.caption("Your lists, securely in one place.", text_alignment="center")
    login_tab, signup_tab = st.tabs(["Log in", "Sign up"])

    with login_tab:
        with st.form("login-form"):
            email = st.text_input("Email")
            password = st.text_input("Password", type="password")
            captcha_answer = None
            if _captcha_required(email):
                captcha_answer = _captcha_widget()
            submitted = st.form_submit_button("Log in", use_container_width=True)

        if submitted:
            try:
                if captcha_answer is not None:
                    supplied_hash = hashlib.sha256(captcha_answer.strip().lower().encode()).hexdigest()
                    if supplied_hash != st.session_state.get("captcha_answer_hash"):
                        st.error("Incorrect captcha answer.")
                        _make_captcha()
                        st.rerun()
                result = login(email, password, captcha_answer=captcha_answer)
                st.session_state["user"] = result.user
                st.session_state["raw_token"] = result.raw_token
                cookie_setter(result.raw_token)
                st.rerun()
            except EXPECTED_AUTH_ERRORS as exc:
                st.error(friendly_auth_error(exc))
                if _captcha_required(email):
                    _make_captcha()
                    st.rerun()

    with signup_tab:
        with st.form("signup-form"):
            email = st.text_input("Email", key="signup_email")
            password = st.text_input("Password", type="password", key="signup_password")
            confirm = st.text_input("Confirm password", type="password", key="signup_confirm")
            submitted = st.form_submit_button("Create account", use_container_width=True)
        if submitted:
            try:
                result = signup(email, password, confirm)
                st.session_state["user"] = result.user
                st.session_state["raw_token"] = result.raw_token
                cookie_setter(result.raw_token)
                st.rerun()
            except EXPECTED_AUTH_ERRORS as exc:
                st.error(friendly_auth_error(exc))
