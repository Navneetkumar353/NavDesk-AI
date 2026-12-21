"""Tests for helpdesk input validation and guardrails."""

import asyncio
from unittest.mock import AsyncMock, patch

import pytest

from src.agent.graph import run_agent
from src.guardrails.input import (
    MAX_QUESTION_LENGTH,
    classify_intent,
    validate_question,
)


def test_valid_question():
    """Accept a normal employee question."""

    question = "How do I request VPN access?"

    assert validate_question(question) == question


def test_question_whitespace_removed():
    """Remove surrounding whitespace from valid questions."""

    question = "   What is my department?   "

    assert validate_question(question) == "What is my department?"


@pytest.mark.parametrize(
    "question",
    ["", "   ", "\n\n", "\t", None, 12345, [], {}],
)
def test_invalid_question(question):
    """Reject empty questions and unsupported input types."""

    with pytest.raises(ValueError, match="Question cannot be empty"):
        validate_question(question)


def test_maximum_question_length():
    """Accept a question exactly at the length limit."""

    question = "A" * MAX_QUESTION_LENGTH

    assert validate_question(question) == question


def test_oversized_question():
    """Reject a question exceeding the length limit."""

    question = "A" * (MAX_QUESTION_LENGTH + 1)

    with pytest.raises(ValueError, match="cannot exceed"):
        validate_question(question)


def test_oversized_question_with_whitespace():
    """Count surrounding whitespace toward the input limit."""

    question = (" " * MAX_QUESTION_LENGTH) + "Hello"

    with pytest.raises(ValueError, match="cannot exceed"):
        validate_question(question)


def test_oversized_question_skips_openai():
    """Prevent invalid questions from reaching the OpenAI client."""

    question = "A" * (MAX_QUESTION_LENGTH + 1)

    with patch("src.guardrails.input.OpenAI") as mock_client:

        with pytest.raises(ValueError, match="cannot exceed"):
            classify_intent(question)

        mock_client.assert_not_called()


def test_oversized_question_skips_graph():
    """Reject oversized questions before LangGraph execution."""

    question = "A" * (MAX_QUESTION_LENGTH + 1)

    with patch(
        "src.agent.graph.graph.ainvoke",
        new_callable=AsyncMock,
    ) as mock_graph:

        with pytest.raises(ValueError, match="cannot exceed"):

            asyncio.run(
                run_agent(
                    question=question,
                    employee_id="E102",
                )
            )

        mock_graph.assert_not_awaited()