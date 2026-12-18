"""Cookie controller readiness and deferred-write regression tests."""

from core.cookie_state import (
    PENDING_COOKIE_TOKEN,
    apply_pending_cookie_operation,
    queue_cookie_write,
)


class NotReadyController:
    """Controller stand-in before the browser component has reported."""

    cookies = None


def test_cookie_write_is_deferred_until_controller_is_ready():
    state = {}
    queue_cookie_write(state, "raw-random-token")
    rendered = []

    applied = apply_pending_cookie_operation(
        state,
        NotReadyController.cookies,
        "todo_session",
        max_age=86_400,
        secure=False,
        render_script=rendered.append,
    )

    assert applied is False
    assert state[PENDING_COOKIE_TOKEN] == "raw-random-token"
    assert rendered == []
