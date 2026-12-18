"""Account information and logout UI."""

from __future__ import annotations

import streamlit as st

from services.auth_service import logout


def render_account_page(user, cookie_remover) -> None:
    """Render account information and logout action."""
    st.header("Account")
    st.write(f"Signed in as **{__import__('html').escape(user.email)}**")
    if st.button("Logout", type="primary", use_container_width=True):
        raw_token = st.session_state.get("raw_token")
        if raw_token:
            logout(raw_token)
        cookie_remover(raw_token)
        pending_removal = st.session_state.get("pending_cookie_removal")
        for key in list(st.session_state.keys()):
            del st.session_state[key]
        if pending_removal:
            st.session_state["pending_cookie_removal"] = True
        st.rerun()
