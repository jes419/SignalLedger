
from typing import Any

import httpx

from backend.app.config import settings


OLLAMA_BASE_URL = settings.ollama_base_url.rstrip("/")
OLLAMA_MODEL = settings.ollama_model


def generate_ai_response(
    system_prompt: str,
    user_prompt: str,
    response_format: dict[str, Any] | str | None = None,
) -> str:
    if not isinstance(system_prompt, str) or not system_prompt.strip():
        raise ValueError("System prompt cannot be empty.")

    if not isinstance(user_prompt, str) or not user_prompt.strip():
        raise ValueError("User prompt cannot be empty.")

    request_payload: dict[str, Any] = {
        "model": OLLAMA_MODEL,
        "messages": [
            {
                "role": "system",
                "content": system_prompt,
            },
            {
                "role": "user",
                "content": user_prompt,
            },
        ],
        "stream": False,
        "think": False,
        "options": {
            "temperature": 0.1,
            "num_predict": 1500,
        },
    }

    if response_format is not None:
        request_payload["format"] = response_format

    try:
        response = httpx.post(
            f"{OLLAMA_BASE_URL}/api/chat",
            json=request_payload,
            timeout=240.0,
        )

        response.raise_for_status()

    except httpx.HTTPStatusError as exc:
        raise RuntimeError(
            f"Ollama API returned HTTP {exc.response.status_code}."
        ) from exc

    except httpx.RequestError as exc:
        raise RuntimeError(
            "Unable to connect to the configured Ollama service."
        ) from exc

    try:
        payload = response.json()
    except ValueError as exc:
        raise RuntimeError(
            "Ollama returned an invalid JSON response."
        ) from exc

    if not isinstance(payload, dict):
        raise RuntimeError("Ollama returned an invalid response.")

    message = payload.get("message")

    if not isinstance(message, dict):
        raise RuntimeError(
            "Ollama response does not contain a valid message."
        )

    content = message.get("content")

    if not isinstance(content, str) or not content.strip():
        raise RuntimeError("Ollama returned an empty response.")

    return content.strip()
