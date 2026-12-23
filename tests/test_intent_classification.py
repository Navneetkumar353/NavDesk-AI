"""Unit tests for helpdesk intent classification."""

from unittest.mock import patch

import pytest
from pydantic import ValidationError

from src import config
from src.guardrails.input import (
    IntentClassification,
    classify_intent,
)


@pytest.mark.parametrize(
    "intent",
    [
        "policy",
        "leave_balance",
        "employee_info",
        "support_ticket",
        "clarification",
        "refusal",
    ],
)


def test_supported_intents(intent):
    """Accept all supported classification categories."""

    result = IntentClassification(intent=intent)

    assert result.intent == intent


def test_unsupported_intent():
    """Reject categories outside the supported vocabulary."""

    with pytest.raises(ValidationError):
        IntentClassification(intent="salary_information")


@pytest.mark.parametrize("question", ["", "   ", None])
def test_invalid_question(question):
    """Reject invalid input before making an API request."""

    with patch("src.guardrails.input.OpenAI") as mock_client:

        with pytest.raises(ValueError, match="Question cannot be empty"):
            classify_intent(question)

        mock_client.assert_not_called()


def test_classify_intent(monkeypatch):
    """Return the validated classification from the model."""

    monkeypatch.setattr(config, "OPENAI_API_KEY", "test_key")
    monkeypatch.setattr(config, "OPENAI_MODEL", "test_model")

    with patch("src.guardrails.input.OpenAI") as mock_client:

        client = mock_client.return_value

        client.responses.parse.return_value.output_parsed = (
            IntentClassification(intent="leave_balance")
        )

        result = classify_intent(
            "How much annual leave do I have remaining?"
        )

        assert result == "leave_balance"

        client.responses.parse.assert_called_once()

        arguments = client.responses.parse.call_args.kwargs

        assert arguments["text_format"] is IntentClassification
        assert arguments["store"] is False


def test_missing_classification(monkeypatch):
    """Handle an unusable structured response."""

    monkeypatch.setattr(config, "OPENAI_API_KEY", "test_key")
    monkeypatch.setattr(config, "OPENAI_MODEL", "test_model")

    with patch("src.guardrails.input.OpenAI") as mock_client:

        client = mock_client.return_value

        client.responses.parse.return_value.output_parsed = None

        with pytest.raises(RuntimeError, match="usable intent"):
            classify_intent("What is my department?")


def test_missing_api_key(monkeypatch):
    """Reject missing OpenAI credentials."""

    monkeypatch.setattr(config, "OPENAI_API_KEY", None)

    with pytest.raises(ValueError, match="OPENAI_API_KEY"):
        classify_intent("What is my leave balance?")


def test_missing_model(monkeypatch):
    """Reject missing model configuration."""

    monkeypatch.setattr(config, "OPENAI_API_KEY", "test_key")
    monkeypatch.setattr(config, "OPENAI_MODEL", None)

    with pytest.raises(ValueError, match="OPENAI_MODEL"):
        classify_intent("What is my leave balance?")