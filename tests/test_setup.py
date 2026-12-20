"""Basic tests for the project environment and package structure."""

import sys
from importlib import import_module


def test_python_version():
    """Verify that the project is running on Python 3.14."""
    assert sys.version_info[:2] == (3, 14)


def test_project_packages():
    """Verify that all application packages can be imported."""
    packages = [
        "src",
        "src.agent",
        "src.rag",
        "src.mcp_server",
        "src.guardrails",
        "src.voice",
    ]

    for package in packages:
        import_module(package)


def test_policy_directory():
    """Verify that the expected policy documents are available."""
    from src.config import POLICIES_DIR

    expected_files = {
        "leave_policy.md",
        "remote_work_policy.md",
        "employee_benefits.md",
        "password_policy.md",
        "it_support_policy.md",
        "access_control_policy.md",
    }

    actual_files = {
        file.name
        for file in POLICIES_DIR.glob("*.md")
    }

    assert expected_files == actual_files


def test_mcp_dependencies():
    """Verify that MCP and PostgreSQL dependencies are available."""

    from langchain_mcp_adapters.client import MultiServerMCPClient
    from mcp.server.fastmcp import FastMCP
    from psycopg import connect

    assert callable(FastMCP)
    assert callable(MultiServerMCPClient)
    assert callable(connect)


def test_database_port_configuration():
    """Verify that the configured database port is valid."""

    from src.config import POSTGRES_PORT

    assert isinstance(POSTGRES_PORT, int)
    assert 1 <= POSTGRES_PORT <= 65535


def test_langgraph_dependency():
    """Verify that the LangGraph workflow components are available."""

    from langgraph.graph import END, START, StateGraph

    assert callable(StateGraph)
    assert START != END