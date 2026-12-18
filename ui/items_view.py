"""Items view for a selected owned list."""

from __future__ import annotations

from datetime import date
import html

import streamlit as st

from services.item_service import (
    NotFoundError,
    add_item,
    clear_completed,
    delete_item,
    edit_item,
    get_items,
    set_done,
)
from services.list_service import get_lists_with_counts


@st.dialog("Edit item", width="small")
def edit_item_dialog(user_id: int, item) -> None:
    """Edit an owned item."""
    text = st.text_input("Item text", value=item.text, max_chars=500, key=f"edit_text_{item.id}")
    due = st.date_input("Due date", value=item.due_date, key=f"edit_due_{item.id}")
    if st.button("Save", use_container_width=True):
        try:
            edit_item(user_id, item.id, text, due)
            st.toast("Item updated")
            st.rerun()
        except (ValueError, NotFoundError) as exc:
            st.error(str(exc))


@st.dialog("Clear completed", width="small")
def clear_dialog(user_id: int, list_id: int) -> None:
    """Confirm clearing completed items."""
    st.write("Remove all completed items from this list?")
    if st.button("Clear completed", type="primary", use_container_width=True):
        clear_completed(user_id, list_id)
        st.toast("Completed items cleared")
        st.rerun()


@st.dialog("Delete item", width="small")
def delete_item_dialog(user_id: int, item) -> None:
    """Confirm item deletion."""
    st.write(f'Delete "{item.text}"?')
    if st.button("Delete", type="primary", use_container_width=True):
        try:
            delete_item(user_id, item.id)
            st.toast("Item deleted")
            st.rerun()
        except NotFoundError as exc:
            st.error(str(exc))


def render_items_view(user_id: int, list_id: int) -> None:
    """Render items for an owned list."""
    owned = [entry for entry in get_lists_with_counts(user_id) if entry.id == list_id]
    if not owned:
        st.session_state.pop("selected_list_id", None)
        st.error("The requested list was not found.")
        st.rerun()
    current = owned[0]

    if st.button("← Back to lists", use_container_width=True, key="back_to_lists"):
        st.session_state.pop("selected_list_id", None)
        st.rerun()
    st.header(html.escape(current.name))
    st.caption(f"{current.open_count} open")

    with st.form("add-item"):
        text = st.text_input("Add an item", max_chars=500)
        due = st.date_input("Due date", value=None)
        submitted = st.form_submit_button("Add", use_container_width=True)
    if submitted:
        try:
            add_item(user_id, list_id, text, due)
            st.toast("Item added")
            st.rerun()
        except (ValueError, NotFoundError) as exc:
            st.error(str(exc))

    control_col, clear_col = st.columns([3, 1])
    with control_col:
        filter_value = st.segmented_control("Filter", ["All", "Open", "Done"], default="All")
    with clear_col:
        if st.button("Clear", use_container_width=True):
            clear_dialog(user_id, list_id)

    items = get_items(user_id, list_id)
    if filter_value == "Open":
        items = [item for item in items if not item.done]
    elif filter_value == "Done":
        items = [item for item in items if item.done]
    if not items:
        st.info("No items match this view.")
        return

    today = date.today()
    for item in items:
        st.markdown('<div class="todo-card">', unsafe_allow_html=True)
        checked = st.checkbox(
            "Check this Box if item have been Completed",
            value=item.done,
            key=f"item_done_{item.id}",
            label_visibility="visible",
        )
        if checked != item.done:
            set_done(user_id, item.id, checked)
            st.rerun()
        text_class = "todo-done" if item.done else ""
        overdue = item.due_date is not None and item.due_date < today and not item.done
        due_text = ""
        if item.due_date:
            due_class = "todo-overdue" if overdue else ""
            due_text = f' · <span class="{due_class}">Due {html.escape(item.due_date.isoformat())}</span>'
        st.markdown(
            f'<div class="{text_class}">{html.escape(item.text)}{due_text}</div>',
            unsafe_allow_html=True,
        )
        edit_col, delete_col = st.columns(2)
        with edit_col:
            if st.button("Edit", key=f"item_edit_{item.id}", use_container_width=True):
                edit_item_dialog(user_id, item)
        with delete_col:
            if st.button("Delete", key=f"item_delete_{item.id}", use_container_width=True):
                delete_item_dialog(user_id, item)
        st.markdown("</div>", unsafe_allow_html=True)
