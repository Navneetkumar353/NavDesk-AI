"""Tests for AI ticket preparation and confirmed MCP submission."""

import asyncio
from unittest.mock import AsyncMock, patch

import pytest

from src import config
from src.agent.graph import run_agent
from src.agent.tickets import (
    TicketExtraction,
    TicketSubmissionError,
    prepare_ticket_draft,
    submit_support_ticket,
)
from src.mcp_server.ticket_schema import SupportTicket


@pytest.fixture
def ticket():
    """Provide a valid support ticket for testing."""

    return SupportTicket(
        subject="Company laptop restarting",
        description="Company laptop restarts during meetings.",
        category="IT",
        priority="Medium",
    )


@pytest.fixture
def mock_extraction(monkeypatch):
    """Mock the LLM used for ticket preparation."""

    monkeypatch.setattr(
        config,
        "OPENAI_API_KEY",
        "fake_api_key",
    )

    monkeypatch.setattr(
        config,
        "OPENAI_MODEL",
        "test-model",
    )

    with patch("src.agent.tickets.OpenAI") as mock_client:

        yield mock_client.return_value.responses.parse


@pytest.fixture
def mock_ticket_mcp():
    """Provide a mocked MCP client and session."""

    with patch(
        "src.agent.tickets.create_mcp_client"
    ) as mock_client:

        session = AsyncMock()

        connection = mock_client.return_value.session.return_value

        connection.__aenter__.return_value = session

        yield mock_client, session


def test_prepare_ticket_draft(ticket, mock_extraction):
    """Return a validated ticket from structured LLM output."""

    mock_extraction.return_value.output_parsed = TicketExtraction(
        ticket=ticket
    )

    result = prepare_ticket_draft(
        "Please raise an IT ticket for my restarting laptop."
    )

    assert result == ticket

    mock_extraction.assert_called_once()

    arguments = mock_extraction.call_args.kwargs

    assert arguments["text_format"] is TicketExtraction
    assert arguments["store"] is False


def test_prepare_ticket_insufficient_details(mock_extraction):
    """Return no draft when issue details are insufficient."""

    mock_extraction.return_value.output_parsed = TicketExtraction(
        ticket=None
    )

    result = prepare_ticket_draft(
        "Please create a support ticket."
    )

    assert result is None


def test_ticket_preparation_redacts_personal_email(mock_extraction):
    """Filter personal email addresses before and after extraction."""

    email = "employee.demo@example.com"

    mock_extraction.return_value.output_parsed = TicketExtraction(
        ticket=SupportTicket(
            subject="Unable to access email",
            description=f"Unable to access email. Contact {email}.",
            category="IT",
            priority="Medium",
        )
    )

    result = prepare_ticket_draft(
        f"Raise an IT ticket for email access. Contact {email}."
    )

    submitted_input = mock_extraction.call_args.kwargs["input"]

    assert email not in submitted_input
    assert email not in result.description
    assert "[REDACTED_EMAIL]" in result.description


def test_ticket_preparation_missing_model_response(mock_extraction):
    """Reject an unusable structured model response."""

    mock_extraction.return_value.output_parsed = None

    with pytest.raises(RuntimeError, match="usable ticket extraction"):

        prepare_ticket_draft(
            "Please create a ticket for my company laptop."
        )


def test_agent_prepares_ticket_without_submission(
    ticket,
    mock_ticket_mcp,
):
    """Prepare a ticket draft without performing an external action."""

    mock_client, session = mock_ticket_mcp

    question = "Raise a ticket because my laptop keeps restarting."

    with (
        patch(
            "src.agent.nodes.classify_intent",
            return_value="support_ticket",
        ),
        patch(
            "src.agent.nodes.prepare_ticket_draft",
            return_value=ticket,
        ) as mock_prepare,
    ):

        result = asyncio.run(
            run_agent(
                question=question,
                employee_id="E102",
            )
        )

    assert result["intent"] == "support_ticket"
    assert result["ticket_draft"] == ticket
    assert result["sources"] == []

    assert "review" in result["answer"].lower()
    assert "error" not in result

    mock_prepare.assert_called_once_with(question)

    mock_client.assert_not_called()
    session.call_tool.assert_not_awaited()


def test_agent_requests_missing_ticket_details():
    """Request clarification when the employee provides no issue."""

    with (
        patch(
            "src.agent.nodes.classify_intent",
            return_value="support_ticket",
        ),
        patch(
            "src.agent.nodes.prepare_ticket_draft",
            return_value=None,
        ),
    ):

        result = asyncio.run(
            run_agent(
                question="Please create a ticket.",
                employee_id="E102",
            )
        )

    assert result["intent"] == "support_ticket"

    assert "describe" in result["answer"].lower()

    assert "ticket_draft" not in result
    assert "error" not in result


