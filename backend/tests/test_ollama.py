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
