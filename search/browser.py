from __future__ import annotations

from pathlib import Path
from playwright.sync_api import sync_playwright, Page

PROFILE_DIR = Path(__file__).resolve().parent.parent / "browser_profile"

# Phrases that indicate a CAPTCHA / bot / login wall is blocking us.
BLOCK_MARKERS = [
    "are you a human", "verify you are human", "captcha", "press and hold",
    "unusual traffic", "robot", "sign in to continue", "log in to continue",
]


class BrowserSession:
    """Launches a single visible browser with a saved profile and shares one page."""

    def __init__(self) -> None:
        self._pw = None
        self._context = None
        self.page: Page | None = None

    def __enter__(self) -> "BrowserSession":
        self._pw = sync_playwright().start()
        PROFILE_DIR.mkdir(exist_ok=True)
        opts = dict(
            user_data_dir=str(PROFILE_DIR),
            headless=False,
            viewport={"width": 1366, "height": 900},
            locale="en-IN",
        )
        # Prefer the real installed Chrome: some sites (e.g. MakeMyTrip) serve a
        # blank anti-bot stub to Playwright's bundled Chromium but render fully
        # in real Chrome. Fall back to bundled Chromium if Chrome isn't present.
        try:
            self._context = self._pw.chromium.launch_persistent_context(channel="chrome", **opts)
        except Exception:
            self._context = self._pw.chromium.launch_persistent_context(**opts)
        self.page = self._context.pages[0] if self._context.pages else self._context.new_page()
        return self

    def is_blocked(self) -> bool:
        """True if the current page looks like a CAPTCHA / login wall."""
        if self.page is None:
            return False
        try:
            body = (self.page.inner_text("body", timeout=2000) or "").lower()
        except Exception:
            return False
        return any(marker in body for marker in BLOCK_MARKERS)

    def __exit__(self, *exc) -> None:
        try:
            if self._context:
                self._context.close()
        finally:
            if self._pw:
                self._pw.stop()
