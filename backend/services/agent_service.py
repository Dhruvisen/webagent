"""AgentService: orchestrates WebAgent runs inside isolated worker threads."""

from __future__ import annotations

import copy
import glob
import json
import os
import threading
from typing import Any, Callable, Dict, List, Optional, Tuple

from backend.agent.agent import AgentRunResult, StepRecord, WebAgent
from backend.core.config import AppSettings, resolve_llm_config
from backend.core.exceptions import SessionNotFoundError, ValidationError
from backend.models.run import RunDetail, RunSummary
from backend.models.session import SessionStatus
from backend.safety.safety import SafetyGuard
from backend.services.event_publisher import EventPublisher, sanitize_args, sanitize_text
from backend.services.session_manager import ManagedSession, SessionManager


class AgentService:
    """High-level application service bridging API/WebSocket requests to WebAgent."""

    def __init__(
        self,
        settings: AppSettings,
        session_manager: SessionManager,
        agent_factory: Optional[Callable[..., WebAgent]] = None,
    ) -> None:
        self.settings = settings
        self.session_manager = session_manager
        self.agent_factory = agent_factory

    def start_session(
        self,
        task: str,
        publisher: EventPublisher,
        provider: Optional[str] = None,
        model: Optional[str] = None,
        headless: Optional[bool] = None,
        session_id: Optional[str] = None,
        owner_id: str = "default",
    ) -> ManagedSession:
        """Validate configuration, admit a session, and launch its worker thread."""
        llm_cfg = resolve_llm_config(self.settings, provider=provider, model=model)
        chosen_headless = self.settings.headless if headless is None else bool(headless)

        run_cfg = copy.deepcopy(self.settings.raw_config)
        run_cfg["llm"] = llm_cfg
        run_cfg.setdefault("browser", {})["headless"] = chosen_headless
        run_cfg.setdefault("agent", {})["logs_dir"] = self.settings.logs_dir

        managed = self.session_manager.create_session(
            task=task,
            provider=llm_cfg["provider"],
            model=llm_cfg["model"],
            headless=chosen_headless,
            publisher=publisher,
            session_id=session_id,
            owner_id=owner_id,
        )

        thread = threading.Thread(
            target=self._run_worker,
            args=(managed, run_cfg),
            name=f"webagent-{managed.info.session_id}",
            daemon=True,
        )
        managed.worker_thread = thread
        self.session_manager.update_status(managed.info.session_id, SessionStatus.STARTING)
        thread.start()
        return managed

    def _run_worker(self, managed: ManagedSession, run_cfg: Dict[str, Any]) -> None:
        """Worker thread entrypoint: owns Playwright & WebAgent lifecycle."""
        sid = managed.info.session_id
        run_id = managed.info.run_id
        pub = managed.publisher
        hitl = self.session_manager.hitl

        def emit_fn(evt_type: str, data: Dict[str, Any]) -> None:
            pub.emit(evt_type, data)

        def confirm_cb(description: str) -> bool:
            self.session_manager.update_status(sid, SessionStatus.WAITING_FOR_CONFIRMATION)
            risk = SafetyGuard.classify_risk("click", description)
            approved = hitl.request_confirmation(
                session_id=sid,
                description=sanitize_text(description, max_len=300),
                risk_category=risk,
                emit_event=emit_fn,
                timeout=self.settings.api.interaction_timeout,
            )
            if not managed.cancel_event.is_set():
                self.session_manager.update_status(sid, SessionStatus.RUNNING)
            return approved

        def ask_user_cb(question: str) -> str:
            self.session_manager.update_status(sid, SessionStatus.WAITING_FOR_USER)
            answer = hitl.request_user_input(
                session_id=sid,
                question=sanitize_text(question, max_len=500),
                emit_event=emit_fn,
                timeout=self.settings.api.interaction_timeout,
            )
            if not managed.cancel_event.is_set():
                self.session_manager.update_status(sid, SessionStatus.RUNNING)
            return answer

        def step_cb(rec: StepRecord) -> None:
            managed.info.metrics.steps_taken = rec.step
            managed.info.metrics.total_tokens += rec.tokens
            managed.info.metrics.llm_requests += 1
            managed.info.metrics.invalid_json_retries += rec.invalid_json_retries

            pub.emit(
                "step",
                {
                    "step": rec.step,
                    "url": rec.url,
                    "thought": sanitize_text(rec.thought, max_len=300),
                    "tool": rec.tool,
                    "args": sanitize_args(rec.args),
                    "tool_output": sanitize_text(rec.tool_output, max_len=500),
                    "latency_ms": rec.latency_ms,
                    "tokens": rec.tokens,
                },
            )
            pub.emit(
                "progress",
                {
                    "current_step": rec.step,
                    "status": "running",
                    "message": f"Completed step {rec.step} ({rec.tool})",
                },
            )

        def tool_started_cb(step_num: int, tool_name: str, args: Dict[str, Any]) -> None:
            pub.emit(
                "tool_started",
                {"step": step_num, "tool": tool_name, "args": sanitize_args(args)},
            )

        def tool_completed_cb(step_num: int, tool_name: str, output: str, latency_ms: float, ok: bool) -> None:
            pub.emit(
                "tool_completed",
                {
                    "step": step_num,
                    "tool": tool_name,
                    "output": sanitize_text(output, max_len=400),
                    "latency_ms": latency_ms,
                    "success": ok,
                },
            )

        try:
            self.session_manager.update_status(sid, SessionStatus.RUNNING)
            pub.emit(
                "session_started",
                {
                    "session_id": sid,
                    "run_id": run_id,
                    "task": managed.info.task,
                    "provider": managed.info.provider,
                    "model": managed.info.model,
                    "status": SessionStatus.RUNNING.value,
                },
            )

            if self.agent_factory is not None:
                agent = self.agent_factory(
                    config=run_cfg,
                    step_callback=step_cb,
                    ask_user_callback=ask_user_cb,
                    confirm_callback=confirm_cb,
                    cancellation_callback=managed.cancel_event.is_set,
                    tool_started_callback=tool_started_cb,
                    tool_completed_callback=tool_completed_cb,
                    session_id=sid,
                )
            else:
                agent = WebAgent(
                    config=run_cfg,
                    step_callback=step_cb,
                    ask_user_callback=ask_user_cb,
                    confirm_callback=confirm_cb,
                    cancellation_callback=managed.cancel_event.is_set,
                    tool_started_callback=tool_started_cb,
                    tool_completed_callback=tool_completed_cb,
                    session_id=sid,
                    interactive=True,
                )

            result: AgentRunResult = agent.run(managed.info.task, run_id=run_id)
            managed.info.metrics.total_latency_ms = result.total_latency_ms

            if result.cancelled or managed.cancel_event.is_set():
                self.session_manager.update_status(sid, SessionStatus.CANCELLED)
                pub.emit(
                    "cancelled",
                    {
                        "session_id": sid,
                        "status": "cancelled",
                        "cleanup_status": "completed",
                    },
                )
            elif result.success:
                self.session_manager.update_status(sid, SessionStatus.COMPLETED)
                pub.emit(
                    "done",
                    {
                        "session_id": sid,
                        "run_id": result.run_id,
                        "success": True,
                        "final_answer": result.final_answer,
                        "sources": result.sources,
                        "steps_taken": result.steps_taken,
                        "total_latency_ms": result.total_latency_ms,
                        "total_tokens": result.total_tokens,
                        "failure_reason": "",
                        "log_path": result.log_path,
                    },
                )
            else:
                self.session_manager.update_status(sid, SessionStatus.FAILED)
                pub.emit(
                    "done",
                    {
                        "session_id": sid,
                        "run_id": result.run_id,
                        "success": False,
                        "final_answer": result.final_answer,
                        "sources": result.sources,
                        "steps_taken": result.steps_taken,
                        "total_latency_ms": result.total_latency_ms,
                        "total_tokens": result.total_tokens,
                        "failure_reason": sanitize_text(result.failure_reason, max_len=400),
                        "log_path": result.log_path,
                    },
                )
        except Exception as exc:
            self.session_manager.update_status(sid, SessionStatus.FAILED)
            pub.emit(
                "error",
                {
                    "error_code": "AGENT_EXECUTION_ERROR",
                    "message": sanitize_text(f"Agent execution failed: {exc}", max_len=300),
                    "session_id": sid,
                    "retryable": False,
                },
            )
        finally:
            self.session_manager.cleanup_session(sid)

    # ------------------------------------------------------------------
    # Run Trace Retrieval (with path-traversal protection)
    # ------------------------------------------------------------------
    def list_runs(
        self,
        limit: int = 20,
        offset: int = 0,
        status: Optional[str] = None,
    ) -> Tuple[int, List[RunSummary]]:
        """Read run JSON logs from ``logs_dir`` with filtering and pagination."""
        logs_dir = self.settings.logs_dir
        if not os.path.isdir(logs_dir):
            return 0, []

        files = sorted(glob.glob(os.path.join(logs_dir, "run_*.json")), reverse=True)
        summaries: List[RunSummary] = []
        for path in files:
            try:
                with open(path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                inferred_status = data.get("status") or (
                    "CANCELLED" if data.get("cancelled") else ("COMPLETED" if data.get("success") else "FAILED")
                )
                if status and inferred_status.upper() != status.upper():
                    continue
                summaries.append(
                    RunSummary(
                        run_id=data.get("run_id", ""),
                        session_id=data.get("session_id", ""),
                        task=data.get("task", ""),
                        status=inferred_status,
                        success=bool(data.get("success", False)),
                        started_at=data.get("started_at", ""),
                        completed_at=data.get("completed_at", ""),
                        steps_taken=int(data.get("steps_taken", 0)),
                        total_latency_ms=float(data.get("total_latency_ms", 0.0)),
                        total_tokens=int(data.get("total_tokens", 0)),
                        failure_reason=data.get("failure_reason", ""),
                    )
                )
            except Exception:
                continue

        total = len(summaries)
        return total, summaries[offset : offset + limit]

    def get_run_detail(self, run_id: str) -> RunDetail:
        """Safely retrieve a single run trace by validated ``run_id``."""
        if not run_id or not all(c.isalnum() or c in "_-" for c in run_id):
            raise ValidationError("Invalid run_id format.")

        logs_dir = os.path.realpath(self.settings.logs_dir)
        target = os.path.realpath(os.path.join(logs_dir, f"run_{run_id}.json"))
        if not target.startswith(logs_dir + os.sep):
            raise ValidationError("Invalid run_id path.")
        if not os.path.isfile(target):
            raise SessionNotFoundError(run_id)

        with open(target, "r", encoding="utf-8") as f:
            data = json.load(f)
        inferred_status = data.get("status") or (
            "CANCELLED" if data.get("cancelled") else ("COMPLETED" if data.get("success") else "FAILED")
        )
        return RunDetail(
            run_id=data.get("run_id", run_id),
            session_id=data.get("session_id", ""),
            task=data.get("task", ""),
            status=inferred_status,
            success=bool(data.get("success", False)),
            started_at=data.get("started_at", ""),
            completed_at=data.get("completed_at", ""),
            steps_taken=int(data.get("steps_taken", 0)),
            total_latency_ms=float(data.get("total_latency_ms", 0.0)),
            total_tokens=int(data.get("total_tokens", 0)),
            failure_reason=data.get("failure_reason", ""),
            provider=data.get("provider", ""),
            model=data.get("model", ""),
            final_answer=data.get("final_answer", ""),
            sources=data.get("sources") or [],
            visited_urls=data.get("visited_urls") or [],
            invalid_json_count=int(data.get("invalid_json_count", 0)),
            loop_detected=bool(data.get("loop_detected", False)),
            timed_out=bool(data.get("timed_out", False)),
            steps=data.get("steps") or [],
            log_path=data.get("log_path", target),
        )
