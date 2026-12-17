"""Unit tests for strict JSON action parsing."""

import pytest

from backend.agent.agent import parse_action_json


def test_parse_valid_json() -> None:
    raw = '{"thought": "Search for solar panels", "tool": "search_web", "args": {"query": "solar panels"}}'
    parsed = parse_action_json(raw)
    assert parsed["tool"] == "search_web"
    assert parsed["args"]["query"] == "solar panels"


def test_parse_fenced_json() -> None:
    raw = '```json\n{"thought": "Done", "tool": "done", "args": {"answer": "42", "sources": []}}\n```'
    parsed = parse_action_json(raw)
    assert parsed["tool"] == "done"
    assert parsed["args"]["answer"] == "42"


def test_parse_invalid_json_raises() -> None:
    with pytest.raises(ValueError):
        parse_action_json("I will now click the button.")


def test_parse_missing_tool_raises() -> None:
    with pytest.raises(ValueError):
        parse_action_json('{"thought": "hi", "args": {}}')
