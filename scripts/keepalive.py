"""Best-effort headless wake-up visit for a deployed app."""

from __future__ import annotations

import os

from playwright.sync_api import sync_playwright


def keepalive() -> None:
    """Open APP_URL and dismiss the official sleep-page action if present."""
    app_url = os.getenv("APP_URL")
    if not app_url:
        raise RuntimeError("APP_URL is required.")

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        page = browser.new_page()
        try:
            page.goto(app_url, wait_until="networkidle", timeout=60_000)
            for label in ("Yes, get this app back up", "wake up"):
                button = page.get_by_role("button", name=label, exact=False)
                if button.count():
                    button.first.click(timeout=15_000)
                    page.wait_for_timeout(15_000)
                    break
        finally:
            browser.close()


if __name__ == "__main__":
    keepalive()
