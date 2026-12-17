"""OpenAI-compatible LLM client supporting local Ollama, Groq, and OpenRouter."""

from __future__ import annotations

import os
import time
from dataclasses import dataclass
from typing import Any, Dict, List

from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()


@dataclass
class LLMResponse:
    """Structured response from an LLM call with token and latency metrics."""

    content: str
    prompt_tokens: int
    completion_tokens: int
    total_tokens: int
    latency_ms: float
    model: str


class LLMClient:
    """Thin wrapper around the OpenAI Python SDK for Ollama, Groq, and OpenRouter."""

    def __init__(self, llm_config: Dict[str, Any]) -> None:
        self.provider = llm_config.get("provider", "ollama").lower()
        self.model = llm_config.get("model", "qwen2.5:7b")
        self.temperature = float(llm_config.get("temperature", 0.1))
        self.max_tokens = int(llm_config.get("max_tokens", 1024))
        self.request_timeout = float(llm_config.get("request_timeout", 30))

        base_url = llm_config.get("base_url") or self._default_base_url(self.provider)
        api_key = self._resolve_api_key(self.provider)

        self.client = OpenAI(
            base_url=base_url,
            api_key=api_key,
            timeout=self.request_timeout,
        )

    @staticmethod
    def _default_base_url(provider: str) -> str:
        if provider == "groq":
            return "https://api.groq.com/openai/v1"
        if provider == "openrouter":
            return "https://openrouter.ai/api/v1"
        if provider == "nvidia":
            return "https://integrate.api.nvidia.com/v1"
        return os.getenv("OLLAMA_BASE_URL", "http://localhost:11434/v1")

    @staticmethod
    def _resolve_api_key(provider: str) -> str:
        if provider == "groq":
            key = os.getenv("GROQ_API_KEY", "")
            if not key:
                raise ValueError("GROQ_API_KEY is not set in environment or .env file.")
            return key
        if provider == "openrouter":
            key = os.getenv("OPENROUTER_API_KEY", "")
            if not key:
                raise ValueError("OPENROUTER_API_KEY is not set in environment or .env file.")
            return key
        if provider == "nvidia":
            key = os.getenv("NVIDIA_API_KEY", "")
            if not key:
                raise ValueError("NVIDIA_API_KEY is not set in environment or .env file.")
            return key
        return os.getenv("OLLAMA_API_KEY", "ollama")

    def chat(self, messages: List[Dict[str, str]]) -> LLMResponse:
        """Send chat messages and return content plus token/latency metrics."""
        start = time.perf_counter()
        kwargs: Dict[str, Any] = {}
        if self.provider == "nvidia" and "nemotron" in self.model.lower():
            kwargs["extra_body"] = {"chat_template_kwargs": {"enable_thinking": False}}

        response = self.client.chat.completions.create(
            model=self.model,
            messages=messages,
            temperature=self.temperature,
            max_tokens=self.max_tokens,
            **kwargs,
        )
        latency_ms = (time.perf_counter() - start) * 1000.0

        content = response.choices[0].message.content or ""
        usage = getattr(response, "usage", None)
        prompt_tokens = int(getattr(usage, "prompt_tokens", 0) or 0)
        completion_tokens = int(getattr(usage, "completion_tokens", 0) or 0)
        total_tokens = int(getattr(usage, "total_tokens", prompt_tokens + completion_tokens) or 0)

        return LLMResponse(
            content=content.strip(),
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            total_tokens=total_tokens,
            latency_ms=round(latency_ms, 2),
            model=self.model,
        )
