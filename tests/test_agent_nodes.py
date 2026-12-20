"""Unit tests for helpdesk agent workflow nodes."""

from unittest.mock import patch

import pytest

from src.agent.nodes import answer_policy, classify_question
from src.rag.generation import FALLBACK_ANSWER


def test_classify_question():
    """Return the classified intent as a state update."""

    state = {
        "question": "What is my remaining annual leave?"
    }

    with patch(
        "src.agent.nodes.classify_intent",
        return_value="leave_balance",
    ) as mock_classifier:

        result = classify_question(state)

        assert result == {
            "intent": "leave_balance"
        }

        mock_classifier.assert_called_once_with(
            state["question"]
        )


def test_answer_policy():
    """Return retrieved evidence, grounded answer and citations."""

    state = {
        "question": "How many vacation days do employees get?",
        "intent": "policy",
    }

    chunks = [
        {
            "document": "Employees receive 20 annual leave days.",
            "metadata": {
                "source": "leave_policy.md",
                "section": "Annual Leave",
            },
            "similarity": 0.85,
        }
    ]

    generated_result = {
        "answer": "Employees receive 20 annual leave days.",
        "sources": [
            {
                "source": "leave_policy.md",
                "section": "Annual Leave",
            }
        ],
    }

    with (
        patch(
            "src.agent.nodes.search_policy",
            return_value=chunks,
        ) as mock_search,
        patch(
            "src.agent.nodes.generate_policy_answer",
            return_value=generated_result,
        ) as mock_generate,
    ):

        result = answer_policy(state)

        assert result["evidence"] == chunks
        assert result["answer"] == generated_result["answer"]
        assert result["sources"] == generated_result["sources"]

        mock_search.assert_called_once_with(
            state["question"]
        )

        mock_generate.assert_called_once_with(
            state["question"],
            chunks,
        )


def test_policy_abstention():
    """Preserve the fallback answer when evidence is insufficient."""

    state = {
        "question": "What is the international relocation allowance?",
        "intent": "policy",
    }

    chunks = [
        {
            "document": "Professional development allowance details.",
            "metadata": {
                "source": "employee_benefits.md",
                "section": "Professional Development Allowance",
            },
            "similarity": 0.41,
        }
    ]

    with (
        patch(
            "src.agent.nodes.search_policy",
            return_value=chunks,
        ),
        patch(
            "src.agent.nodes.generate_policy_answer",
            return_value={
                "answer": FALLBACK_ANSWER,
                "sources": [],
            },
        ),
    ):

        result = answer_policy(state)

        assert result["answer"] == FALLBACK_ANSWER
        assert result["sources"] == []
        assert result["evidence"] == chunks


def test_policy_retrieval_failure():
    """Keep retrieval failures separate from unsupported questions."""

    state = {
        "question": "What is the annual leave policy?",
        "intent": "policy",
    }

    with (
        patch(
            "src.agent.nodes.search_policy",
            side_effect=RuntimeError("Policy search unavailable."),
        ),
        patch(
            "src.agent.nodes.generate_policy_answer",
        ) as mock_generate,
    ):

        with pytest.raises(
            RuntimeError,
            match="Policy search unavailable",
        ):
            answer_policy(state)

        mock_generate.assert_not_called()