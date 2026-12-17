"""Core WebAgent observe -> think -> act loop with JSON retry, loop detection, and logging."""

from __future__ import annotations

import json
import logging
import os
import re
import time
import uuid
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from typing import Any, Callable, Dict, List, Optional

from backend.agent.prompts import build_system_prompt, format_observation_prompt
from backend.browser.browser import BrowserController
from backend.llm.llm import LLMClient
from backend.safety.safety import SafetyGuard
from backend.tools.tools import ToolDispatcher


class _ColorFormatter(logging.Formatter):
    """Add ANSI colors to console logs for User Query, JSON, and Tool Call."""

    RESET = "\033[0m"
    CYAN = "\033[1;36m"
    YELLOW = "\033[33m"
    GREEN = "\033[1;32m"

    def format(self, record: logging.LogRecord) -> str:
        msg = super().format(record)
        text = record.getMessage()
        if text.startswith("User Query:"):
            return f"{self.CYAN}{msg}{self.RESET}"
        if " JSON:" in text:
            return f"{self.YELLOW}{msg}{self.RESET}"
        if " Tool Call:" in text:
            return f"{self.GREEN}{msg}{self.RESET}"
        return msg


def setup_logger(logs_dir: str = "logs") -> logging.Logger:
    """Configure a colored console + plain file logger for WebAgent."""
    logger = logging.getLogger("webagent")
    if logger.handlers:
        return logger

    logger.setLevel(logging.INFO)
    logger.propagate = False
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("httpcore").setLevel(logging.WARNING)
    plain_fmt = logging.Formatter("%(asctime)s | %(message)s", datefmt="%H:%M:%S")
    color_fmt = _ColorFormatter("%(asctime)s | %(message)s", datefmt="%H:%M:%S")

    stream_handler = logging.StreamHandler()
    stream_handler.setFormatter(color_fmt)
    logger.addHandler(stream_handler)

    try:
        os.makedirs(logs_dir, exist_ok=True)
        file_handler = logging.FileHandler(os.path.join(logs_dir, "webagent.log"), encoding="utf-8")
        file_handler.setFormatter(plain_fmt)
        logger.addHandler(file_handler)
    except OSError:
        pass

    return logger


def parse_action_json(raw_text: str) -> Dict[str, Any]:
    """Parse a strict JSON action from LLM output.

    Strips optional markdown code fences if present and validates that
    the resulting object contains a string ``tool`` and dict ``args``.
    """
    if not raw_text or not raw_text.strip():
        raise ValueError("Empty LLM response.")

    cleaned = raw_text.strip()
    # Strip markdown ```json ... ``` fences if a smaller model emits them
    fence_match = re.search(r"```(?:json)?\s*(\{.*\})\s*```", cleaned, re.DOTALL)
    if fence_match:
        cleaned = fence_match.group(1).strip()
    elif not cleaned.startswith("{"):
        # Attempt to locate the first JSON object
        start = cleaned.find("{")
        end = cleaned.rfind("}")
        if start != -1 and end != -1 and end > start:
            cleaned = cleaned[start : end + 1]

    data = json.loads(cleaned)
    if not isinstance(data, dict):
        raise ValueError("Action JSON must be an object.")
    if "tool" not in data or not isinstance(data["tool"], str) or not data["tool"].strip():
        raise ValueError("Action JSON must contain a non-empty string 'tool'.")
    if "args" in data and not isinstance(data["args"], dict):
        raise ValueError("Action JSON 'args' must be an object.")
    if "args" not in data:
        data["args"] = {}
    return data


@dataclass
class StepRecord:
    """Execution record for a single agent step."""

    step: int
    url: str
    thought: str
    tool: str
    args: Dict[str, Any]
    tool_output: str
    latency_ms: float
    tokens: int
    invalid_json_retries: int = 0
    blocked_by_safety: bool = False


@dataclass
class AgentRunResult:
    """Complete summary of a WebAgent run."""

    run_id: str
    task: str
    success: bool
    final_answer: str
    sources: List[str] = field(default_factory=list)
    visited_urls: List[str] = field(default_factory=list)
    steps_taken: int = 0
    total_latency_ms: float = 0.0
    total_tokens: int = 0
    invalid_json_count: int = 0
    loop_detected: bool = False
    timed_out: bool = False
    cancelled: bool = False
    failure_reason: str = ""
    steps: List[StepRecord] = field(default_factory=list)
    log_path: str = ""
    session_id: str = ""
    status: str = ""
    provider: str = ""
    model: str = ""
    started_at: str = ""
    completed_at: str = ""


