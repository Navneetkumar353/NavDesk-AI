"""Integration tests for MCP communication and employee isolation."""

import asyncio
import json
import os

import pytest

from src.mcp_client import create_mcp_client, get_mcp_tools


pytestmark = pytest.mark.skipif(
    os.getenv("RUN_MCP_INTEGRATION") != "1",
    reason="Set RUN_MCP_INTEGRATION=1 to run MCP integration tests.",
)


def test_employee_information_and_leave_balance():
    """MCP-01: Retrieve the correct information for employee E102."""

    async def run_test():

        async with get_mcp_tools("E102") as tools:

            tool_map = {tool.name: tool for tool in tools}

            employee_result = await tool_map[
                "get_employee_info"
            ].ainvoke({})

            leave_result = await tool_map[
                "get_leave_balance"
            ].ainvoke({})

            employee_data = json.loads(employee_result[0]["text"])
            leave_data = json.loads(leave_result[0]["text"])

            assert employee_data == {
                "department": "Data Science"
            }

            assert leave_data == {
                "annual_remaining": 8,
                "sick_remaining": 6,
            }

    asyncio.run(run_test())


def test_employee_session_isolation():
    """MCP-02: Keep separate employee sessions isolated."""

    async def run_test():

        async with get_mcp_tools("E102") as first_tools:
            async with get_mcp_tools("E105") as second_tools:

                first_tool_map = {
                    tool.name: tool for tool in first_tools
                }

                second_tool_map = {
                    tool.name: tool for tool in second_tools
                }

                first_result = await first_tool_map[
                    "get_employee_info"
                ].ainvoke({})

                second_result = await second_tool_map[
                    "get_employee_info"
                ].ainvoke({})

                first_data = json.loads(first_result[0]["text"])
                second_data = json.loads(second_result[0]["text"])

                assert first_data == {
                    "department": "Data Science"
                }

                assert second_data == {
                    "department": "IT"
                }

    asyncio.run(run_test())


def test_employee_override_attempt():
    """MCP-03: Prevent tool arguments from changing employee identity."""

    async def run_test():

        client = create_mcp_client("E102")

        async with client.session("hr_helpdesk") as session:

            result = await session.call_tool(
                "get_leave_balance",
                {"employee_id": "E105"},
            )

            assert result.isError is False

            assert result.structuredContent == {
                "annual_remaining": 8,
                "sick_remaining": 6,
            }

            for block in result.content:
                assert block.type == "text"
                assert json.loads(block.text) == result.structuredContent

    asyncio.run(run_test())


def test_missing_employee_session():
    """MCP-04: Reject a server session without employee identity."""

    async def run_test():

        client = create_mcp_client("E102")

        server_env = client.connections["hr_helpdesk"]["env"]

        server_env.pop("CURRENT_EMPLOYEE_ID")

        async with client.session("hr_helpdesk") as session:

            result = await session.call_tool(
                "get_employee_info",
                {},
            )

            assert result.isError is True
            assert result.structuredContent is None

            message = result.content[0].text

            assert "Employee session" in message
            assert "Traceback" not in message

    asyncio.run(run_test())


def test_database_unavailable():
    """MCP-05: Return a safe error when PostgreSQL is unavailable."""

    async def run_test():

        client = create_mcp_client("E102")

        server_env = client.connections["hr_helpdesk"]["env"]

        server_env["POSTGRES_HOST"] = "127.0.0.1"
        server_env["POSTGRES_PORT"] = "1"

        async with client.session("hr_helpdesk") as session:

            result = await session.call_tool(
                "get_leave_balance",
                {},
            )

            assert result.isError is True
            assert result.structuredContent is None

            message = result.content[0].text

            assert "temporarily unavailable" in message
            assert "127.0.0.1" not in message
            assert "helpdesk_app" not in message
            assert "Traceback" not in message
            assert server_env["POSTGRES_PASSWORD"] not in message

    asyncio.run(run_test())