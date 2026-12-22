"""Automated tests for the NavDesk AI Streamlit interface."""

from pathlib import Path
from unittest.mock import patch

import pytest
from streamlit.testing.v1 import AppTest


APP_PATH = Path(__file__).resolve().parents[1] / "app.py"


@pytest.fixture
def app():
    """Start the Streamlit application with a mocked agent."""

    with patch("src.agent.graph.run_agent") as mock_agent:

        mock_agent.return_value = {
            "answer": "Simulated assistant response.",
            "sources": [],
        }

        application = AppTest.from_file(
            str(APP_PATH),
            default_timeout=15,
        ).run()

        assert not application.exception

        yield application, mock_agent


def test_question_executes_once(app):
    """A submitted question should execute the agent only once."""

    application, mock_agent = app

    question = "What is my leave balance?"

    application.chat_input[0].set_value(question).run()

    assert not application.exception

    mock_agent.assert_awaited_once_with(
        question=question,
        employee_id="E102",
    )

    assert len(application.chat_message) == 2

    # Simulate additional Streamlit reruns.
    application.run()
    application.run()

    assert not application.exception
    assert mock_agent.await_count == 1
    assert len(application.chat_message) == 2


def test_policy_citations_are_displayed(app):
    """Policy responses should display their supporting citations."""

    application, mock_agent = app

    mock_agent.return_value = {
        "answer": "Eligible employees receive annual leave.",
        "sources": [
            {
                "source": "leave_policy.md",
                "section": "Annual Leave",
            }
        ],
        "evidence": {
            "internal_data": "PRIVATE_TEST_VALUE",
        },
    }

    application.chat_input[0].set_value(
        "What is the annual leave policy?"
    ).run()

    assert not application.exception

    captions = [
        item.value
        for item in application.caption
    ]

    markdown = [
        item.value
        for item in application.markdown
    ]

    assert "leave_policy.md" in captions
    assert "Annual Leave" in markdown

    messages = application.session_state["messages"]

    assert "evidence" not in messages[-1]
    assert "PRIVATE_TEST_VALUE" not in str(messages)


def test_employee_switch_clears_conversation(app):
    """Switching employees should clear existing conversation data."""

    application, mock_agent = app

    application.chat_input[0].set_value(
        "What is my leave balance?"
    ).run()

    assert len(application.chat_message) == 2

    application.selectbox[0].select("E105").run()

    assert not application.exception
    assert len(application.chat_message) == 0

    assert application.session_state["messages"] == []

    assert (
        application.session_state["pending_question"]
        is None
    )

    mock_agent.reset_mock()

    application.chat_input[0].set_value(
        "What is my department?"
    ).run()

    mock_agent.assert_awaited_once_with(
        question="What is my department?",
        employee_id="E105",
    )


def test_new_conversation_retains_employee(app):
    """Starting a new conversation should retain the selected employee."""

    application, mock_agent = app

    application.selectbox[0].select("E105").run()

    application.chat_input[0].set_value(
        "What is my department?"
    ).run()

    assert len(application.chat_message) == 2

    new_conversation_button = next(
        button
        for button in application.button
        if button.label == "New conversation"
    )

    new_conversation_button.click().run()

    assert not application.exception
    assert len(application.chat_message) == 0
    assert application.selectbox[0].value == "E105"
    assert mock_agent.await_count == 1


def test_agent_failure_returns_safe_message(app):
    """Unexpected agent errors should not expose internal details."""

    application, mock_agent = app

    mock_agent.side_effect = RuntimeError(
        "PRIVATE_DATABASE_ERROR"
    )

    application.chat_input[0].set_value(
        "What is my leave balance?"
    ).run()

    assert not application.exception

    messages = application.session_state["messages"]

    response = messages[-1]

    assert response["role"] == "assistant"
    assert "try again" in response["content"].lower()
    assert "PRIVATE_DATABASE_ERROR" not in response["content"]
    assert response["sources"] == []