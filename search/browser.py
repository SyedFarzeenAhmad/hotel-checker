from __future__ import annotations

import time
from pathlib import Path
from playwright.sync_api import sync_playwright, Page

PROFILE_DIR = Path(__file__).resolve().parent.parent / "browser_profile"
CDP_URL = "http://localhost:9222"

# Phrases that indicate a CAPTCHA / bot / login wall is blocking us.
BLOCK_MARKERS = [
    "are you a human", "verify you are human", "captcha", "press and hold",
    "unusual traffic", "robot", "sign in to continue", "log in to continue",
]

# Chrome switches that hide automation (used only in the self-launch fallback).
STEALTH_ARGS = ["--disable-blink-features=AutomationControlled"]
STEALTH_IGNORE = ["--enable-automation"]
STEALTH_INIT = "Object.defineProperty(navigator, 'webdriver', {get: () => undefined});"


class BrowserSession:
    """Drives a single visible Chrome and shares one page.

    Preferred mode: attach over CDP to a real Chrome that `run_hotel_checker.bat`
    launched (`--remote-debugging-port=9222`). A user-launched Chrome carries no
    automation fingerprints, so anti-bot sites (e.g. MakeMyTrip) treat it as a
    genuine browser. If no such Chrome is found, fall back to self-launching a
    Chrome with de-automation flags (works for Booking; flakier for MMT).
    """

    def __init__(self) -> None:
        self._pw = None
        self._context = None          # set only in self-launch mode
        self._browser = None          # set only in CDP mode
        self.connected_to_real_chrome = False
        self.page: Page | None = None

    def __enter__(self) -> "BrowserSession":
        self._pw = sync_playwright().start()
        browser = self._try_connect_cdp()
        if browser is not None:
            self.connected_to_real_chrome = True
            self._browser = browser
            ctx = browser.contexts[0] if browser.contexts else browser.new_context()
            self.page = ctx.pages[0] if ctx.pages else ctx.new_page()
        else:
            self._launch_fallback()
        return self

    def _try_connect_cdp(self, attempts: int = 5):
        for _ in range(attempts):
            try:
                return self._pw.chromium.connect_over_cdp(CDP_URL, timeout=2000)
            except Exception:
                time.sleep(1)
        return None

    def _launch_fallback(self) -> None:
        PROFILE_DIR.mkdir(exist_ok=True)
        opts = dict(
            user_data_dir=str(PROFILE_DIR),
            headless=False,
            viewport={"width": 1366, "height": 900},
            locale="en-IN",
            args=STEALTH_ARGS,
            ignore_default_args=STEALTH_IGNORE,
        )
        try:
            self._context = self._pw.chromium.launch_persistent_context(channel="chrome", **opts)
        except Exception:
            self._context = self._pw.chromium.launch_persistent_context(**opts)
        self._context.add_init_script(STEALTH_INIT)
        self.page = self._context.pages[0] if self._context.pages else self._context.new_page()

    def goto_rendered(self, url: str, ready_selector: str, retries: int = 4,
                      timeout: int = 30000) -> bool:
        """Navigate to `url`, retrying past anti-bot stub pages.

        Some sites randomly return a tiny stub instead of the real SPA. We detect
        that (the `ready_selector` never appears) and reload up to `retries`
        times. Returns True once the real page renders.
        """
        for _ in range(retries):
            try:
                self.page.goto(url, wait_until="domcontentloaded", timeout=timeout)
                self.page.wait_for_selector(ready_selector, timeout=timeout)
                return True
            except Exception:
                time.sleep(2)
        try:
            return self.page.locator(ready_selector).count() > 0
        except Exception:
            return False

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
            # In CDP mode we leave the user's Chrome open (just disconnect).
            # In self-launch mode we own the browser, so close it.
            if self._context is not None:
                self._context.close()
        finally:
            if self._pw:
                self._pw.stop()
