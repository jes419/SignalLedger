from unittest.mock import Mock

import httpx
import pytest

from backend.app.services import ollama


def make_response(payload):
    response = Mock()
    response.raise_for_status.return_value = None
    response.json.return_value = payload
    return response


def test_generate_ai_response_success(monkeypatch):
    response = make_response({
        "message": {
            "content": '{"summary": "Evidence reviewed"}'
        }
    })
    post = Mock(return_value=response)
    monkeypatch.setattr(ollama.httpx, "post", post)

    result = ollama.generate_ai_response(
        system_prompt="Analyze the evidence.",
        user_prompt="Review the market data.",
        response_format={"type": "object"},
    )

    assert result == '{"summary": "Evidence reviewed"}'

    args, kwargs = post.call_args
    assert args[0] == f"{ollama.OLLAMA_BASE_URL}/api/chat"
    assert kwargs["json"]["model"] == ollama.OLLAMA_MODEL
    assert kwargs["json"]["stream"] is False
    assert kwargs["json"]["think"] is False
    assert kwargs["json"]["format"] == {"type": "object"}
    assert kwargs["timeout"] == 240.0


@pytest.mark.parametrize(
    ("system_prompt", "user_prompt", "expected"),
    [
        ("", "Review data.", "System prompt cannot be empty."),
        ("   ", "Review data.", "System prompt cannot be empty."),
        ("Analyze data.", "", "User prompt cannot be empty."),
    ],
)
def test_rejects_empty_prompts(system_prompt, user_prompt, expected):
    with pytest.raises(ValueError, match=expected):
        ollama.generate_ai_response(system_prompt, user_prompt)


def test_handles_http_status_error(monkeypatch):
    request = httpx.Request(
        "POST",
        f"{ollama.OLLAMA_BASE_URL}/api/chat",
    )
    response = httpx.Response(503, request=request)
    error = httpx.HTTPStatusError(
        "Service unavailable",
        request=request,
        response=response,
    )
    post = Mock(side_effect=error)
    monkeypatch.setattr(ollama.httpx, "post", post)

    with pytest.raises(RuntimeError, match="HTTP 503"):
        ollama.generate_ai_response("Analyze.", "Review.")


def test_handles_connection_error(monkeypatch):
    request = httpx.Request(
        "POST",
        f"{ollama.OLLAMA_BASE_URL}/api/chat",
    )
    post = Mock(
        side_effect=httpx.RequestError(
            "Connection unavailable",
            request=request,
        )
    )
    monkeypatch.setattr(ollama.httpx, "post", post)

    with pytest.raises(RuntimeError, match="configured Ollama service"):
        ollama.generate_ai_response("Analyze.", "Review.")


def test_handles_invalid_json(monkeypatch):
    response = make_response(None)
    response.json.side_effect = ValueError("Invalid JSON")
    monkeypatch.setattr(
        ollama.httpx,
        "post",
        Mock(return_value=response),
    )

    with pytest.raises(RuntimeError, match="invalid JSON"):
        ollama.generate_ai_response("Analyze.", "Review.")


@pytest.mark.parametrize(
    ("payload", "expected"),
    [
        ([], "invalid response"),
        ({}, "valid message"),
        ({"message": {"content": "   "}}, "empty response"),
    ],
)
def test_rejects_invalid_ai_response(payload, expected, monkeypatch):
    response = make_response(payload)
    monkeypatch.setattr(
        ollama.httpx,
        "post",
        Mock(return_value=response),
    )

    with pytest.raises(RuntimeError, match=expected):
        ollama.generate_ai_response("Analyze.", "Review.")


from types import SimpleNamespace

from pydantic import SecretStr


def configure_gemini(monkeypatch, api_key="test-gemini-key", model="gemini-test-model"):
    monkeypatch.setattr(
        ollama,
        "settings",
        SimpleNamespace(
            ai_provider="gemini",
            gemini_api_key=SecretStr(api_key) if api_key else None,
            gemini_model=model,
        ),
    )


