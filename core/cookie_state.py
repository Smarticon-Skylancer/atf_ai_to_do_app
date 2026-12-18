"""Deferred operations for the browser session cookie."""

from __future__ import annotations

import json
from typing import Any, Callable, MutableMapping


PENDING_COOKIE_TOKEN = "pending_cookie_token"
PENDING_COOKIE_REMOVAL = "pending_cookie_removal"


def queue_cookie_write(state: MutableMapping[str, Any], token: str) -> None:
    """Queue a token cookie write for the next app run."""
    state[PENDING_COOKIE_TOKEN] = token
    state.pop(PENDING_COOKIE_REMOVAL, None)


def queue_cookie_removal(state: MutableMapping[str, Any]) -> None:
    """Queue removal of the session cookie."""
    state[PENDING_COOKIE_REMOVAL] = True
    state.pop(PENDING_COOKIE_TOKEN, None)


def apply_pending_cookie_operation(
    state: MutableMapping[str, Any],
    cookie_data: Any,
    cookie_name: str,
    max_age: int,
    secure: bool,
    render_script: Callable[[str], None],
) -> bool:
    """Render a deferred cookie operation only when request cookie data is ready."""
    if cookie_data is None:
        return False

    if PENDING_COOKIE_REMOVAL in state:
        cookie = f"{cookie_name}=; Path=/; Max-Age=0; Expires=Thu, 01 Jan 1970 00:00:00 GMT; SameSite=Lax"
    else:
        token = state.get(PENDING_COOKIE_TOKEN)
        if token is None:
            return False
        cookie = f"{cookie_name}={token}; Path=/; Max-Age={max_age}; SameSite=Lax"

    if secure:
        cookie += "; Secure"
    script = (
        "<script>"
        f"document.cookie = {json.dumps(cookie)};"
        "window.location.reload();"
        "</script>"
    )
    render_script(script)

    state.pop(PENDING_COOKIE_REMOVAL, None)
    state.pop(PENDING_COOKIE_TOKEN, None)
    return True
