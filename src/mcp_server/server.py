"""MCP server for employee information and leave balance tools."""

from collections.abc import Callable

import psycopg
from mcp.server.fastmcp import FastMCP
from mcp.server.fastmcp.exceptions import ToolError

from src.mcp_server import tools


mcp = FastMCP("HR Helpdesk")


def _execute_tool(function: Callable) -> dict:
    """Execute a tool and return safe error messages."""

    try:
        return function()

    except ValueError:
        raise ToolError(
            "Employee session or service configuration is invalid."
        ) from None

    except LookupError:
        raise ToolError(
            "The requested employee information was not found."
        ) from None

    except psycopg.Error:
        raise ToolError(
            "Employee data is temporarily unavailable."
        ) from None

    except Exception:
        raise ToolError(
            "Unable to complete the request."
        ) from None


@mcp.tool()
def get_employee_info() -> dict[str, str]:
    """Get the department of the currently signed-in employee."""

    return _execute_tool(tools.get_employee_info)


@mcp.tool()
def get_leave_balance() -> dict[str, int]:
    """Get the remaining annual and sick leave days of the currently signed-in employee."""

    return _execute_tool(tools.get_leave_balance)


if __name__ == "__main__":
    mcp.run(transport="stdio")