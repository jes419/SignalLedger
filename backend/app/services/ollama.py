from typing import Any
from urllib.parse import quote

import httpx

from backend.app.config import settings


OLLAMA_BASE_URL = settings.ollama_base_url.rstrip("/")
OLLAMA_MODEL = settings.ollama_model
GEMINI_BASE_URL = "https://generativelanguage.googleapis.com/v1beta"


def _generate_ollama_response(
    system_prompt: str,
    user_prompt: str,
    response_format: dict[str, Any] | str | None,
) -> str:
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


def _generate_gemini_response(
    system_prompt: str,
    user_prompt: str,
    response_format: dict[str, Any] | str | None,
) -> str:
    api_key = settings.gemini_api_key
    model = settings.gemini_model

    if api_key is None or not api_key.get_secret_value().strip():
        raise RuntimeError("Gemini API key is not configured.")

    if model is None or not model.strip():
        raise RuntimeError("Gemini model is not configured.")

    model_name = quote(model.strip(), safe="")
    endpoint = f"{GEMINI_BASE_URL}/models/{model_name}:generateContent"

    request_payload: dict[str, Any] = {
        "systemInstruction": {
            "parts": [
                {
                    "text": system_prompt,
                }
            ]
        },
        "contents": [
            {
                "role": "user",
                "parts": [
                    {
                        "text": user_prompt,
                    }
                ],
            }
        ],
        "generationConfig": {
            "temperature": 0.1,
            "maxOutputTokens": 1500,
        },
    }

    if response_format is not None:
        request_payload["generationConfig"]["responseMimeType"] = (
            "application/json"
        )

    try:
        response = httpx.post(
            endpoint,
            json=request_payload,
            headers={
                "Content-Type": "application/json",
                "x-goog-api-key": api_key.get_secret_value(),
            },
            timeout=240.0,
        )
        response.raise_for_status()

    except httpx.HTTPStatusError as exc:
        error_message = None

        try:
            error_payload = exc.response.json()
            if isinstance(error_payload, dict):
                error = error_payload.get("error", {})
                if isinstance(error, dict):
                    error_message = error.get("message")
        except ValueError:
            error_message = None

        if isinstance(error_message, str) and error_message.strip():
            safe_message = " ".join(error_message.split())[:500]
            raise RuntimeError(
                f"Gemini API returned HTTP {exc.response.status_code}: "
                f"{safe_message}"
            ) from exc

        raise RuntimeError(
            f"Gemini API returned HTTP {exc.response.status_code}."
        ) from exc

    except httpx.RequestError as exc:
        raise RuntimeError(
            "Unable to connect to the configured Gemini API."
        ) from exc

    try:
        payload = response.json()
    except ValueError as exc:
        raise RuntimeError(
            "Gemini returned an invalid JSON response."
        ) from exc

    if not isinstance(payload, dict):
        raise RuntimeError("Gemini returned an invalid response.")

    candidates = payload.get("candidates")

    if not isinstance(candidates, list) or not candidates:
        raise RuntimeError("Gemini returned no response candidates.")

    candidate = candidates[0]

    if not isinstance(candidate, dict):
        raise RuntimeError("Gemini returned an invalid candidate.")

    content = candidate.get("content")

    if not isinstance(content, dict):
        raise RuntimeError("Gemini returned an invalid content object.")

    parts = content.get("parts")

    if not isinstance(parts, list):
        raise RuntimeError("Gemini returned invalid response parts.")

    text_parts = [
        part.get("text")
        for part in parts
        if isinstance(part, dict)
        and isinstance(part.get("text"), str)
        and part["text"].strip()
    ]

    if not text_parts:
        raise RuntimeError("Gemini returned an empty response.")

    return "\n".join(text_parts).strip()




