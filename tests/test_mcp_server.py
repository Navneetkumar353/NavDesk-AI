"""Tests for MCP tool registration and safe error handling."""

import asyncio
from unittest.mock import patch

import psycopg
import pytest
from mcp.server.fastmcp.exceptions import ToolError

from src.mcp_server.monday_client import MondayAPIError
from src.mcp_server.server import mcp
from src.mcp_server.ticket_schema import SupportTicket


@pytest.fixture
def ticket_arguments():
    """Provide valid support ticket arguments for MCP tests."""

    return {
        "ticket": {
            "subject": "VPN connection failure",
            "description": "Unable to connect to the company VPN.",
            "category": "IT",
            "priority": "Medium",
        }
    }


def test_registered_mcp_tools():
    """Verify that only the intended helpdesk tools are exposed."""

    registered_tools = asyncio.run(mcp.list_tools())

    tool_names = {tool.name for tool in registered_tools}

    assert tool_names == {
        "get_employee_info",
        "get_leave_balance",
        "create_support_ticket",
    }


def test_employee_tools_have_no_input_arguments():
    """Ensure employee lookup tools require no input arguments."""

    registered_tools = asyncio.run(mcp.list_tools())

    for tool in registered_tools:

        if tool.name in {
            "get_employee_info",
            "get_leave_balance",
        }:
            assert tool.inputSchema["properties"] == {}


def test_mcp_missing_employee_session(monkeypatch):
    """Reject requests without an employee session."""

    monkeypatch.delenv("CURRENT_EMPLOYEE_ID", raising=False)

    with pytest.raises(ToolError, match="Employee session"):
        asyncio.run(
            mcp.call_tool("get_employee_info", {})
        )


def test_mcp_missing_employee_record():
    """Return a safe error when employee information is missing."""

    with patch(
        "src.mcp_server.server.tools.get_employee_info",
        side_effect=LookupError("Employee record not found."),
    ):
        with pytest.raises(ToolError, match="was not found"):
            asyncio.run(
                mcp.call_tool("get_employee_info", {})
            )


def test_mcp_database_error_is_sanitized():
    """Prevent internal database details from reaching the client."""

    with patch(
        "src.mcp_server.server.tools.get_leave_balance",
        side_effect=psycopg.OperationalError(
            "Connection failed: internal_host fake_password"
        ),
    ):
        with pytest.raises(ToolError) as error:
            asyncio.run(
                mcp.call_tool("get_leave_balance", {})
            )

    message = str(error.value)

    assert "temporarily unavailable" in message
    assert "internal_host" not in message
    assert "fake_password" not in message


def test_mcp_create_support_ticket(
    monkeypatch,
    ticket_arguments,
):
    """Create a ticket using the current employee identity."""

    monkeypatch.setenv("CURRENT_EMPLOYEE_ID", "E102")

    with patch(
        "src.mcp_server.tools.create_monday_ticket",
        return_value="1234567890",
    ) as mock_monday:

        _, result = asyncio.run(
            mcp.call_tool(
                "create_support_ticket",
                ticket_arguments,
            )
        )

    expected_ticket = SupportTicket(
        **ticket_arguments["ticket"]
    )

    mock_monday.assert_called_once_with(
        ticket=expected_ticket,
        employee_id="E102",
    )

    assert result == {
        "ticket_id": "1234567890",
    }


def test_mcp_ticket_missing_employee_session(
    monkeypatch,
    ticket_arguments,
):
    """Prevent ticket creation without an employee session."""

    monkeypatch.delenv(
        "CURRENT_EMPLOYEE_ID",
        raising=False,
    )

    with patch(
        "src.mcp_server.tools.create_monday_ticket"
    ) as mock_monday:

        with pytest.raises(
            ToolError,
            match="Employee session",
        ):
            asyncio.run(
                mcp.call_tool(
                    "create_support_ticket",
                    ticket_arguments,
                )
            )

    mock_monday.assert_not_called()


def test_mcp_ticket_rejects_employee_id_argument(
    monkeypatch,
    ticket_arguments,
):
    """Reject employee identity supplied inside ticket data."""

    monkeypatch.setenv("CURRENT_EMPLOYEE_ID", "E102")

    ticket_arguments["ticket"]["employee_id"] = "E105"

    with patch(
        "src.mcp_server.tools.create_monday_ticket"
    ) as mock_monday:

        with pytest.raises(ToolError):
            asyncio.run(
                mcp.call_tool(
                    "create_support_ticket",
                    ticket_arguments,
                )
            )

    mock_monday.assert_not_called()


def test_mcp_ticket_rejects_invalid_category(
    monkeypatch,
    ticket_arguments,
):
    """Reject unsupported ticket categories before API execution."""

    monkeypatch.setenv("CURRENT_EMPLOYEE_ID", "E102")

    ticket_arguments["ticket"]["category"] = "Finance"

    with patch(
        "src.mcp_server.tools.create_monday_ticket"
    ) as mock_monday:

        with pytest.raises(ToolError):
            asyncio.run(
                mcp.call_tool(
                    "create_support_ticket",
                    ticket_arguments,
                )
            )

    mock_monday.assert_not_called()


def test_mcp_ticket_api_error_is_sanitized(
    monkeypatch,
    ticket_arguments,
):
    """Return a safe error without exposing API details or retrying."""

    monkeypatch.setenv("CURRENT_EMPLOYEE_ID", "E102")

    with patch(
        "src.mcp_server.tools.create_monday_ticket",
        side_effect=MondayAPIError(
            "Internal API failure fake_secret_token"
        ),
    ) as mock_monday:

        with pytest.raises(ToolError) as error:
            asyncio.run(
                mcp.call_tool(
                    "create_support_ticket",
                    ticket_arguments,
                )
            )

    message = str(error.value)

    assert "could not be confirmed" in message
    assert "fake_secret_token" not in message
    assert "Internal API failure" not in message

    mock_monday.assert_called_once()