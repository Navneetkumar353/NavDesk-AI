"""Automated tests for the NavDesk AI Streamlit interface."""

from pathlib import Path
from unittest.mock import patch

import pytest
import streamlit as st
from streamlit.testing.v1 import AppTest

from src.agent.tickets import TicketSubmissionError
from src.mcp_server.ticket_schema import SupportTicket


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


# -------------------------------------------------------------------
# Voice conversation tests
# -------------------------------------------------------------------


def simulate_voice_session(
    application,
    messages,
    *,
    payload_room="test-room",
    repeat_callback=False,
    ticket_draft=None,
    connection_employee_id="E102",
):
    """Simulate a completed voice session without external API calls."""

    application.session_state["voice_connection"] = {
        "room_name": "test-room",
        "url": "wss://example.invalid",
        "token": "test-token",
        "employee_id": connection_employee_id,
    }

    def mock_voice_component(**kwargs):

        component_key = kwargs["key"]

        st.session_state[component_key] = {
            "ended": {
                "room_name": payload_room,
                "reason": "Conversation ended.",
                "messages": messages,
                "ticket_draft": ticket_draft,
            }
        }

        kwargs["on_ended"]()

        if repeat_callback:
            kwargs["on_ended"]()

    with patch(
        "src.voice.component.voice_component",
        side_effect=mock_voice_component,
    ):

        application.run()

        assert not application.exception

    # Render the regular chat interface after disconnection.
    application.run()

    assert not application.exception


def test_voice_transcript_is_preserved(app):
    """Store employee and assistant voice messages in order."""

    application, mock_agent = app

    messages = [
        {
            "role": "user",
            "content": "What is my department?",
        },
        {
            "role": "assistant",
            "content": "Your department is Data Science.",
        },
    ]

    simulate_voice_session(application, messages)

    history = application.session_state["messages"]

    assert len(history) == 2

    assert history[0]["role"] == "user"
    assert history[1]["role"] == "assistant"

    assert history[0]["content"] == "What is my department?"

    assert history[1]["content"] == (
        "Your department is Data Science."
    )

    assert all(
        message["channel"] == "voice"
        for message in history
    )

    assert application.session_state["voice_connection"] is None

    assert len(application.chat_message) == 2

    mock_agent.assert_not_awaited()


def test_voice_preserves_existing_text_history(app):
    """Append voice messages without removing existing text."""

    application, mock_agent = app

    existing_message = {
        "role": "user",
        "content": "How can I request VPN access?",
    }

    application.session_state["messages"] = [
        existing_message
    ]

    simulate_voice_session(
        application,
        [
            {
                "role": "user",
                "content": "What is my department?",
            },
            {
                "role": "assistant",
                "content": "Your department is Data Science.",
            },
        ],
    )

    history = application.session_state["messages"]

    assert history[0] == existing_message

    assert history[1]["channel"] == "voice"
    assert history[2]["channel"] == "voice"

    assert len(history) == 3

    mock_agent.assert_not_awaited()


def test_voice_transcript_redacts_sensitive_information(app):
    """Redact sensitive identifiers while preserving approved contacts."""

    application, mock_agent = app

    simulate_voice_session(
        application,
        [
            {
                "role": "user",
                "content": (
                    "My employee ID is E102 and my email "
                    "is employee@example.org."
                ),
            },
            {
                "role": "assistant",
                "content": (
                    "Contact IT Support at "
                    "it-support@example.com."
                ),
            },
        ],
    )

    history = application.session_state["messages"]

    user_content = history[0]["content"]

    assistant_content = history[1]["content"]

    assert "E102" not in user_content

    assert "employee@example.org" not in user_content

    assert "[REDACTED_EMPLOYEE_ID]" in user_content

    assert "[REDACTED_EMAIL]" in user_content

    assert "it-support@example.com" in assistant_content

    mock_agent.assert_not_awaited()


def test_voice_ignores_invalid_messages(app):
    """Ignore unsupported roles and malformed transcript entries."""

    application, mock_agent = app

    simulate_voice_session(
        application,
        [
            {
                "role": "system",
                "content": "Invalid system message.",
            },
            {
                "role": "tool",
                "content": "Invalid tool message.",
            },
            {
                "role": "user",
                "content": "   ",
            },
            {
                "role": "assistant",
                "content": None,
            },
            "Invalid message",
            {
                "role": "user",
                "content": "What is my department?",
            },
        ],
    )

    history = application.session_state["messages"]

    assert len(history) == 1

    assert history[0]["role"] == "user"

    assert history[0]["content"] == "What is my department?"

    mock_agent.assert_not_awaited()


