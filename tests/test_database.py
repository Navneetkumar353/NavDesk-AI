"""Unit tests for PostgreSQL connection management."""

from unittest.mock import patch

import pytest
from psycopg.rows import dict_row

from src import config
from src.mcp_server.database import get_connection


def test_get_connection(monkeypatch):
    """Verify that the correct connection settings are used."""

    monkeypatch.setattr(config, "POSTGRES_HOST", "localhost")
    monkeypatch.setattr(config, "POSTGRES_PORT", 5432)
    monkeypatch.setattr(config, "POSTGRES_DB", "helpdesk")
    monkeypatch.setattr(config, "POSTGRES_USER", "helpdesk_app")
    monkeypatch.setattr(config, "POSTGRES_PASSWORD", "test_password")

    with patch("src.mcp_server.database.psycopg.connect") as mock_connect:
        connection = get_connection()

        mock_connect.assert_called_once_with(
            host="localhost",
            port=5432,
            dbname="helpdesk",
            user="helpdesk_app",
            password="test_password",
            connect_timeout=5,
            row_factory=dict_row,
        )

        assert connection is mock_connect.return_value


def test_missing_database_password(monkeypatch):
    """Reject incomplete database configuration."""

    monkeypatch.setattr(config, "POSTGRES_PASSWORD", None)

    with pytest.raises(ValueError, match="configuration is incomplete"):
        get_connection()


def test_reject_admin_database_role(monkeypatch):
    """Prevent accidental use of administrator credentials."""

    monkeypatch.setattr(config, "POSTGRES_HOST", "localhost")
    monkeypatch.setattr(config, "POSTGRES_DB", "helpdesk")
    monkeypatch.setattr(config, "POSTGRES_USER", "helpdesk_admin")
    monkeypatch.setattr(config, "POSTGRES_PASSWORD", "test_password")

    with pytest.raises(ValueError, match="restricted database role"):
        get_connection()