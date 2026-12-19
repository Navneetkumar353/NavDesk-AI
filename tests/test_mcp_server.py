"""Tests for MCP tool registration and safe error handling."""

import asyncio
from unittest.mock import patch

import psycopg
import pytest
from mcp.server.fastmcp.exceptions import ToolError

from src.mcp_server.server import mcp


def test_registered_mcp_tools():
    """Verify that only the intended employee tools are exposed."""

    registered_tools = asyncio.run(mcp.list_tools())

    tool_names = {tool.name for tool in registered_tools}

    assert tool_names == {
        "get_employee_info",
        "get_leave_balance",
    }


def test_employee_tools_have_no_input_arguments():
    """Ensure that employee identity is not a tool argument."""

    registered_tools = asyncio.run(mcp.list_tools())

    for tool in registered_tools:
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