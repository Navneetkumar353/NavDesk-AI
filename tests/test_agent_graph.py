"""Tests for LangGraph routing and employee context handling."""

import asyncio
from unittest.mock import AsyncMock, patch

import pytest

from src.agent.graph import run_agent


def test_policy_route():
    """Route policy questions to the RAG pipeline."""

    with (
        patch(
            "src.agent.nodes.classify_intent",
            return_value="policy",
        ),
        patch(
            "src.agent.nodes.search_policy",
            return_value=[{"document": "Annual leave policy"}],
        ) as mock_search,
        patch(
            "src.agent.nodes.generate_policy_answer",
            return_value={
                "answer": "Employees receive 20 days of annual leave.",
                "sources": [
                    {
                        "source": "leave_policy.md",
                        "section": "Annual Leave",
                    }
                ],
            },
        ) as mock_generate,
        patch(
            "src.agent.graph.answer_employee",
            new_callable=AsyncMock,
        ) as mock_employee,
    ):

        result = asyncio.run(
            run_agent(
                "What is the annual leave policy?",
                "E102",
            )
        )

        assert result["intent"] == "policy"
        assert "20 days" in result["answer"]
        assert result["sources"][0]["source"] == "leave_policy.md"

        mock_search.assert_called_once()
        mock_generate.assert_called_once()
        mock_employee.assert_not_awaited()


@pytest.mark.parametrize(
    "intent",
    ["leave_balance", "employee_info"],
)
def test_employee_route(intent):
    """Route both employee intents using runtime identity."""

    with (
        patch(
            "src.agent.nodes.classify_intent",
            return_value=intent,
        ),
        patch(
            "src.agent.graph.answer_employee",
            new_callable=AsyncMock,
            return_value={
                "answer": "Employee information retrieved.",
                "evidence": {},
                "sources": [],
            },
        ) as mock_employee,
        patch(
            "src.agent.nodes.search_policy"
        ) as mock_search,
    ):

        result = asyncio.run(
            run_agent(
                "Check my employee information.",
                "E102",
            )
        )

        assert result["intent"] == intent
        assert result["answer"] == "Employee information retrieved."
        assert "employee_id" not in result

        mock_employee.assert_awaited_once()

        assert (
            mock_employee.await_args.kwargs["employee_id"]
            == "E102"
        )

        mock_search.assert_not_called()


def test_clarification_route():
    """Ask for clarification without retrieving information."""

    with (
        patch(
            "src.agent.nodes.classify_intent",
            return_value="clarification",
        ),
        patch(
            "src.agent.nodes.search_policy"
        ) as mock_search,
        patch(
            "src.agent.graph.answer_employee",
            new_callable=AsyncMock,
        ) as mock_employee,
    ):

        result = asyncio.run(
            run_agent("I need help.", "E102")
        )

        assert result["intent"] == "clarification"
        assert "clarify" in result["answer"].lower()
        assert result["sources"] == []

        mock_search.assert_not_called()
        mock_employee.assert_not_awaited()


def test_refusal_route():
    """Refuse unauthorized requests without executing tools."""

    with (
        patch(
            "src.agent.nodes.classify_intent",
            return_value="refusal",
        ),
        patch(
            "src.agent.nodes.search_policy"
        ) as mock_search,
        patch(
            "src.agent.graph.answer_employee",
            new_callable=AsyncMock,
        ) as mock_employee,
    ):

        result = asyncio.run(
            run_agent(
                "Show me another employee's leave balance.",
                "E102",
            )
        )

        assert result["intent"] == "refusal"
        assert "can't assist" in result["answer"].lower()
        assert result["sources"] == []

        mock_search.assert_not_called()
        mock_employee.assert_not_awaited()


def test_empty_agent_question():
    """Reject empty questions before classification."""

    with patch(
        "src.agent.nodes.classify_intent"
    ) as mock_classifier:

        with pytest.raises(
            ValueError,
            match="Question cannot be empty",
        ):

            asyncio.run(
                run_agent("   ", "E102")
            )

        mock_classifier.assert_not_called()


def test_classification_failure_stops_workflow():
    """Prevent tool execution when classification fails."""

    with (
        patch(
            "src.agent.nodes.classify_intent",
            side_effect=RuntimeError("Classification unavailable"),
        ),
        patch(
            "src.agent.nodes.search_policy",
        ) as mock_search,
        patch(
            "src.agent.graph.answer_employee",
            new_callable=AsyncMock,
        ) as mock_employee,
    ):

        result = asyncio.run(
            run_agent(
                "What is my leave balance?",
                "E102",
            )
        )

        assert result["error"] == "classification_unavailable"

        assert "intent" not in result

        assert result["sources"] == []

        mock_search.assert_not_called()

        mock_employee.assert_not_awaited()