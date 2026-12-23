"""Employee information, leave balance and support ticket tools."""

import os
import re

from src.mcp_server.database import get_connection
from src.mcp_server.monday_client import create_monday_ticket
from src.mcp_server.ticket_schema import SupportTicket


def _get_current_employee_id() -> str:
    """Retrieve and validate the employee identity for this session."""

    employee_id = os.getenv("CURRENT_EMPLOYEE_ID", "").strip()

    if not employee_id:
        raise ValueError("Employee session is missing.")

    if not re.fullmatch(r"E[0-9]{3}", employee_id):
        raise ValueError("Invalid employee ID.")

    return employee_id


def get_employee_info() -> dict[str, str]:
    """Retrieve the current employee's department."""

    employee_id = _get_current_employee_id()

    query = """
        SELECT department
        FROM employees
        WHERE employee_id = %s
    """

    with get_connection() as connection:
        result = connection.execute(
            query,
            (employee_id,),
        ).fetchone()

    if result is None:
        raise LookupError("Employee record not found.")

    return result


def get_leave_balance() -> dict[str, int]:
    """Retrieve the current employee's remaining annual and sick leave."""

    employee_id = _get_current_employee_id()

    query = """
        SELECT
            annual_entitled - annual_used AS annual_remaining,
            sick_entitled - sick_used AS sick_remaining
        FROM leave_balances
        WHERE employee_id = %s
    """

    with get_connection() as connection:
        result = connection.execute(
            query,
            (employee_id,),
        ).fetchone()

    if result is None:
        raise LookupError("Leave balance record not found.")

    return result


def create_support_ticket(
    ticket: SupportTicket,
) -> dict[str, str]:
    """Create a support ticket for the current employee."""

    employee_id = _get_current_employee_id()

    ticket_id = create_monday_ticket(
        ticket=ticket,
        employee_id=employee_id,
    )

    return {
        "ticket_id": ticket_id,
    }