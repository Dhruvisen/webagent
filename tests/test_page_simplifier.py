"""Unit tests for HTML simplification and observation formatting."""

from backend.browser.browser import InteractiveElement, PageObservation, simplify_html_to_text


def test_simplify_html_strips_scripts_and_nav() -> None:
    html = """
    <html>
      <head><style>.x { color: red; }</style><script>alert('xss')</script></head>
      <body>
        <nav>Home | About | Login</nav>
        <main>
          <h1>Solar Panels Guide</h1>
          <p>Monocrystalline panels offer high efficiency.</p>
        </main>
        <footer>Copyright 2026</footer>
      </body>
    </html>
    """
    text = simplify_html_to_text(html, max_chars=3000)
    assert "Solar Panels Guide" in text
    assert "Monocrystalline panels offer high efficiency." in text
    assert "alert('xss')" not in text
    assert "Copyright 2026" not in text
    assert "Home | About" not in text


def test_simplify_html_truncates_at_max_chars() -> None:
    html = "<p>" + ("word " * 1000) + "</p>"
    text = simplify_html_to_text(html, max_chars=3000)
    assert len(text) <= 3020
    assert text.endswith("...[truncated]")


def test_observation_element_formatting() -> None:
    obs = PageObservation(
        url="https://example.com",
        title="Example",
        text="Hello",
        elements=[
            InteractiveElement(id=1, tag="input", role="", text="", input_type="search", placeholder="Search..."),
            InteractiveElement(id=2, tag="button", role="button", text="Go"),
        ],
    )
    formatted = obs.format_elements()
    assert '[1] <input> type=search placeholder="Search..."' in formatted
    assert '[2] <button> "Go"' in formatted
