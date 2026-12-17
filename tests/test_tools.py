"""Unit tests for URL shortcuts and ToolDispatcher."""

from unittest.mock import MagicMock

from backend.browser.browser import InteractiveElement, PageObservation
from backend.safety.safety import SafetyGuard
from backend.tools.tools import ToolDispatcher, build_shortcut_url


def test_url_shortcuts() -> None:
    assert build_shortcut_url("youtube", "lo-fi music") == "https://www.youtube.com/results?search_query=lo-fi+music"
    assert build_shortcut_url("maps", "Ahmedabad veg") == "https://www.google.com/maps/search/Ahmedabad+veg"
    assert build_shortcut_url("wikipedia", "Solar energy") == "https://en.wikipedia.org/w/index.php?search=Solar+energy"
    assert build_shortcut_url("unknown", "test") is None


def test_dispatcher_blocks_unsafe_url() -> None:
    browser = MagicMock()
    dispatcher = ToolDispatcher(browser=browser, safety=SafetyGuard())
    res = dispatcher.dispatch({"tool": "open_url", "args": {"url": "file:///etc/passwd"}})
    assert not res.success
    assert res.blocked_by_safety
    browser.open_url.assert_not_called()


def test_dispatcher_blocks_password_typing() -> None:
    browser = MagicMock()
    obs = PageObservation(
        url="https://example.com/login",
        title="Login",
        text="Sign in",
        elements=[InteractiveElement(id=1, tag="input", role="", text="", input_type="password", placeholder="Password")],
    )
    dispatcher = ToolDispatcher(browser=browser, safety=SafetyGuard(interactive=False))
    res = dispatcher.dispatch({"tool": "type", "args": {"element_id": 1, "text": "hunter2"}}, observation=obs)
    assert not res.success
    assert res.blocked_by_safety
    browser.type_text.assert_not_called()


def test_dispatcher_done_formats_sources() -> None:
    browser = MagicMock()
    dispatcher = ToolDispatcher(browser=browser, safety=SafetyGuard())
    res = dispatcher.dispatch(
        {
            "tool": "done",
            "args": {"answer": "Summary text.", "sources": ["https://a.com", "https://b.com"]},
        }
    )
    assert res.success
    assert res.is_done
    assert "https://a.com" in res.final_answer
    assert len(res.sources or []) == 2
