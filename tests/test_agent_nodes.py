"""Unit tests for helpdesk agent workflow nodes."""

import asyncio
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from src.agent.nodes import (
    CLASSIFICATION_UNAVAILABLE,
    EMPLOYEE_DATA_UNAVAILABLE,
    EMPLOYEE_RECORD_NOT_FOUND,
    POLICY_UNAVAILABLE,
    answer_employee,
    answer_policy,
    classify_question,
)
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
    """Return a safe response when policy retrieval fails."""

    state = {
        "question": "What is the annual leave policy?",
        "intent": "policy",
    }

    with (
        patch(
            "src.agent.nodes.search_policy",
            side_effect=RuntimeError("Internal retrieval failure"),
        ),
        patch(
            "src.agent.nodes.generate_policy_answer",
        ) as mock_generate,
    ):

        result = answer_policy(state)

        assert result["answer"] == POLICY_UNAVAILABLE

        assert result["error"] == "policy_unavailable"

        assert result["sources"] == []

        assert result["evidence"] == []

        assert "Internal retrieval failure" not in result["answer"]

        mock_generate.assert_not_called()


@pytest.fixture
def mock_mcp_session():
    """Provide a simulated MCP client session."""

    with patch(
        "src.agent.nodes.create_mcp_client"
    ) as mock_client:

        session = AsyncMock()

        mock_client.return_value.session.return_value.__aenter__.return_value = (
            session
        )

        yield session


def test_employee_leave_balance(mock_mcp_session):
    """Format the leave balance returned by MCP."""

    mock_mcp_session.call_tool.return_value = MagicMock(
        isError=False,
        structuredContent={
            "annual_remaining": 8,
            "sick_remaining": 6,
        },
    )

    state = {
        "question": "What is my leave balance?",
        "intent": "leave_balance",
    }

    result = asyncio.run(
        answer_employee(state, "E102")
    )

    assert result["evidence"] == {
        "annual_remaining": 8,
        "sick_remaining": 6,
    }

    assert "8 days of annual leave" in result["answer"]
    assert "6 days of sick leave" in result["answer"]
    assert result["sources"] == []

    mock_mcp_session.call_tool.assert_awaited_once_with(
        "get_leave_balance",
        {},
    )


def test_employee_department(mock_mcp_session):
    """Format the department returned by MCP."""

    mock_mcp_session.call_tool.return_value = MagicMock(
        isError=False,
        structuredContent={
            "department": "Data Science",
        },
    )

    state = {
        "question": "What is my department?",
        "intent": "employee_info",
    }

    result = asyncio.run(
        answer_employee(state, "E102")
    )

    assert result["answer"] == "Your department is Data Science."
    assert result["sources"] == []

    mock_mcp_session.call_tool.assert_awaited_once_with(
        "get_employee_info",
        {},
    )


def test_employee_zero_leave_balance(mock_mcp_session):
    """Treat zero remaining leave as a valid balance."""

    mock_mcp_session.call_tool.return_value = MagicMock(
        isError=False,
        structuredContent={
            "annual_remaining": 0,
            "sick_remaining": 0,
        },
    )

    state = {
        "question": "What is my leave balance?",
        "intent": "leave_balance",
    }

    result = asyncio.run(
        answer_employee(state, "E107")
    )

    assert "0 days of annual leave" in result["answer"]
    assert "0 days of sick leave" in result["answer"]


def test_employee_record_not_found(mock_mcp_session):
    """Handle an employee record that does not exist."""

    mock_mcp_session.call_tool.return_value = MagicMock(
        isError=True,
        structuredContent=None,
        content=[
            MagicMock(
                type="text",
                text="The requested employee information was not found.",
            )
        ],
    )

    state = {
        "question": "What is my department?",
        "intent": "employee_info",
    }

    result = asyncio.run(
        answer_employee(state, "E999")
    )

    assert result["answer"] == EMPLOYEE_RECORD_NOT_FOUND
    assert result["evidence"] == {}
    assert result["sources"] == []


def test_employee_database_unavailable(mock_mcp_session):
    """Return a safe response when PostgreSQL is unavailable."""

    mock_mcp_session.call_tool.return_value = MagicMock(
        isError=True,
        structuredContent=None,
        content=[
            MagicMock(
                type="text",
                text="Employee data is temporarily unavailable.",
            )
        ],
    )

    state = {
        "question": "How much leave do I have?",
        "intent": "leave_balance",
    }

    result = asyncio.run(
        answer_employee(state, "E102")
    )

    assert result["answer"] == EMPLOYEE_DATA_UNAVAILABLE
    assert result["evidence"] == {}
    assert result["sources"] == []


def test_mcp_communication_failure(mock_mcp_session):
    """Prevent internal connection errors from reaching employees."""

    mock_mcp_session.call_tool.side_effect = ConnectionError(
        "Internal connection failed: fake_password"
    )

    state = {
        "question": "What is my department?",
        "intent": "employee_info",
    }

    result = asyncio.run(
        answer_employee(state, "E102")
    )

    assert result["answer"] == EMPLOYEE_DATA_UNAVAILABLE
    assert "fake_password" not in result["answer"]
    assert result["evidence"] == {}


def test_unsupported_employee_intent():
    """Prevent unrelated intents from executing employee tools."""

    state = {
        "question": "What is the annual leave policy?",
        "intent": "policy",
    }

    with patch(
        "src.agent.nodes.create_mcp_client"
    ) as mock_client:

        with pytest.raises(
            ValueError,
            match="Unsupported employee intent",
        ):
            asyncio.run(
                answer_employee(state, "E102")
            )

        mock_client.assert_not_called()


def test_classification_service_failure():
    """Handle classification service failures safely."""

    state = {
        "question": "What is my department?"
    }

    with patch(
        "src.agent.nodes.classify_intent",
        side_effect=RuntimeError("Internal API failure"),
    ):

        result = classify_question(state)

        assert result["answer"] == CLASSIFICATION_UNAVAILABLE

        assert result["error"] == "classification_unavailable"

        assert result["sources"] == []

        assert "intent" not in result

        assert "Internal API failure" not in result["answer"]


def test_policy_generation_failure():
    """Handle answer generation failure after successful retrieval."""

    state = {
        "question": "What is the leave policy?",
        "intent": "policy",
    }

    with (
        patch(
            "src.agent.nodes.search_policy",
            return_value=[{"document": "Leave policy information"}],
        ),
        patch(
            "src.agent.nodes.generate_policy_answer",
            side_effect=RuntimeError("Internal model failure"),
        ),
    ):

        result = answer_policy(state)

        assert result["answer"] == POLICY_UNAVAILABLE

        assert result["error"] == "policy_unavailable"

        assert result["sources"] == []

        assert result["evidence"] == []