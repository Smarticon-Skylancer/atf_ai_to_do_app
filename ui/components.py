"""Shared Streamlit styling and UI helpers."""

from __future__ import annotations

import html

import streamlit as st


def inject_css() -> None:
    """Inject the app's compact mobile-friendly CSS."""
    st.markdown(
        """
        <style>
        .block-container { max-width: 760px; padding-top: 1rem; padding-bottom: 3rem; }
        .stButton button { min-height: 44px; }
        .stButton button { width: 100%; white-space: normal; overflow-wrap: anywhere; }
        .stButton button { line-height: 1.15; }
        .stTextInput input { min-height: 44px; }
        [data-testid="stHorizontalBlock"] { gap: .5rem; }
        [data-testid="stColumn"] { min-width: 0; }
        [data-testid="stDialog"] { max-width: 680px; }
        div[data-testid="stVerticalBlock"] div[data-testid="stVerticalBlock"] {
            border-radius: 12px;
        }
        .todo-card {
            border: 1px solid rgba(128,128,128,.22);
            border-radius: 12px;
            padding: .8rem;
            margin-bottom: .55rem;
            background: var(--secondary-background-color);
        }
        .todo-muted { color: #6b7280; }
        .todo-done { text-decoration: line-through; color: #6b7280; }
        .todo-overdue { color: #dc2626; font-weight: 600; }
        </style>
        """,
        unsafe_allow_html=True,
    )


def escape_text(text: str) -> str:
    """Escape text before it is rendered as HTML."""
    return html.escape(str(text))


def show_error(message: str) -> None:
    """Display an error message."""
    st.error(message)


def show_success(message: str) -> None:
    """Display a success message."""
    st.success(message)