def test_voice_rejects_mismatched_room(app):
    """Reject transcripts belonging to another voice session."""

    application, mock_agent = app

    simulate_voice_session(
        application,
        [
            {
                "role": "assistant",
                "content": "Previous employee information.",
            },
        ],
        payload_room="different-room",
    )

    assert application.session_state["messages"] == []

    assert application.session_state["voice_connection"] is None

    mock_agent.assert_not_awaited()


def test_voice_callback_processed_once(app):
    """Avoid duplicate messages when a callback fires twice."""

    application, mock_agent = app

    simulate_voice_session(
        application,
        [
            {
                "role": "user",
                "content": "What is my department?",
            },
            {
                "role": "assistant",
                "content": "Your department is Data Science.",
            },
        ],
        repeat_callback=True,
    )

    history = application.session_state["messages"]

    assert len(history) == 2

    assert history[0]["role"] == "user"

    assert history[1]["role"] == "assistant"

    mock_agent.assert_not_awaited()


def test_employee_switch_clears_voice_history(app):
    """Clear voice history when the selected employee changes."""

    application, mock_agent = app

    simulate_voice_session(
        application,
        [
            {
                "role": "user",
                "content": "What is my leave balance?",
            },
            {
                "role": "assistant",
                "content": "You have 8 days remaining.",
            },
        ],
    )

    assert len(application.session_state["messages"]) == 2

    application.selectbox[0].select("E105").run()

    assert not application.exception

    assert application.session_state["messages"] == []

    assert application.session_state["voice_connection"] is None

    assert application.session_state["voice_message"] is None

    mock_agent.assert_not_awaited()


def test_voice_combines_incomplete_fragments(app):
    """Combine consecutive unfinished fragments from the same speaker."""

    application, mock_agent = app

    simulate_voice_session(
        application,
        [
            {
                "role": "user",
                "content": "How many annual leave",
            },
            {
                "role": "user",
                "content": "days do I have remaining?",
            },
            {
                "role": "assistant",
                "content": "You have 8 days remaining.",
            },
        ],
    )

    history = application.session_state["messages"]

    assert len(history) == 2

    assert history[0]["content"] == (
        "How many annual leave days do I have remaining?"
    )

    assert history[1]["content"] == (
        "You have 8 days remaining."
    )

    mock_agent.assert_not_awaited()


def test_voice_preserves_completed_questions(app):
    """Keep consecutive completed questions separate."""

    application, mock_agent = app

    simulate_voice_session(
        application,
        [
            {
                "role": "user",
                "content": "What is my department?",
            },
            {
                "role": "user",
                "content": "What is my leave balance?",
            },
        ],
    )

    history = application.session_state["messages"]

    assert len(history) == 2

    assert history[0]["content"] == (
        "What is my department?"
    )

    assert history[1]["content"] == (
        "What is my leave balance?"
    )

    mock_agent.assert_not_awaited()


@pytest.fixture
def ticket_app(app):
    application, mock_agent = app

    with patch(
        "src.agent.tickets.submit_support_ticket"
    ) as mock_submit:

        mock_submit.return_value = "1234567890"

        yield application, mock_agent, mock_submit


def click_ticket_button(application, label):
    button = next(
        button
        for button in application.button
        if button.label == label
    )

    button.click().run()

    assert not application.exception


def test_ticket_rejects_invalid_input(ticket_app):
    application, _, mock_submit = ticket_app

    application.button(
        key="create_ticket"
    ).click().run()

    application.text_input(
        key="ticket_subject"
    ).set_value("VPN")

    application.text_area(
        key="ticket_description"
    ).set_value("Issue")

    click_ticket_button(
        application,
        "Confirm and submit",
    )

    assert application.error

    assert (
        "Please enter a subject"
        in application.error[0].value
    )

    mock_submit.assert_not_called()


def test_ticket_cancellation(ticket_app):
    application, _, mock_submit = ticket_app

    application.button(
        key="create_ticket"
    ).click().run()

    click_ticket_button(
        application,
        "Cancel",
    )

    assert (
        application.session_state["pending_ticket"]
        is None
    )

    messages = application.session_state["messages"]

    assert "discarded" in messages[-1]["content"].lower()

    mock_submit.assert_not_called()


