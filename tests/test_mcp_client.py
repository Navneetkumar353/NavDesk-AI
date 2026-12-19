"""Unit tests for MCP client configuration."""

import sys
from unittest.mock import patch

import pytest

from src import config
from src.mcp_client import create_mcp_client


def test_mcp_client_configuration(monkeypatch):
    """Verify the MCP server command and employee session settings."""

    monkeypatch.setattr(config, "POSTGRES_HOST", "localhost")
    monkeypatch.setattr(config, "POSTGRES_PORT", 5432)
    monkeypatch.setattr(config, "POSTGRES_DB", "helpdesk")
    monkeypatch.setattr(config, "POSTGRES_USER", "helpdesk_app")
    monkeypatch.setattr(config, "POSTGRES_PASSWORD", "test_password")

    with patch("src.mcp_client.MultiServerMCPClient") as mock_client:

        create_mcp_client("E102")

        connections = mock_client.call_args.args[0]

        server = connections["hr_helpdesk"]

        assert server["transport"] == "stdio"
        assert server["command"] == sys.executable
        assert server["args"] == ["-m", "src.mcp_server.server"]
        assert server["cwd"] == str(config.BASE_DIR)

        assert server["env"]["CURRENT_EMPLOYEE_ID"] == "E102"
        assert server["env"]["POSTGRES_PORT"] == "5432"
        assert server["env"]["POSTGRES_USER"] == "helpdesk_app"


def test_mcp_client_limits_server_environment(monkeypatch):
    """Avoid forwarding unrelated application secrets to the server."""

    monkeypatch.setattr(config, "POSTGRES_HOST", "localhost")
    monkeypatch.setattr(config, "POSTGRES_DB", "helpdesk")
    monkeypatch.setattr(config, "POSTGRES_USER", "helpdesk_app")
    monkeypatch.setattr(config, "POSTGRES_PASSWORD", "test_password")

    monkeypatch.setenv("OPENAI_API_KEY", "fake_api_key")

    with patch("src.mcp_client.MultiServerMCPClient") as mock_client:

        create_mcp_client("E102")

        connections = mock_client.call_args.args[0]

        server_env = connections["hr_helpdesk"]["env"]

        assert "OPENAI_API_KEY" not in server_env
        assert server_env["PYTHON_DOTENV_DISABLED"] == "1"


@pytest.mark.parametrize("employee_id", ["", "ABC", "E12", "E1234"])
def test_invalid_employee_id(employee_id):
    """Reject incorrectly formatted employee identities."""

    with pytest.raises(ValueError, match="Invalid employee ID"):
        create_mcp_client(employee_id)


def test_missing_database_configuration(monkeypatch):
    """Reject incomplete database settings."""

    monkeypatch.setattr(config, "POSTGRES_PASSWORD", None)

    with pytest.raises(ValueError, match="configuration is incomplete"):
        create_mcp_client("E102")