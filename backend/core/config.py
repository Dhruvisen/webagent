"""Validated configuration loader with environment overrides."""

from __future__ import annotations

import os
from typing import Any, Dict, List, Literal, Optional

import yaml
from pydantic import BaseModel, Field, field_validator

from backend.core.exceptions import ConfigurationError


ALLOWED_PROVIDERS = {"ollama", "nvidia", "groq", "openrouter"}


class APIConfig(BaseModel):
    host: str = "0.0.0.0"
    port: int = Field(default=8000, ge=1, le=65535)
    cors_origins: List[str] = Field(default_factory=lambda: ["http://localhost:3000", "http://localhost:5173"])
    max_concurrent_sessions: int = Field(default=3, ge=1, le=50)
    session_timeout: int = Field(default=1800, ge=30, le=86400)
    interaction_timeout: int = Field(default=120, ge=5, le=3600)
    event_queue_size: int = Field(default=500, ge=10, le=10000)
    max_ws_message_bytes: int = Field(default=32768, ge=1024, le=1048576)
    session_retention_seconds: int = Field(default=3600, ge=10, le=86400)
    disconnect_policy: Literal["cancel", "continue"] = "cancel"
    auth_mode: Literal["dev", "token"] = "dev"


class LoggingConfig(BaseModel):
    enabled: bool = True
    log_dir: str = "logs"
    retention_days: int = Field(default=30, ge=1, le=365)


class AppSettings(BaseModel):
    """Validated top-level settings combining config.yaml and env overrides."""

    app_version: str = "1.0.0"
    raw_config: Dict[str, Any] = Field(default_factory=dict)
    provider: str = "nvidia"
    model: str = "nvidia/nemotron-3.5-lightning-30b-a3b"
    headless: bool = False
    max_steps: int = Field(default=15, ge=1, le=100)
    logs_dir: str = "logs"
    api: APIConfig = Field(default_factory=APIConfig)
    logging: LoggingConfig = Field(default_factory=LoggingConfig)
    allowed_models_by_provider: Dict[str, List[str]] = Field(default_factory=dict)

    @field_validator("provider")
    @classmethod
    def validate_provider(cls, v: str) -> str:
        low = v.strip().lower()
        if low not in ALLOWED_PROVIDERS:
            raise ValueError(f"Unsupported provider '{v}'. Must be one of {sorted(ALLOWED_PROVIDERS)}.")
        return low


def load_app_settings(config_path: str = "config.yaml") -> AppSettings:
    """Load and validate config.yaml with environment-variable overrides."""
    if not os.path.exists(config_path):
        raise ConfigurationError(f"Configuration file '{config_path}' not found.")
    with open(config_path, "r", encoding="utf-8") as f:
        raw = yaml.safe_load(f) or {}

    llm_cfg = raw.get("llm", {})
    agent_cfg = raw.get("agent", {})
    browser_cfg = raw.get("browser", {})
    api_cfg = dict(raw.get("api", {}))
    log_cfg = dict(raw.get("logging", {}))

    # Environment overrides for deployment
    if os.getenv("WEBAGENT_API_HOST"):
        api_cfg["host"] = os.getenv("WEBAGENT_API_HOST")
    if os.getenv("WEBAGENT_API_PORT"):
        api_cfg["port"] = int(os.environ["WEBAGENT_API_PORT"])
    if os.getenv("WEBAGENT_MAX_SESSIONS"):
        api_cfg["max_concurrent_sessions"] = int(os.environ["WEBAGENT_MAX_SESSIONS"])
    if os.getenv("WEBAGENT_AUTH_MODE"):
        api_cfg["auth_mode"] = os.environ["WEBAGENT_AUTH_MODE"]
    if os.getenv("WEBAGENT_LOGS_DIR"):
        log_cfg["log_dir"] = os.environ["WEBAGENT_LOGS_DIR"]

    # Build allowlist of known models per provider from config.yaml
    allowed: Dict[str, List[str]] = {p: [] for p in ALLOWED_PROVIDERS}
    default_provider = str(llm_cfg.get("provider", "ollama")).lower()
    default_model = str(llm_cfg.get("model", "qwen2.5:7b"))
    if default_provider in allowed and default_model:
        allowed[default_provider].append(default_model)
    for prof in (llm_cfg.get("profiles") or {}).values():
        p = str(prof.get("provider", "")).lower()
        m = str(prof.get("model", ""))
        if p in allowed and m and m not in allowed[p]:
            allowed[p].append(m)

    logs_dir = str(log_cfg.get("log_dir") or agent_cfg.get("logs_dir", "logs"))

    try:
        return AppSettings(
            raw_config=raw,
            provider=default_provider,
            model=default_model,
            headless=bool(browser_cfg.get("headless", False)),
            max_steps=int(agent_cfg.get("max_steps", 15)),
            logs_dir=logs_dir,
            api=APIConfig(**api_cfg),
            logging=LoggingConfig(**log_cfg),
            allowed_models_by_provider=allowed,
        )
    except Exception as exc:
        raise ConfigurationError(f"Invalid configuration: {exc}") from exc


def resolve_llm_config(
    settings: AppSettings,
    provider: Optional[str] = None,
    model: Optional[str] = None,
) -> Dict[str, Any]:
    """Validate requested provider/model against config and return a safe LLM config dict."""
    chosen_provider = (provider or settings.provider).strip().lower()
    if chosen_provider not in ALLOWED_PROVIDERS:
        raise ConfigurationError(f"Unsupported provider '{chosen_provider}'.")

    # Determine base_url from config profiles or provider defaults
    base_url_map = {
        "ollama": os.getenv("OLLAMA_BASE_URL", "http://localhost:11434/v1"),
        "nvidia": "https://integrate.api.nvidia.com/v1",
        "groq": "https://api.groq.com/openai/v1",
        "openrouter": "https://openrouter.ai/api/v1",
    }

    if model is not None:
        chosen_model = model.strip()
        allowed = settings.allowed_models_by_provider.get(chosen_provider, [])
        if allowed and chosen_model not in allowed:
            raise ConfigurationError(
                f"Model '{chosen_model}' is not in the configured allowlist for '{chosen_provider}': {allowed}"
            )
    elif chosen_provider == settings.provider:
        chosen_model = settings.model
    else:
        allowed = settings.allowed_models_by_provider.get(chosen_provider, [])
        if not allowed:
            raise ConfigurationError(f"No default model configured for provider '{chosen_provider}'.")
        chosen_model = allowed[0]

    llm_cfg = dict(settings.raw_config.get("llm", {}))
    llm_cfg["provider"] = chosen_provider
    llm_cfg["model"] = chosen_model
    llm_cfg["base_url"] = base_url_map[chosen_provider]
    return llm_cfg