class WebAgent:
    """Autonomous browser agent executing natural-language tasks."""

    def __init__(
        self,
        config: Dict[str, Any],
        llm: Optional[LLMClient] = None,
        safety: Optional[SafetyGuard] = None,
        browser: Optional[BrowserController] = None,
        step_callback: Optional[Callable[[StepRecord], None]] = None,
        ask_user_callback: Optional[Callable[[str], str]] = None,
        confirm_callback: Optional[Callable[[str], bool]] = None,
        cancellation_callback: Optional[Callable[[], bool]] = None,
        tool_started_callback: Optional[Callable[[int, str, Dict[str, Any]], None]] = None,
        tool_completed_callback: Optional[Callable[[int, str, str, float, bool], None]] = None,
        session_id: str = "",
        interactive: bool = True,
    ) -> None:
        self.config = config
        agent_cfg = config.get("agent", {})
        browser_cfg = config.get("browser", {})

        self.max_steps = int(agent_cfg.get("max_steps", 15))
        self.step_timeout = int(agent_cfg.get("step_timeout", 30))
        self.max_json_retries = int(agent_cfg.get("max_json_retries", 2))
        self.use_url_shortcuts = bool(agent_cfg.get("use_url_shortcuts", True))
        self.use_element_list = bool(agent_cfg.get("use_element_list", True))
        self.max_page_chars = int(agent_cfg.get("max_page_chars", 3000))
        self.logs_dir = str(agent_cfg.get("logs_dir", "logs"))

        self.session_id = session_id
        self.safety = safety or SafetyGuard(confirm_callback=confirm_callback, interactive=interactive)
        self.llm = llm or LLMClient(config.get("llm", {}))
        self.browser = browser or BrowserController(
            headless=bool(browser_cfg.get("headless", True)),
            step_timeout=self.step_timeout,
            max_page_chars=self.max_page_chars,
            use_element_list=self.use_element_list,
            viewport_width=int(browser_cfg.get("viewport_width", 1280)),
            viewport_height=int(browser_cfg.get("viewport_height", 800)),
            user_agent=browser_cfg.get("user_agent"),
            safety=self.safety,
        )
        self.dispatcher = ToolDispatcher(
            browser=self.browser,
            safety=self.safety,
            use_url_shortcuts=self.use_url_shortcuts,
            ask_user_callback=ask_user_callback,
        )
        self.step_callback = step_callback
        self.cancellation_callback = cancellation_callback
        self.tool_started_callback = tool_started_callback
        self.tool_completed_callback = tool_completed_callback
        self.system_prompt = build_system_prompt(config.get("user_preferences"))
        self.logger = setup_logger(self.logs_dir)

    def run(self, task: str, run_id: Optional[str] = None) -> AgentRunResult:
        """Execute a natural-language task end-to-end and save a JSON trace."""
        run_id = run_id or (datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S_") + uuid.uuid4().hex[:6])
        started_at = datetime.now(timezone.utc).isoformat()
        run_start = time.perf_counter()

        steps: List[StepRecord] = []
        visited_urls: List[str] = []
        action_history: List[str] = []
        last_tool_output = ""
        total_tokens = 0
        invalid_json_count = 0
        loop_detected = False
        timed_out = False
        cancelled = False
        final_answer = ""
        sources: List[str] = []
        success = False
        failure_reason = ""

        self.logger.info("User Query: %s", task)
        with self.browser:
            for step_num in range(1, self.max_steps + 1):
                if self.cancellation_callback and self.cancellation_callback():
                    cancelled = True
                    failure_reason = "Cancelled by user."
                    break

                step_start = time.perf_counter()
                try:
                    obs = self.browser.observe()
                except Exception as exc:
                    if "Timeout" in str(exc):
                        timed_out = True
                        failure_reason = f"Step {step_num} browser observe timeout: {exc}"
                    else:
                        failure_reason = f"Step {step_num} observe error: {exc}"
                    break

                if obs.url and obs.url != "about:blank" and obs.url not in visited_urls:
                    visited_urls.append(obs.url)

                user_prompt = format_observation_prompt(
                    task=task,
                    step=step_num,
                    max_steps=self.max_steps,
                    obs=obs,
                    last_tool_output=last_tool_output,
                    use_element_list=self.use_element_list,
                )
                messages = [
                    {"role": "system", "content": self.system_prompt},
                    {"role": "user", "content": user_prompt},
                ]

                action: Optional[Dict[str, Any]] = None
                step_tokens = 0
                retries_used = 0
                for attempt in range(self.max_json_retries + 1):
                    try:
                        llm_resp = self.llm.chat(messages)
                        step_tokens += llm_resp.total_tokens
                        action = parse_action_json(llm_resp.content)
                        break
                    except ValueError as err:
                        invalid_json_count += 1
                        retries_used += 1
                        if attempt < self.max_json_retries:
                            messages.append({"role": "assistant", "content": llm_resp.content})
                            messages.append(
                                {
                                    "role": "user",
                                    "content": (
                                        f"Invalid JSON ({err}). Reply ONLY with ONE valid JSON object "
                                        'matching {"thought": "...", "tool": "...", "args": {...}}.'
                                    ),
                                }
                            )
                        else:
                            failure_reason = f"Invalid JSON after {self.max_json_retries} retries: {err}"
                    except Exception as exc:
                        if "timeout" in str(exc).lower():
                            timed_out = True
                        failure_reason = f"LLM error on step {step_num}: {exc}"
                        break

                total_tokens += step_tokens
                if action is None:
                    break

                # Loop detection: same tool + args repeated 3 times consecutively
                sig = json.dumps({"tool": action["tool"], "args": action.get("args", {})}, sort_keys=True)
                action_history.append(sig)
                if len(action_history) >= 3 and len(set(action_history[-3:])) == 1:
                    loop_detected = True
                    failure_reason = f"Loop detected: repeated {action['tool']} 3 times."
                    break

                if self.cancellation_callback and self.cancellation_callback():
                    cancelled = True
                    failure_reason = "Cancelled by user."
                    break

                self.logger.info("Step %d JSON: %s", step_num, json.dumps(action))
                self.logger.info("Step %d Tool Call: %s(%s)", step_num, action["tool"], action.get("args", {}))
                if self.tool_started_callback:
                    self.tool_started_callback(step_num, action["tool"], action.get("args", {}))
                t_tool = time.perf_counter()
                tool_res = self.dispatcher.dispatch(action, observation=obs)
                tool_ms = round((time.perf_counter() - t_tool) * 1000.0, 2)
                if self.tool_completed_callback:
                    self.tool_completed_callback(step_num, action["tool"], tool_res.output, tool_ms, tool_res.success)
                step_latency = round((time.perf_counter() - step_start) * 1000.0, 2)

                rec = StepRecord(
                    step=step_num,
                    url=obs.url,
                    thought=str(action.get("thought", "")),
                    tool=action["tool"],
                    args=action.get("args", {}),
                    tool_output=tool_res.output,
                    latency_ms=step_latency,
                    tokens=step_tokens,
                    invalid_json_retries=retries_used,
                    blocked_by_safety=tool_res.blocked_by_safety,
                )
                steps.append(rec)
                if self.step_callback:
                    self.step_callback(rec)

                last_tool_output = tool_res.output
                if tool_res.is_done:
                    success = True
                    final_answer = tool_res.final_answer
                    sources = tool_res.sources or []
                    break
            else:
                if not success and not failure_reason:
                    failure_reason = f"Reached max_steps ({self.max_steps}) without calling done()."

        total_latency_ms = round((time.perf_counter() - run_start) * 1000.0, 2)
        completed_at = datetime.now(timezone.utc).isoformat()
        final_status = "CANCELLED" if cancelled else ("COMPLETED" if success else "FAILED")
        result = AgentRunResult(
            run_id=run_id,
            task=task,
            success=success,
            final_answer=final_answer,
            sources=sources,
            visited_urls=visited_urls,
            steps_taken=len(steps),
            total_latency_ms=total_latency_ms,
            total_tokens=total_tokens,
            invalid_json_count=invalid_json_count,
            loop_detected=loop_detected,
            timed_out=timed_out,
            cancelled=cancelled,
            failure_reason=failure_reason,
            steps=steps,
            session_id=self.session_id,
            status=final_status,
            provider=getattr(self.llm, "provider", "custom"),
            model=getattr(self.llm, "model", "custom"),
            started_at=started_at,
            completed_at=completed_at,
        )
        result.log_path = self._save_log(result)
        return result

    def _save_log(self, result: AgentRunResult) -> str:
        os.makedirs(self.logs_dir, exist_ok=True)
        path = os.path.join(self.logs_dir, f"run_{result.run_id}.json")
        with open(path, "w", encoding="utf-8") as f:
            json.dump(asdict(result), f, indent=2)
        return path
