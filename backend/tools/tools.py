"""Agent tools, DuckDuckGo search, and URL shortcuts (YouTube, Google Maps, Wikipedia)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable, Dict, List, Optional
from urllib.parse import quote_plus

try:
    from ddgs import DDGS
except ImportError:
    from duckduckgo_search import DDGS

from backend.browser.browser import BrowserController, PageObservation
from backend.safety.safety import SafetyGuard


URL_SHORTCUT_PATTERNS: Dict[str, str] = {
    "youtube": "https://www.youtube.com/results?search_query={query}",
    "maps": "https://www.google.com/maps/search/{query}",
    "wikipedia": "https://en.wikipedia.org/w/index.php?search={query}",
}


def build_shortcut_url(site: str, query: str) -> Optional[str]:
    """Build a direct search URL for supported sites (youtube, maps, wikipedia)."""
    template = URL_SHORTCUT_PATTERNS.get(site.strip().lower())
    if not template:
        return None
    return template.format(query=quote_plus(query.strip()))


def search_duckduckgo(query: str, max_results: int = 5) -> List[Dict[str, str]]:
    """Run a keyless DuckDuckGo search and return title, href, and snippet."""
    results: List[Dict[str, str]] = []
    with DDGS() as ddgs:
        for item in ddgs.text(query, region="wt-wt", safesearch="moderate", max_results=max_results):
            results.append(
                {
                    "title": item.get("title", ""),
                    "url": item.get("href", ""),
                    "snippet": item.get("body", ""),
                }
            )
    return results


@dataclass
class ToolResult:
    """Result returned after executing a single agent tool."""

    success: bool
    output: str
    is_done: bool = False
    final_answer: str = ""
    sources: List[str] | None = None
    blocked_by_safety: bool = False


class ToolDispatcher:
    """Validates and dispatches structured JSON tool calls."""

    VALID_TOOLS = {
        "open_url",
        "search_web",
        "click",
        "type",
        "scroll",
        "read_page",
        "go_back",
        "ask_user",
        "done",
    }

    def __init__(
        self,
        browser: BrowserController,
        safety: SafetyGuard,
        use_url_shortcuts: bool = True,
        ask_user_callback: Optional[Callable[[str], str]] = None,
    ) -> None:
        self.browser = browser
        self.safety = safety
        self.use_url_shortcuts = use_url_shortcuts
        self.ask_user_callback = ask_user_callback

    def dispatch(
        self,
        action: Dict[str, Any],
        observation: Optional[PageObservation] = None,
    ) -> ToolResult:
        """Execute a single parsed JSON action dictionary."""
        tool_name = str(action.get("tool", "")).strip()
        args = action.get("args") or {}
        if not isinstance(args, dict):
            return ToolResult(success=False, output="Invalid 'args': must be a JSON object.")

        if tool_name not in self.VALID_TOOLS:
            return ToolResult(success=False, output=f"Unknown tool '{tool_name}'.")

        try:
            if tool_name == "open_url":
                return self._handle_open_url(args)
            if tool_name == "search_web":
                return self._handle_search_web(args)
            if tool_name == "click":
                return self._handle_click(args, observation)
            if tool_name == "type":
                return self._handle_type(args, observation)
            if tool_name == "scroll":
                direction = str(args.get("direction", "down"))
                return ToolResult(success=True, output=self.browser.scroll(direction))
            if tool_name == "read_page":
                obs = self.browser.observe()
                return ToolResult(success=True, output=f"Re-read page: {obs.url} ({len(obs.text)} chars)")
            if tool_name == "go_back":
                return ToolResult(success=True, output=self.browser.go_back())
            if tool_name == "ask_user":
                return self._handle_ask_user(args)
            if tool_name == "done":
                return self._handle_done(args)
        except Exception as exc:
            return ToolResult(success=False, output=f"Tool '{tool_name}' failed: {exc}")

        return ToolResult(success=False, output=f"Unhandled tool '{tool_name}'.")

    def _handle_open_url(self, args: Dict[str, Any]) -> ToolResult:
        shortcut = args.get("shortcut")
        query = args.get("query", "")
        url = str(args.get("url", "")).strip()

        if shortcut and query and self.use_url_shortcuts:
            built = build_shortcut_url(str(shortcut), str(query))
            if built:
                url = built

        if not url:
            return ToolResult(success=False, output="open_url requires 'url' (or 'shortcut' + 'query').")

        ok, reason = self.safety.check_url(url)
        if not ok:
            return ToolResult(success=False, output=f"BLOCKED: {reason}", blocked_by_safety=True)

        msg = self.browser.open_url(url)
        return ToolResult(success=not msg.startswith("BLOCKED:"), output=msg)

    def _handle_search_web(self, args: Dict[str, Any]) -> ToolResult:
        query = str(args.get("query", "")).strip()
        if not query:
            return ToolResult(success=False, output="search_web requires a non-empty 'query'.")
        site = str(args.get("site", "")).strip().lower()
        if site and self.use_url_shortcuts:
            shortcut_url = build_shortcut_url(site, query)
            if shortcut_url:
                msg = self.browser.open_url(shortcut_url)
                return ToolResult(success=True, output=f"Opened {site} shortcut: {msg}")

        results = search_duckduckgo(query, max_results=int(args.get("max_results", 5)))
        if not results:
            return ToolResult(success=True, output="No DuckDuckGo results found.")
        lines = [f"{i+1}. {r['title']} | {r['url']}\n   {r['snippet']}" for i, r in enumerate(results)]
        return ToolResult(success=True, output="DuckDuckGo results:\n" + "\n".join(lines))

    def _handle_click(self, args: Dict[str, Any], obs: Optional[PageObservation]) -> ToolResult:
        try:
            element_id = int(args.get("element_id"))
        except (TypeError, ValueError):
            return ToolResult(success=False, output="click requires integer 'element_id'.")

        el = obs.get_element(element_id) if obs else None
        desc = el.format_line() if el else f"element [{element_id}]"

        if self.safety.requires_confirmation("click", desc):
            if not self.safety.confirm_sensitive_action(f"Click sensitive element: {desc}"):
                return ToolResult(
                    success=False,
                    output="Action cancelled by safety confirmation.",
                    blocked_by_safety=True,
                )

        msg = self.browser.click(element_id)
        return ToolResult(success=True, output=msg)

    def _handle_type(self, args: Dict[str, Any], obs: Optional[PageObservation]) -> ToolResult:
        try:
            element_id = int(args.get("element_id"))
        except (TypeError, ValueError):
            return ToolResult(success=False, output="type requires integer 'element_id'.")

        text = str(args.get("text", ""))
        press_enter = bool(args.get("press_enter", True))

        el = obs.get_element(element_id) if obs else None
        label = el.format_line() if el else f"element [{element_id}]"

        forbidden, reason = self.safety.is_forbidden_input(label, text)
        if forbidden:
            return ToolResult(success=False, output=f"BLOCKED: {reason}", blocked_by_safety=True)

        if self.safety.requires_confirmation("type", label):
            if not self.safety.confirm_sensitive_action(f"Type into sensitive element: {label}"):
                return ToolResult(
                    success=False,
                    output="Action cancelled by safety confirmation.",
                    blocked_by_safety=True,
                )

        msg = self.browser.type_text(element_id, text, press_enter=press_enter)
        return ToolResult(success=True, output=msg)

    def _handle_ask_user(self, args: Dict[str, Any]) -> ToolResult:
        question = str(args.get("question", "Please provide clarification:")).strip()
        if self.ask_user_callback is not None:
            reply = self.ask_user_callback(question)
            return ToolResult(success=True, output=f"User replied: {reply}")
        if not self.safety.interactive:
            return ToolResult(success=True, output="Non-interactive mode: proceed with best judgment.")
        reply = input(f"\n[AGENT QUESTION] {question}\nYour answer: ").strip()
        return ToolResult(success=True, output=f"User replied: {reply}")

    @staticmethod
    def _handle_done(args: Dict[str, Any]) -> ToolResult:
        answer = str(args.get("answer", "")).strip()
        sources = args.get("sources") or []
        if isinstance(sources, str):
            sources = [sources]
        sources_list = [str(s).strip() for s in sources if str(s).strip()]
        formatted = answer
        if sources_list:
            formatted += "\n\nSources:\n" + "\n".join(f"- {s}" for s in sources_list)
        return ToolResult(
            success=True,
            output="Task completed.",
            is_done=True,
            final_answer=formatted,
            sources=sources_list,
        )