def test_generate_gemini_response_success(monkeypatch):
    configure_gemini(monkeypatch)
    response = make_response({
        "candidates": [
            {
                "content": {
                    "parts": [
                        {"text": '{"summary": "Evidence reviewed"}'}
                    ]
                }
            }
        ]
    })
    post = Mock(return_value=response)
    monkeypatch.setattr(ollama.httpx, "post", post)

    result = ollama.generate_ai_response(
        system_prompt="Analyze the evidence.",
        user_prompt="Review the market data.",
        response_format={"type": "object"},
    )

    assert result == '{"summary": "Evidence reviewed"}'

    args, kwargs = post.call_args
    assert args[0] == (
        "https://generativelanguage.googleapis.com/v1beta/"
        "models/gemini-test-model:generateContent"
    )
    assert kwargs["headers"]["x-goog-api-key"] == "test-gemini-key"
    assert kwargs["json"]["systemInstruction"]["parts"][0]["text"] == (
        "Analyze the evidence."
    )
    assert kwargs["json"]["contents"][0]["parts"][0]["text"] == (
        "Review the market data."
    )
    assert (
        kwargs["json"]["generationConfig"]["responseMimeType"]
        == "application/json"
    )
    assert kwargs["timeout"] == 240.0


def test_gemini_rejects_missing_api_key(monkeypatch):
    configure_gemini(monkeypatch, api_key=None)
    post = Mock()
    monkeypatch.setattr(ollama.httpx, "post", post)

    with pytest.raises(RuntimeError, match="API key is not configured"):
        ollama.generate_ai_response("Analyze.", "Review.")

    post.assert_not_called()


def test_gemini_rejects_missing_model(monkeypatch):
    configure_gemini(monkeypatch, model=None)
    post = Mock()
    monkeypatch.setattr(ollama.httpx, "post", post)

    with pytest.raises(RuntimeError, match="model is not configured"):
        ollama.generate_ai_response("Analyze.", "Review.")

    post.assert_not_called()


def test_gemini_handles_http_status_error(monkeypatch):
    configure_gemini(monkeypatch)
    request = httpx.Request(
        "POST",
        "https://generativelanguage.googleapis.com/v1beta/models/gemini-test-model:generateContent",
    )
    response = httpx.Response(429, request=request)
    error = httpx.HTTPStatusError(
        "Rate limit",
        request=request,
        response=response,
    )
    monkeypatch.setattr(
        ollama.httpx,
        "post",
        Mock(side_effect=error),
    )

    with pytest.raises(RuntimeError, match="Gemini API returned HTTP 429"):
        ollama.generate_ai_response("Analyze.", "Review.")


def test_gemini_handles_connection_error(monkeypatch):
    configure_gemini(monkeypatch)
    request = httpx.Request(
        "POST",
        "https://generativelanguage.googleapis.com/v1beta/models/gemini-test-model:generateContent",
    )
    monkeypatch.setattr(
        ollama.httpx,
        "post",
        Mock(
            side_effect=httpx.RequestError(
                "Connection unavailable",
                request=request,
            )
        ),
    )

    with pytest.raises(RuntimeError, match="configured Gemini API"):
        ollama.generate_ai_response("Analyze.", "Review.")


def test_gemini_handles_invalid_json(monkeypatch):
    configure_gemini(monkeypatch)
    response = make_response(None)
    response.json.side_effect = ValueError("Invalid JSON")
    monkeypatch.setattr(
        ollama.httpx,
        "post",
        Mock(return_value=response),
    )

    with pytest.raises(RuntimeError, match="invalid JSON"):
        ollama.generate_ai_response("Analyze.", "Review.")


@pytest.mark.parametrize(
    ("payload", "expected"),
    [
        ({}, "no response candidates"),
        ({"candidates": [{}]}, "invalid content object"),
        (
            {"candidates": [{"content": {"parts": []}}]},
            "empty response",
        ),
    ],
)
def test_gemini_rejects_invalid_responses(payload, expected, monkeypatch):
    configure_gemini(monkeypatch)
    response = make_response(payload)
    monkeypatch.setattr(
        ollama.httpx,
        "post",
        Mock(return_value=response),
    )

    with pytest.raises(RuntimeError, match=expected):
        ollama.generate_ai_response("Analyze.", "Review.")


def configure_groq(monkeypatch, api_key="test-groq-key", model="openai/gpt-oss-20b"):
    monkeypatch.setattr(
        ollama,
        "settings",
        SimpleNamespace(
            ai_provider="groq",
            groq_api_key=SecretStr(api_key) if api_key else None,
            groq_model=model,
        ),
    )


