"""PostgreSQL connection management for the MCP server."""

import psycopg
from psycopg.rows import dict_row

from src import config


def get_connection() -> psycopg.Connection:
    """Create a connection using the restricted application role."""

    if not all(
        [
            config.POSTGRES_HOST,
            config.POSTGRES_DB,
            config.POSTGRES_USER,
            config.POSTGRES_PASSWORD,
        ]
    ):
        raise ValueError("Database configuration is incomplete.")

    if config.POSTGRES_USER != "helpdesk_app":
        raise ValueError("A restricted database role is required.")

    return psycopg.connect(
        host=config.POSTGRES_HOST,
        port=config.POSTGRES_PORT,
        dbname=config.POSTGRES_DB,
        user=config.POSTGRES_USER,
        password=config.POSTGRES_PASSWORD,
        connect_timeout=5,
        row_factory=dict_row,
    )