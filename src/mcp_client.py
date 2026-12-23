"""MCP client for connecting to the local HR Helpdesk server."""

import re
import sys
from contextlib import asynccontextmanager

from langchain_mcp_adapters.client import MultiServerMCPClient
from langchain_mcp_adapters.tools import load_mcp_tools

from src import config


def create_mcp_client(employee_id: str) -> MultiServerMCPClient:
    """Create an MCP client for the selected employee session."""

    if not isinstance(employee_id, str) or not re.fullmatch(
        r"E[0-9]{3}", employee_id
    ):
        raise ValueError("Invalid employee ID.")

    if not all(
        [
            config.POSTGRES_HOST,
            config.POSTGRES_DB,
            config.POSTGRES_USER,
            config.POSTGRES_PASSWORD,
        ]
    ):
        raise ValueError("Database configuration is incomplete.")

    server_env = {
        "CURRENT_EMPLOYEE_ID": employee_id,
        "POSTGRES_HOST": config.POSTGRES_HOST,
        "POSTGRES_PORT": str(config.POSTGRES_PORT),
        "POSTGRES_DB": config.POSTGRES_DB,
        "POSTGRES_USER": config.POSTGRES_USER,
        "POSTGRES_PASSWORD": config.POSTGRES_PASSWORD,
        "PYTHON_DOTENV_DISABLED": "1",
    }

    monday_env = {
        "MONDAY_API_TOKEN": config.MONDAY_API_TOKEN,
        "MONDAY_BOARD_ID": config.MONDAY_BOARD_ID,
        "MONDAY_GROUP_ID": config.MONDAY_GROUP_ID,
        "MONDAY_EMPLOYEE_COLUMN_ID": config.MONDAY_COLUMN_IDS["employee_id"],
        "MONDAY_CATEGORY_COLUMN_ID": config.MONDAY_COLUMN_IDS["category"],
        "MONDAY_PRIORITY_COLUMN_ID": config.MONDAY_COLUMN_IDS["priority"],
        "MONDAY_STATUS_COLUMN_ID": config.MONDAY_COLUMN_IDS["status"],
        "MONDAY_DESCRIPTION_COLUMN_ID": config.MONDAY_COLUMN_IDS["description"],
    }

    server_env.update(
        {
            key: value
            for key, value in monday_env.items()
            if value
        }
    )

    return MultiServerMCPClient(
        {
            "hr_helpdesk": {
                "transport": "stdio",
                "command": sys.executable,
                "args": ["-m", "src.mcp_server.server"],
                "cwd": str(config.BASE_DIR),
                "env": server_env,
            }
        }
    )


@asynccontextmanager
async def get_mcp_tools(employee_id: str):
    """Open an MCP session and provide tools for the current employee."""

    client = create_mcp_client(employee_id)

    async with client.session("hr_helpdesk") as session:
        tools = await load_mcp_tools(session)

        yield tools