def test_generate_groq_response_success(monkeypatch):
    configure_groq(monkeypatch)
    response = make_response({
        "choices": [
            {
                "message": {
                    "content": '{"status": "ok"}'
                },
                "finish_reason": "stop",
            }
        ]
    })
    post = Mock(return_value=response)
    monkeypatch.setattr(ollama.httpx, "post", post)

    result = ollama.generate_ai_response(
        system_prompt="Analyze the evidence.",
        user_prompt="Review the market data.",
        response_format={"type": "object"},
    )

    assert result == '{"status": "ok"}'

    args, kwargs = post.call_args
    assert args[0] == "https://api.groq.com/openai/v1/chat/completions"
    assert kwargs["headers"]["Authorization"] == "Bearer test-groq-key"
    assert kwargs["json"]["model"] == "openai/gpt-oss-20b"
    response_format = kwargs["json"]["response_format"]
    assert response_format["type"] == "json_schema"
    assert response_format["json_schema"]["name"] == "signalledger_analysis"
    assert response_format["json_schema"]["strict"] is True
    assert response_format["json_schema"]["schema"]["additionalProperties"] is False
    assert kwargs["json"]["max_completion_tokens"] == 1500
    assert kwargs["timeout"] == 240.0



def test_prepare_groq_json_schema_applies_strict_rules_recursively():
    schema = {
        "type": "object",
        "properties": {
            "summary": {
                "type": "string",
                "maxLength": 2000,
            },
            "findings": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "title": {"type": "string"},
                        "explanation": {"type": "string"},
                    },
                    "required": ["title", "explanation"],
                },
            },
        },
        "required": ["summary", "findings"],
    }

    prepared = ollama._prepare_groq_json_schema(schema)

    assert prepared["additionalProperties"] is False
    assert prepared["required"] == ["summary", "findings"]

    finding_schema = prepared["properties"]["findings"]["items"]
    assert finding_schema["additionalProperties"] is False
    assert finding_schema["required"] == ["title", "explanation"]

    assert "maxLength" not in prepared["properties"]["summary"]
    assert "maxLength" in schema["properties"]["summary"]

def test_groq_rejects_missing_api_key(monkeypatch):
    configure_groq(monkeypatch, api_key=None)
    post = Mock()
    monkeypatch.setattr(ollama.httpx, "post", post)

    with pytest.raises(RuntimeError, match="API key is not configured"):
        ollama.generate_ai_response("Analyze.", "Review.")

    post.assert_not_called()


def test_groq_rejects_missing_model(monkeypatch):
    configure_groq(monkeypatch, model=None)
    post = Mock()
    monkeypatch.setattr(ollama.httpx, "post", post)

    with pytest.raises(RuntimeError, match="model is not configured"):
        ollama.generate_ai_response("Analyze.", "Review.")

    post.assert_not_called()


def test_groq_handles_http_status_error(monkeypatch):
    configure_groq(monkeypatch)
    request = httpx.Request(
        "POST",
        "https://api.groq.com/openai/v1/chat/completions",
    )
    response = httpx.Response(
        429,
        request=request,
        json={"error": {"message": "Rate limit reached."}},
    )
    error = httpx.HTTPStatusError(
        "Rate limit",
        request=request,
        response=response,
    )
    monkeypatch.setattr(
        ollama.httpx,
        "post",
        Mock(side_effect=error),
    )

    with pytest.raises(
        RuntimeError,
        match="Groq API returned HTTP 429: Rate limit reached",
    ):
        ollama.generate_ai_response("Analyze.", "Review.")


def test_groq_handles_connection_error(monkeypatch):
    configure_groq(monkeypatch)
    request = httpx.Request(
        "POST",
        "https://api.groq.com/openai/v1/chat/completions",
    )
    monkeypatch.setattr(
        ollama.httpx,
        "post",
        Mock(
            side_effect=httpx.RequestError(
                "Connection unavailable",
                request=request,
            )
        ),
    )

    with pytest.raises(RuntimeError, match="configured Groq API"):
        ollama.generate_ai_response("Analyze.", "Review.")


def test_groq_handles_invalid_json(monkeypatch):
    configure_groq(monkeypatch)
    response = make_response(None)
    response.json.side_effect = ValueError("Invalid JSON")
    monkeypatch.setattr(
        ollama.httpx,
        "post",
        Mock(return_value=response),
    )

    with pytest.raises(RuntimeError, match="invalid JSON"):
        ollama.generate_ai_response("Analyze.", "Review.")


@pytest.mark.parametrize(
    ("payload", "expected"),
    [
        ({}, "no response choices"),
        ({"choices": [{}]}, "invalid message"),
        (
            {"choices": [{"message": {"content": ""}}]},
            "empty response",
        ),
    ],
)
def test_groq_rejects_invalid_responses(payload, expected, monkeypatch):
    configure_groq(monkeypatch)
    response = make_response(payload)
    monkeypatch.setattr(
        ollama.httpx,
        "post",
        Mock(return_value=response),
    )

    with pytest.raises(RuntimeError, match=expected):
        ollama.generate_ai_response("Analyze.", "Review.")
