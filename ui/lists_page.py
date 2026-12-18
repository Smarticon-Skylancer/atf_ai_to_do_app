"""Owned lists overview UI."""

from __future__ import annotations

import streamlit as st

from services.list_service import (
    NotFoundError,
    create_list,
    delete_list,
    get_lists_with_counts,
    rename_list,
)


@st.dialog("Rename list", width="small")
def rename_dialog(user_id: int, list_id: int, current_name: str) -> None:
    """Rename an owned list."""
    name = st.text_input("List name", value=current_name, max_chars=100, key=f"rename_{list_id}")
    if st.button("Save", use_container_width=True):
        try:
            rename_list(user_id, list_id, name)
            st.toast("List renamed")
            st.rerun()
        except (ValueError, NotFoundError) as exc:
            st.error(str(exc))


@st.dialog("Delete list", width="small")
def delete_dialog(user_id: int, list_id: int, list_name: str) -> None:
    """Require explicit confirmation before deleting a list."""
    st.write(f'Delete "{list_name}" and all of its items?')
    if st.button("Delete permanently", type="primary", use_container_width=True):
        try:
            delete_list(user_id, list_id)
            st.session_state.pop("selected_list_id", None)
            st.toast("List deleted")
            st.rerun()
        except NotFoundError as exc:
            st.error(str(exc))


def render_lists_page(user_id: int) -> None:
    """Render the user's lists."""
    st.header("Lists")
    with st.form("create-list"):
        name = st.text_input("Create a list", max_chars=100, placeholder="e.g. Groceries")
        submitted = st.form_submit_button("Create", use_container_width=True)
    if submitted:
        try:
            create_list(user_id, name)
            st.toast("List created")
            st.rerun()
        except ValueError as exc:
            st.error(str(exc))

    lists = get_lists_with_counts(user_id)
    if not lists:
        st.info("Create your first list to start adding tasks.")
        return

    for item in lists:
        st.markdown(
            f'<div class="todo-card"><strong>{__import__("html").escape(item.name)}</strong>'
            f'<br><span class="todo-muted">{item.open_count} open · {item.total_count} total</span></div>',
            unsafe_allow_html=True,
        )
        open_col, rename_col, delete_col = st.columns(3)
        with open_col:
            if st.button("Open", key=f"open_{item.id}", use_container_width=True):
                st.session_state["selected_list_id"] = item.id
                st.rerun()
        with rename_col:
            if st.button("Rename", key=f"rename_btn_{item.id}", use_container_width=True):
                rename_dialog(user_id, item.id, item.name)
        with delete_col:
            if st.button("Delete", key=f"delete_btn_{item.id}", use_container_width=True):
                delete_dialog(user_id, item.id, item.name)