def _prepare_groq_json_schema(
    schema: dict[str, Any],
) -> dict[str, Any]:
    unsupported_keywords = {
        "minLength",
        "maxLength",
        "minItems",
        "maxItems",
    }

    def normalize(value: Any) -> Any:
        if isinstance(value, dict):
            normalized = {
                key: normalize(item)
                for key, item in value.items()
                if key not in unsupported_keywords
            }

            if normalized.get("type") == "object":
                properties = normalized.get("properties", {})
                normalized["required"] = (
                    list(properties.keys())
                    if isinstance(properties, dict)
                    else []
                )
                normalized["additionalProperties"] = False

            return normalized

        if isinstance(value, list):
            return [normalize(item) for item in value]

        return value

    prepared = normalize(schema)

    if not isinstance(prepared, dict):
        raise ValueError("Groq JSON schema must be an object.")

    return prepared


def _generate_groq_response(
    system_prompt: str,
    user_prompt: str,
    response_format: dict[str, Any] | str | None,
) -> str:
    api_key = settings.groq_api_key
    model = settings.groq_model

    if api_key is None or not api_key.get_secret_value().strip():
        raise RuntimeError("Groq API key is not configured.")

    if not model or not model.strip():
        raise RuntimeError("Groq model is not configured.")

    request_payload: dict[str, Any] = {
        "model": model,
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
        "temperature": 0.1,
        "max_completion_tokens": 1500,
    }

    if isinstance(response_format, dict):
        request_payload["response_format"] = {
            "type": "json_schema",
            "json_schema": {
                "name": "signalledger_analysis",
                "strict": True,
                "schema": _prepare_groq_json_schema(response_format),
            },
        }
    elif response_format is not None:
        request_payload["response_format"] = {
            "type": "json_object"
        }

    try:
        response = httpx.post(
            "https://api.groq.com/openai/v1/chat/completions",
            json=request_payload,
            headers={
                "Authorization": f"Bearer {api_key.get_secret_value()}",
                "Content-Type": "application/json",
            },
            timeout=240.0,
        )
        response.raise_for_status()

    except httpx.HTTPStatusError as exc:
        error_message = None

        try:
            error_payload = exc.response.json()
            if isinstance(error_payload, dict):
                error = error_payload.get("error", {})
                if isinstance(error, dict):
                    error_message = error.get("message")
        except ValueError:
            error_message = None

        if isinstance(error_message, str) and error_message.strip():
            safe_message = " ".join(error_message.split())[:500]
            raise RuntimeError(
                f"Groq API returned HTTP {exc.response.status_code}: "
                f"{safe_message}"
            ) from exc

        raise RuntimeError(
            f"Groq API returned HTTP {exc.response.status_code}."
        ) from exc

    except httpx.RequestError as exc:
        raise RuntimeError(
            "Unable to connect to the configured Groq API."
        ) from exc

    try:
        payload = response.json()
    except ValueError as exc:
        raise RuntimeError(
            "Groq returned an invalid JSON response."
        ) from exc

    if not isinstance(payload, dict):
        raise RuntimeError("Groq returned an invalid response.")

    choices = payload.get("choices")

    if not isinstance(choices, list) or not choices:
        raise RuntimeError("Groq returned no response choices.")

    choice = choices[0]

    if not isinstance(choice, dict):
        raise RuntimeError("Groq returned an invalid response choice.")

    message = choice.get("message")

    if not isinstance(message, dict):
        raise RuntimeError("Groq returned an invalid message.")

    content = message.get("content")

    if isinstance(content, list):
        content = "\\n".join(
            part.get("text", "")
            for part in content
            if isinstance(part, dict)
            and isinstance(part.get("text"), str)
        )

    if not isinstance(content, str) or not content.strip():
        raise RuntimeError("Groq returned an empty response.")

    return content.strip()


def generate_ai_response(
    system_prompt: str,
    user_prompt: str,
    response_format: dict[str, Any] | str | None = None,
) -> str:
    if not isinstance(system_prompt, str) or not system_prompt.strip():
        raise ValueError("System prompt cannot be empty.")

    if not isinstance(user_prompt, str) or not user_prompt.strip():
        raise ValueError("User prompt cannot be empty.")

    if settings.ai_provider == "groq":
        return _generate_groq_response(
            system_prompt,
            user_prompt,
            response_format,
        )

    if settings.ai_provider == "gemini":
        return _generate_gemini_response(
            system_prompt,
            user_prompt,
            response_format,
        )

    return _generate_ollama_response(
        system_prompt,
        user_prompt,
        response_format,
    )
