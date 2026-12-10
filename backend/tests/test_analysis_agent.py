import pytest

from backend.app.agents import analysis_agent


VALID_RESPONSE = """{
    "summary": "Integrity review completed.",
    "findings": [
        {
            "category": "data_quality",
            "severity": "low",
            "title": "Data quality requires review",
            "explanation": "The supplied statuses indicate a data quality condition requiring review.",
            "evidence": []
        }
    ],
    "limitations": []
}"""

INVALID_FINDING_RESPONSE = """{
    "summary": "Integrity review completed.",
    "findings": [
        {
            "category": "data_quality",
            "severity": "low",
            "evidence": []
        }
    ],
    "limitations": []
}"""


def test_ai_analysis_retries_when_finding_fields_are_missing(monkeypatch):
    responses = [INVALID_FINDING_RESPONSE, VALID_RESPONSE]
    prompts = []

    def fake_generate_ai_response(**kwargs):
        prompts.append(kwargs["user_prompt"])
        return responses.pop(0)

    monkeypatch.setattr(
        analysis_agent,
        "generate_ai_response",
        fake_generate_ai_response,
    )

    result = analysis_agent._generate_validated_ai_content(
        system_prompt="Analyze the evidence.",
        user_prompt="Review the market data.",
    )

    assert result.findings[0].title == "Data quality requires review"
    assert len(prompts) == 2
    assert "previous response failed" in prompts[1].lower()
    assert "title" in prompts[1]
    assert "explanation" in prompts[1]


def test_ai_analysis_retries_after_malformed_json(monkeypatch):
    responses = ["This is not valid JSON.", VALID_RESPONSE]
    calls = []

    def fake_generate_ai_response(**kwargs):
        calls.append(kwargs)
        return responses.pop(0)

    monkeypatch.setattr(
        analysis_agent,
        "generate_ai_response",
        fake_generate_ai_response,
    )

    result = analysis_agent._generate_validated_ai_content(
        system_prompt="Analyze the evidence.",
        user_prompt="Review the market data.",
    )

    assert result.summary == "Integrity review completed."
    assert len(calls) == 2


def test_ai_analysis_stops_after_maximum_attempts(monkeypatch):
    calls = []

    def fake_generate_ai_response(**kwargs):
        calls.append(kwargs)
        return INVALID_FINDING_RESPONSE

    monkeypatch.setattr(
        analysis_agent,
        "generate_ai_response",
        fake_generate_ai_response,
    )

    with pytest.raises(
        RuntimeError,
        match="after multiple attempts",
    ):
        analysis_agent._generate_validated_ai_content(
            system_prompt="Analyze the evidence.",
            user_prompt="Review the market data.",
        )

    assert len(calls) == analysis_agent.MAX_AI_RESPONSE_ATTEMPTS
    assert len(calls) == 3


def test_ai_analysis_does_not_retry_provider_errors(monkeypatch):
    calls = []

    def fake_generate_ai_response(**kwargs):
        calls.append(kwargs)
        raise RuntimeError("Groq API returned HTTP 429.")

    monkeypatch.setattr(
        analysis_agent,
        "generate_ai_response",
        fake_generate_ai_response,
    )

    with pytest.raises(RuntimeError, match="HTTP 429"):
        analysis_agent._generate_validated_ai_content(
            system_prompt="Analyze the evidence.",
            user_prompt="Review the market data.",
        )

    assert len(calls) == 1
