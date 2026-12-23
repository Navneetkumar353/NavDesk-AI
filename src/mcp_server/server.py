"""MCP server for employee information, leave balances and support tickets."""

from collections.abc import Callable

import psycopg
from mcp.server.fastmcp import FastMCP
from mcp.server.fastmcp.exceptions import ToolError

from src.mcp_server import tools
from src.mcp_server.monday_client import MondayAPIError
from src.mcp_server.ticket_schema import SupportTicket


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

    except MondayAPIError:
        raise ToolError(
            "Support ticket creation could not be confirmed. "
            "Please check with support before submitting again."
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


@mcp.tool()
def create_support_ticket(
    ticket: SupportTicket,
) -> dict[str, str]:
    """Create a support ticket for the current employee after explicit confirmation."""

    return _execute_tool(
        lambda: tools.create_support_ticket(ticket)
    )


if __name__ == "__main__":
    mcp.run(transport="stdio")