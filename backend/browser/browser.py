"""Sync Playwright Chromium wrapper with cookie banner handling and DOM simplification."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from bs4 import BeautifulSoup
from playwright.sync_api import Browser, BrowserContext, Page, Playwright, sync_playwright

from backend.safety.safety import SafetyGuard


COOKIE_BUTTON_SELECTORS = [
    "#onetrust-accept-btn-handler",
    "button[id*='accept']",
    "button[aria-label*='Accept']",
    "button:has-text('Accept all')",
    "button:has-text('Accept All')",
    "button:has-text('I agree')",
    "button:has-text('Agree')",
    "button:has-text('Allow all')",
    "button:has-text('Got it')",
    "button:has-text('Accept cookies')",
]


def simplify_html_to_text(html: str, max_chars: int = 3000) -> str:
    """Extract clean readable main text from raw HTML, truncated to ``max_chars``."""
    if not html:
        return ""
    soup = BeautifulSoup(html, "html.parser")
    for tag in soup(["script", "style", "noscript", "svg", "iframe", "header", "footer", "nav"]):
        tag.decompose()

    text = soup.get_text(separator="\n")
    lines = [re.sub(r"\s+", " ", line).strip() for line in text.splitlines()]
    non_empty = [line for line in lines if line]
    cleaned = "\n".join(non_empty)

    if len(cleaned) > max_chars:
        return cleaned[:max_chars].rstrip() + "\n...[truncated]"
    return cleaned


@dataclass
class InteractiveElement:
    """Represents a numbered interactive DOM element on the current page."""

    id: int
    tag: str
    role: str
    text: str
    input_type: str = ""
    placeholder: str = ""
    href: str = ""

    def format_line(self) -> str:
        parts = [f"[{self.id}] <{self.tag}>"]
        if self.input_type:
            parts.append(f"type={self.input_type}")
        if self.text:
            parts.append(f'"{self.text[:60]}"')
        elif self.placeholder:
            parts.append(f'placeholder="{self.placeholder[:40]}"')
        if self.href:
            parts.append(f"-> {self.href[:60]}")
        return " ".join(parts)


@dataclass
class PageObservation:
    """Structured observation returned to the agent on each step."""

    url: str
    title: str
    text: str
    elements: List[InteractiveElement] = field(default_factory=list)
    filtered_injections: int = 0

    def get_element(self, element_id: int) -> Optional[InteractiveElement]:
        for el in self.elements:
            if el.id == element_id:
                return el
        return None

    def format_elements(self) -> str:
        if not self.elements:
            return "(no interactive elements detected)"
        return "\n".join(el.format_line() for el in self.elements)


class BrowserController:
    """Manages a sync Playwright Chromium instance for WebAgent."""

    def __init__(
        self,
        headless: bool = True,
        step_timeout: int = 30,
        max_page_chars: int = 3000,
        use_element_list: bool = True,
        viewport_width: int = 1280,
        viewport_height: int = 800,
        user_agent: Optional[str] = None,
        safety: Optional[SafetyGuard] = None,
    ) -> None:
        self.headless = headless
        self.step_timeout_ms = step_timeout * 1000
        self.max_page_chars = max_page_chars
        self.use_element_list = use_element_list
        self.viewport = {"width": viewport_width, "height": viewport_height}
        self.user_agent = user_agent
        self.safety = safety or SafetyGuard()

        self._playwright: Optional[Playwright] = None
        self._browser: Optional[Browser] = None
        self._context: Optional[BrowserContext] = None
        self._page: Optional[Page] = None
        self._text_offset: int = 0
        self._last_url: str = ""

    def __enter__(self) -> "BrowserController":
        self.start()
        return self

    def __exit__(self, exc_type: Any, exc_val: Any, exc_tb: Any) -> None:
        self.close()

    def start(self) -> None:
        """Launch Chromium and create a browser context + page."""
        if self._page is not None:
            return
        self._playwright = sync_playwright().start()
        self._browser = self._playwright.chromium.launch(headless=self.headless)
        ctx_kwargs: Dict[str, Any] = {"viewport": self.viewport}
        if self.user_agent:
            ctx_kwargs["user_agent"] = self.user_agent
        self._context = self._browser.new_context(**ctx_kwargs)
        self._page = self._context.new_page()
        self._page.set_default_timeout(self.step_timeout_ms)

    def close(self) -> None:
        """Tear down Playwright resources cleanly."""
        if self._context:
            self._context.close()
            self._context = None
        if self._browser:
            self._browser.close()
            self._browser = None
        if self._playwright:
            self._playwright.stop()
            self._playwright = None
        self._page = None

    @property
    def page(self) -> Page:
        if self._page is None:
            self.start()
        assert self._page is not None
        return self._page

    def dismiss_cookie_banners(self) -> bool:
        """Best-effort click on common cookie consent buttons."""
        for selector in COOKIE_BUTTON_SELECTORS:
            try:
                loc = self.page.locator(selector).first
                if loc.is_visible(timeout=400):
                    loc.click(timeout=1500)
                    return True
            except Exception:
                continue
        return False

    def open_url(self, url: str) -> str:
        """Navigate to a URL after safety validation."""
        ok, reason = self.safety.check_url(url)
        if not ok:
            return f"BLOCKED: {reason}"
        self.page.goto(url, wait_until="domcontentloaded", timeout=self.step_timeout_ms)
        self.page.wait_for_timeout(800)
        self.dismiss_cookie_banners()
        return f"Opened {self.page.url}"

    def click(self, element_id: int) -> str:
        """Click an element by its assigned ``data-webagent-id``."""
        locator = self.page.locator(f'[data-webagent-id="{element_id}"]').first
        locator.click(timeout=self.step_timeout_ms)
        self.page.wait_for_timeout(800)
        self.dismiss_cookie_banners()
        return f"Clicked element [{element_id}] (current URL: {self.page.url})"

    def type_text(self, element_id: int, text: str, press_enter: bool = True) -> str:
        """Fill text into an input/textarea element and optionally press Enter."""
        locator = self.page.locator(f'[data-webagent-id="{element_id}"]').first
        locator.click(timeout=self.step_timeout_ms)
        locator.fill(text, timeout=self.step_timeout_ms)
        if press_enter:
            locator.press("Enter", timeout=self.step_timeout_ms)
            self.page.wait_for_timeout(1000)
        return f"Typed into element [{element_id}] (press_enter={press_enter})"

    def scroll(self, direction: str = "down") -> str:
        """Scroll the viewport up or down and advance the text observation window."""
        is_up = direction.lower() == "up"
        delta = -650 if is_up else 650
        self.page.mouse.wheel(0, delta)
        self.page.wait_for_timeout(500)
        if is_up:
            self._text_offset = max(0, self._text_offset - 2000)
        else:
            self._text_offset += 2000
        return f"Scrolled {direction} (text offset={self._text_offset})"

    def go_back(self) -> str:
        """Navigate back in browser history."""
        self.page.go_back(wait_until="domcontentloaded", timeout=self.step_timeout_ms)
        self.page.wait_for_timeout(500)
        return f"Went back to {self.page.url}"

    def _extract_interactive_elements(self, limit: int = 30) -> List[InteractiveElement]:
        """Tag visible interactive DOM elements with ``data-webagent-id`` and return metadata."""
        script = """
        (limit) => {
            const selectors = 'a[href], button, input, textarea, select, [role="button"], [role="link"]';
            const nodes = Array.from(document.querySelectorAll(selectors));
            const results = [];
            let idx = 1;
            for (const el of nodes) {
                if (results.length >= limit) break;
                const rect = el.getBoundingClientRect();
                const style = window.getComputedStyle(el);
                if (rect.width <= 0 || rect.height <= 0 || style.visibility === 'hidden' || style.display === 'none') {
                    continue;
                }
                el.setAttribute('data-webagent-id', String(idx));
                const text = (el.innerText || el.value || el.getAttribute('aria-label') || '').trim().replace(/\\s+/g, ' ');
                results.push({
                    id: idx,
                    tag: el.tagName.toLowerCase(),
                    role: el.getAttribute('role') || '',
                    text: text.slice(0, 80),
                    input_type: el.getAttribute('type') || '',
                    placeholder: (el.getAttribute('placeholder') || '').slice(0, 50),
                    href: (el.getAttribute('href') || '').slice(0, 80),
                });
                idx++;
            }
            return results;
        }
        """
        raw_items = self.page.evaluate(script, limit)
        return [InteractiveElement(**item) for item in raw_items]

    def observe(self) -> PageObservation:
        """Capture current URL, title, sanitized page text, and numbered interactive elements."""
        url = self.page.url
        if not url or url == "about:blank":
            return PageObservation(
                url="about:blank",
                title="New Tab",
                text="Browser is on a blank page. Use search_web or open_url to begin.",
                elements=[],
            )

        title = self.page.title()
        html = self.page.content()
        if url != self._last_url:
            self._text_offset = 0
            self._last_url = url

        full_text = simplify_html_to_text(html, max_chars=24000)
        if self._text_offset >= len(full_text):
            self._text_offset = max(0, len(full_text) - self.max_page_chars)
        window = full_text[self._text_offset : self._text_offset + self.max_page_chars]
        if self._text_offset + self.max_page_chars < len(full_text):
            window = window.rstrip() + "\n...[more below; scroll down if needed]"
        sanitized_text, filtered_count = self.safety.sanitize_page_text(window)

        elements: List[InteractiveElement] = []
        if self.use_element_list:
            try:
                elements = self._extract_interactive_elements()
            except Exception:
                elements = []

        return PageObservation(
            url=url,
            title=title,
            text=sanitized_text,
            elements=elements,
            filtered_injections=filtered_count,
        )
