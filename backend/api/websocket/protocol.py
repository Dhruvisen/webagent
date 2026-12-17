"""WebSocket payload parser and Pydantic v2 validator."""

from __future__ import annotations

import json
from typing import Dict, Type

from pydantic import BaseModel, ValidationError as PydanticValidationError

from backend.core.exceptions import ValidationError
from backend.models.websocket_schemas import (
    CancelMessage,
    ClientMessage,
    ConfirmResponseMessage,
    PingMessage,
    StartTaskMessage,
    UserReplyMessage,
)


MESSAGE_TYPES: Dict[str, Type[BaseModel]] = {
    "start": StartTaskMessage,
    "confirm_response": ConfirmResponseMessage,
    "user_reply": UserReplyMessage,
    "cancel": CancelMessage,
    "ping": PingMessage,
}


def parse_client_message(raw_text: str, max_bytes: int = 32768) -> ClientMessage:
    """Parse and validate a raw WebSocket JSON text message."""
    if len(raw_text.encode("utf-8")) > max_bytes:
        raise ValidationError(f"Message exceeds maximum size ({max_bytes} bytes).")

    try:
        payload = json.loads(raw_text)
    except json.JSONDecodeError as exc:
        raise ValidationError(f"Malformed JSON: {exc}") from exc

    if not isinstance(payload, dict):
        raise ValidationError("WebSocket message must be a JSON object.")

    msg_type = payload.get("type")
    model_cls = MESSAGE_TYPES.get(str(msg_type))
    if model_cls is None:
        raise ValidationError(f"Unsupported message type '{msg_type}'.")

    try:
        return model_cls(**payload)  # type: ignore[return-value]
    except PydanticValidationError as exc:
        raise ValidationError(f"Invalid '{msg_type}' payload: {exc.errors()[0]['msg']}") from exc