def test_ticket_confirmation_submits_once(ticket_app):
    application, mock_agent, mock_submit = ticket_app

    draft = SupportTicket(
        subject="Company laptop login failure",
        description=(
            "My company laptop is stuck on the login "
            "screen and I cannot access work applications."
        ),
        category="IT",
        priority="High",
    )

    mock_agent.return_value = {
        "answer": "Please review your support ticket.",
        "sources": [],
        "ticket_draft": draft,
    }

    application.chat_input[0].set_value(
        "Create an IT ticket for my laptop login issue."
    ).run()

    assert not application.exception

    mock_submit.assert_not_called()

    application.selectbox(
        key="ticket_priority"
    ).select("Medium")

    click_ticket_button(
        application,
        "Confirm and submit",
    )

    expected_ticket = draft.model_copy(
        update={"priority": "Medium"}
    )

    mock_submit.assert_awaited_once_with(
        ticket=expected_ticket,
        employee_id="E102",
        confirmed=True,
    )

    assert (
        application.session_state["pending_ticket"]
        is None
    )

    messages = application.session_state["messages"]

    assert "1234567890" in messages[-1]["content"]

    # Rerun without replaying the removed ticket form widgets.
    application._run()

    assert not application.exception

    assert mock_submit.await_count == 1


def test_ticket_submission_failure(ticket_app):
    application, _, mock_submit = ticket_app

    mock_submit.side_effect = TicketSubmissionError(
        "PRIVATE_TEST_VALUE"
    )

    application.button(
        key="create_ticket"
    ).click().run()

    application.text_input(
        key="ticket_subject"
    ).set_value(
        "VPN connection failure"
    )

    application.text_area(
        key="ticket_description"
    ).set_value(
        "Unable to connect to the company VPN."
    )

    click_ticket_button(
        application,
        "Confirm and submit",
    )

    mock_submit.assert_awaited_once()

    assert application.error

    error_message = application.error[0].value

    assert "could not be confirmed" in error_message.lower()

    assert "PRIVATE_TEST_VALUE" not in error_message

    assert (
        application.session_state["pending_ticket"]
        is not None
    )

    application.run()

    assert not application.exception

    assert mock_submit.await_count == 1


def test_employee_switch_clears_ticket_draft(ticket_app):
    application, _, mock_submit = ticket_app

    application.button(
        key="create_ticket"
    ).click().run()

    assert not application.exception

    assert (
        application.session_state["pending_ticket"]
        is not None
    )

    application.selectbox(
        key="employee_id"
    ).select("E105").run()

    assert not application.exception

    assert (
        application.session_state["pending_ticket"]
        is None
    )

    mock_submit.assert_not_called()


def test_voice_ticket_requires_confirmation(ticket_app):

    application, _, mock_submit = ticket_app

    draft = SupportTicket(
        subject="Company laptop login failure",
        description=(
            "My company laptop is stuck on the login screen."
        ),
        category="IT",
        priority="High",
    )

    simulate_voice_session(
        application,
        [
            {
                "role": "user",
                "content": (
                    "Create a ticket for my laptop login problem."
                ),
            },
        ],
        ticket_draft=draft.model_dump(),
    )

    assert not application.exception

    pending = application.session_state["pending_ticket"]

    assert pending is not None
    assert pending["subject"] == draft.subject
    assert pending["description"] == draft.description
    assert pending["category"] == "IT"
    assert pending["priority"] == "High"
    assert pending["employee_id"] == "E102"

    mock_submit.assert_not_called()

    application.selectbox(
        key="ticket_priority"
    ).select("Medium")

    click_ticket_button(
        application,
        "Confirm and submit",
    )

    assert not application.exception

    mock_submit.assert_awaited_once_with(
        ticket=draft.model_copy(
            update={"priority": "Medium"}
        ),
        employee_id="E102",
        confirmed=True,
    )

    assert application.session_state["pending_ticket"] is None


def test_voice_ticket_rejects_invalid_draft(ticket_app):

    application, _, mock_submit = ticket_app

    invalid_draft = {
        "subject": "VPN",
        "description": "Issue",
        "category": "IT",
        "priority": "High",
    }

    simulate_voice_session(
        application,
        [
            {
                "role": "user",
                "content": "Create a VPN support ticket.",
            },
        ],
        ticket_draft=invalid_draft,
    )

    assert not application.exception

    assert application.session_state["pending_ticket"] is None

    mock_submit.assert_not_called()


def test_voice_ticket_rejects_employee_mismatch(ticket_app):

    application, _, mock_submit = ticket_app

    draft = SupportTicket(
        subject="Incorrect annual leave balance",
        description=(
            "My annual leave balance appears incorrect."
        ),
        category="HR",
        priority="Medium",
    )

    simulate_voice_session(
        application,
        [
            {
                "role": "user",
                "content": "Please create an HR support ticket.",
            },
        ],
        ticket_draft=draft.model_dump(),
        connection_employee_id="E105",
    )

    assert not application.exception

    assert application.session_state["pending_ticket"] is None

    mock_submit.assert_not_called()