def test_agent_ticket_preparation_failure():
    """Return a safe response when ticket extraction fails."""

    with (
        patch(
            "src.agent.nodes.classify_intent",
            return_value="support_ticket",
        ),
        patch(
            "src.agent.nodes.prepare_ticket_draft",
            side_effect=RuntimeError(
                "Internal failure fake_secret_token"
            ),
        ),
    ):

        result = asyncio.run(
            run_agent(
                question="Raise a ticket for my laptop issue.",
                employee_id="E102",
            )
        )

    assert result["error"] == "ticket_preparation_unavailable"

    assert "ticket_draft" not in result

    assert "fake_secret_token" not in result["answer"]
    assert "Internal failure" not in result["answer"]


def test_confirmed_ticket_submission(ticket, mock_ticket_mcp):
    """Submit a confirmed ticket exactly once through MCP."""

    mock_client, session = mock_ticket_mcp

    session.call_tool.return_value.isError = False

    session.call_tool.return_value.structuredContent = {
        "ticket_id": "1234567890"
    }

    result = asyncio.run(
        submit_support_ticket(
            ticket=ticket,
            employee_id="E102",
            confirmed=True,
        )
    )

    assert result == "1234567890"

    mock_client.assert_called_once_with("E102")

    session.call_tool.assert_awaited_once_with(
        "create_support_ticket",
        {
            "ticket": ticket.model_dump(),
        },
    )


@pytest.mark.parametrize(
    "confirmation",
    [False, None, "yes", 1],
)
def test_ticket_requires_explicit_confirmation(
    ticket,
    mock_ticket_mcp,
    confirmation,
):
    """Reject submissions without an explicit Boolean confirmation."""

    mock_client, session = mock_ticket_mcp

    with pytest.raises(ValueError, match="confirmation"):

        asyncio.run(
            submit_support_ticket(
                ticket=ticket,
                employee_id="E102",
                confirmed=confirmation,
            )
        )

    mock_client.assert_not_called()
    session.call_tool.assert_not_awaited()


def test_ticket_rejects_invalid_employee(ticket, mock_ticket_mcp):
    """Prevent ticket submission for an unknown employee."""

    mock_client, session = mock_ticket_mcp

    with pytest.raises(ValueError, match="Invalid employee"):

        asyncio.run(
            submit_support_ticket(
                ticket=ticket,
                employee_id="E999",
                confirmed=True,
            )
        )

    mock_client.assert_not_called()
    session.call_tool.assert_not_awaited()


def test_ticket_timeout_does_not_retry(ticket, mock_ticket_mcp):
    """Avoid automatically retrying an uncertain ticket submission."""

    _, session = mock_ticket_mcp

    session.call_tool.side_effect = TimeoutError(
        "Internal timeout fake_secret_token"
    )

    with pytest.raises(TicketSubmissionError) as error:

        asyncio.run(
            submit_support_ticket(
                ticket=ticket,
                employee_id="E102",
                confirmed=True,
            )
        )

    message = str(error.value)

    assert "could not be confirmed" in message
    assert "fake_secret_token" not in message

    session.call_tool.assert_awaited_once()


def test_ticket_mcp_error_response(ticket, mock_ticket_mcp):
    """Reject unsuccessful MCP tool responses."""

    _, session = mock_ticket_mcp

    session.call_tool.return_value.isError = True

    with pytest.raises(
        TicketSubmissionError,
        match="could not be confirmed",
    ):

        asyncio.run(
            submit_support_ticket(
                ticket=ticket,
                employee_id="E102",
                confirmed=True,
            )
        )

    session.call_tool.assert_awaited_once()


@pytest.mark.parametrize(
    "response",
    [
        None,
        {},
        [],
        {"ticket_id": None},
        {"ticket_id": ""},
        {"ticket_id": "invalid"},
        {"ticket_id": 123456},
    ],
)
def test_ticket_rejects_invalid_response(
    ticket,
    mock_ticket_mcp,
    response,
):
    """Prevent false success when ticket information is invalid."""

    _, session = mock_ticket_mcp

    session.call_tool.return_value.isError = False

    session.call_tool.return_value.structuredContent = response

    with pytest.raises(TicketSubmissionError):

        asyncio.run(
            submit_support_ticket(
                ticket=ticket,
                employee_id="E102",
                confirmed=True,
            )
        )

    session.call_tool.assert_awaited_once()