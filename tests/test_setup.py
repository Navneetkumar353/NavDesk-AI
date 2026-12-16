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