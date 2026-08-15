"""Shared Playwright browser session with anti-bot techniques for all agents."""
import random
import re
import threading
import time

from playwright.sync_api import sync_playwright

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
)

# Anti-bot: mask automation fingerprints injected before any page script runs
STEALTH_JS = """
Object.defineProperty(navigator, 'webdriver', { get: () => undefined });
Object.defineProperty(navigator, 'languages', { get: () => ['en-IN', 'en-US', 'en'] });
Object.defineProperty(navigator, 'plugins', { get: () => [1, 2, 3, 4, 5] });
Object.defineProperty(navigator, 'maxTouchPoints', { get: () => 0 });
window.chrome = { runtime: {}, loadTimes: () => ({}), csi: () => ({}) };
"""

# Limit concurrent Chromium launches (memory / anti-bot friendly)
BROWSER_LIMIT = threading.Semaphore(3)


class BrowserSession:
    """One headless Chromium session, reused by a single agent per trip."""

    def __init__(self, headless=True):
        self.pw = sync_playwright().start()
        self.browser = self.pw.chromium.launch(
            headless=headless,
            args=[
                "--disable-blink-features=AutomationControlled",
                "--no-sandbox",
                "--disable-dev-shm-usage",
            ],
        )
        self.context = self.browser.new_context(
            user_agent=USER_AGENT,
            locale="en-IN",
            ignore_https_errors=True,
            viewport={"width": 1366, "height": 900},
        )
        self.context.add_init_script(STEALTH_JS)
        self.page = self.context.new_page()
        self.page.set_default_timeout(20000)

    # ---- human-like behaviour helpers ----
    def delay(self, lo=0.5, hi=1.6):
        time.sleep(random.uniform(lo, hi))

    def goto(self, url, timeout=45000, retries=2, wait="domcontentloaded"):
        last = None
        for _ in range(retries + 1):
            try:
                self.page.goto(url, timeout=timeout, wait_until=wait)
                self.delay()
                return True
            except Exception as e:
                last = e
                self.delay(1.5, 3.0)
        return False

    def scroll_to_load(self, max_scrolls=4):
        try:
            for _ in range(max_scrolls):
                self.page.mouse.wheel(0, 900)
                self.delay(0.4, 0.9)
        except Exception:
            pass

    def body(self):
        try:
            return self.page.inner_text("body")
        except Exception:
            return ""

    def blocked(self, *keywords):
        low = self.body().lower()
        return any(k in low for k in keywords)

    def autocomplete_select(self, field_locator, text, suggestion_text):
        """Fill an autocomplete input and click the matching suggestion."""
        try:
            field_locator.click(timeout=6000)
            self.delay(0.3, 0.8)
            field_locator.fill(text)
            self.delay(1.2, 2.0)
            for sel in ["li", "div[class*='sug']", "[role='option']", ".ui-menu-item", ".pac-item"]:
                try:
                    loc = self.page.locator(sel, has_text=suggestion_text)
                    loc.first.click(timeout=3000)
                    self.delay(0.4, 1.0)
                    return True
                except Exception:
                    continue
            return False
        except Exception:
            return False

    def close(self):
        try:
            self.context.close()
        except Exception:
            pass
        try:
            self.browser.close()
        except Exception:
            pass
        try:
            self.pw.stop()
        except Exception:
            pass


def cleanup_times(text):
    """'08 h55 m' -> '8h 55m'"""
    if not text:
        return text
    m = re.match(r"\s*(\d+)\s*h\s*(\d*)\s*m?\s*", text)
    if m:
        h, mm = m.group(1), m.group(2)
        return f"{int(h)}h {int(mm)}m" if mm else f"{int(h)}h"
    m = re.match(r"\s*(\d+)\s*m\s*", text)
    if m:
        return f"{int(m.group(1))}m"
    return text.strip()
