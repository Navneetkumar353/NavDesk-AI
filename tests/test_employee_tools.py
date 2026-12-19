"""Unit tests for employee information and leave balance tools."""

from unittest.mock import patch

import pytest

from src.mcp_server.tools import (
    get_employee_info,
    get_leave_balance,
)


def test_get_employee_info(monkeypatch):
    """Return the current employee's department."""

    monkeypatch.setenv("CURRENT_EMPLOYEE_ID", "E102")

    with patch("src.mcp_server.tools.get_connection") as mock_connection:
        connection = mock_connection.return_value.__enter__.return_value

        connection.execute.return_value.fetchone.return_value = {
            "department": "Data Science"
        }

        result = get_employee_info()

        assert result == {"department": "Data Science"}
        assert connection.execute.call_args.args[1] == ("E102",)


def test_get_leave_balance(monkeypatch):
    """Return the current employee's remaining leave."""

    monkeypatch.setenv("CURRENT_EMPLOYEE_ID", "E102")

    with patch("src.mcp_server.tools.get_connection") as mock_connection:
        connection = mock_connection.return_value.__enter__.return_value

        connection.execute.return_value.fetchone.return_value = {
            "annual_remaining": 8,
            "sick_remaining": 6,
        }

        result = get_leave_balance()

        assert result == {
            "annual_remaining": 8,
            "sick_remaining": 6,
        }

        assert connection.execute.call_args.args[1] == ("E102",)


def test_zero_leave_balance(monkeypatch):
    """Treat zero remaining leave as a valid result."""

    monkeypatch.setenv("CURRENT_EMPLOYEE_ID", "E107")

    with patch("src.mcp_server.tools.get_connection") as mock_connection:
        connection = mock_connection.return_value.__enter__.return_value

        connection.execute.return_value.fetchone.return_value = {
            "annual_remaining": 0,
            "sick_remaining": 0,
        }

        result = get_leave_balance()

        assert result == {
            "annual_remaining": 0,
            "sick_remaining": 0,
        }


def test_missing_employee_session(monkeypatch):
    """Reject requests without an employee session."""

    monkeypatch.delenv("CURRENT_EMPLOYEE_ID", raising=False)

    with patch("src.mcp_server.tools.get_connection") as mock_connection:
        with pytest.raises(ValueError, match="Employee session is missing"):
            get_employee_info()

        mock_connection.assert_not_called()


def test_invalid_employee_id(monkeypatch):
    """Reject an invalid employee ID before accessing the database."""

    monkeypatch.setenv("CURRENT_EMPLOYEE_ID", "ABC123")

    with patch("src.mcp_server.tools.get_connection") as mock_connection:
        with pytest.raises(ValueError, match="Invalid employee ID"):
            get_leave_balance()

        mock_connection.assert_not_called()


def test_employee_not_found(monkeypatch):
    """Handle a missing employee record."""

    monkeypatch.setenv("CURRENT_EMPLOYEE_ID", "E999")

    with patch("src.mcp_server.tools.get_connection") as mock_connection:
        connection = mock_connection.return_value.__enter__.return_value
        connection.execute.return_value.fetchone.return_value = None

        with pytest.raises(LookupError, match="Employee record not found"):
            get_employee_info()


def test_leave_balance_not_found(monkeypatch):
    """Handle a missing leave balance record."""

    monkeypatch.setenv("CURRENT_EMPLOYEE_ID", "E999")

    with patch("src.mcp_server.tools.get_connection") as mock_connection:
        connection = mock_connection.return_value.__enter__.return_value
        connection.execute.return_value.fetchone.return_value = None

        with pytest.raises(LookupError, match="Leave balance record not found"):
            get_leave_balance()