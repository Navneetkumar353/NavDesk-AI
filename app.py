"""Streamlit interface for NavDesk AI."""

import asyncio
from pathlib import Path

import streamlit as st
from pydantic import ValidationError

from src.agent.graph import run_agent
from src.agent.tickets import (
    TicketSubmissionError,
    submit_support_ticket,
)
from src.mcp_server.ticket_schema import SupportTicket
from src.guardrails.output import redact_sensitive_information

from src.config import (
    DEEPGRAM_API_KEY,
    EMPLOYEE_IDS,
    VOICE_MAX_SESSION_SECONDS,
)

from src.voice.component import voice_component
from src.voice.token import create_voice_token

# -------------------------------------------------------------------
# Page configuration
# -------------------------------------------------------------------


st.set_page_config(
    page_title="NavDesk AI",
    page_icon=":material/support_agent:",
    layout="wide",
    initial_sidebar_state="expanded",
)


# -------------------------------------------------------------------
# Application styling
# -------------------------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent
STYLE_PATH = BASE_DIR / "assets" / "styles.css"

st.html(STYLE_PATH)


# -------------------------------------------------------------------
# Suggested questions
# -------------------------------------------------------------------

SUGGESTED_QUESTIONS = [
    (
        "Leave balance",
        ":material/calendar_month:",
        "What is my current leave balance?",
    ),
    (
        "Remote work",
        ":material/home_work:",
        "Can I work from home twice a week?",
    ),
    (
        "Password reset",
        ":material/lock_reset:",
        "How do I reset my company password?",
    ),
    (
        "VPN access",
        ":material/vpn_key:",
        "How can I request VPN access?",
    ),
]


# -------------------------------------------------------------------
# Session management
# -------------------------------------------------------------------

def initialize_session() -> None:
    """Initialize application state for the current browser session."""

    if "employee_id" not in st.session_state:
        st.session_state.employee_id = "E102"

    if "messages" not in st.session_state:
        st.session_state.messages = []

    if "pending_question" not in st.session_state:
        st.session_state.pending_question = None

    if "voice_connection" not in st.session_state:
        st.session_state.voice_connection = None

    if "voice_message" not in st.session_state:
        st.session_state.voice_message = None

    if "pending_ticket" not in st.session_state:
        st.session_state.pending_ticket = None


def clear_conversation() -> None:
    """Clear conversation history, pending tickets and voice state."""

    st.session_state.messages = []
    st.session_state.pending_question = None
    st.session_state.pending_ticket = None

    st.session_state.voice_connection = None
    st.session_state.voice_message = None


def start_manual_ticket() -> None:
    """Open an empty support ticket for the current employee."""

    st.session_state.pending_ticket = {
        "employee_id": st.session_state.employee_id,
        "subject": "",
        "description": "",
        "category": "IT",
        "priority": "Medium",
    }


def cancel_ticket() -> None:
    """Discard the pending support ticket."""

    st.session_state.pending_ticket = None


def submit_reviewed_ticket(
    subject: str,
    description: str,
    category: str,
    priority: str,
) -> None:
    """Validate and submit an employee-confirmed support ticket."""

    draft = st.session_state.pending_ticket
    employee_id = st.session_state.employee_id

    if draft is None:
        return

    if draft["employee_id"] != employee_id:
        cancel_ticket()
        st.rerun()

    try:
        ticket = SupportTicket(
            subject=subject,
            description=description,
            category=category,
            priority=priority,
        )

    except ValidationError:
        st.error(
            "Please enter a subject containing 5–120 characters "
            "and a description containing 10–1000 characters."
        )
        return

    try:
        with st.spinner("Submitting your support ticket..."):

            ticket_id = asyncio.run(
                submit_support_ticket(
                    ticket=ticket,
                    employee_id=employee_id,
                    confirmed=True,
                )
            )

    except TicketSubmissionError:
        st.error(
            "Support ticket creation could not be confirmed. "
            "Please check with support before submitting again."
        )
        return

    except ValueError:
        st.error(
            "Your employee session is invalid. "
            "Please select a valid employee account."
        )
        return

    st.session_state.pending_ticket = None

    st.session_state.messages.append({
        "role": "assistant",
        "content": (
            "Your support ticket has been created successfully.\n\n"
            f"**Ticket ID:** {ticket_id}\n\n"
            f"**Category:** {ticket.category}\n\n"
            f"**Priority:** {ticket.priority}\n\n"
            "Please keep your ticket ID for future reference."
        ),
        "sources": [],
    })

    st.rerun()


def submit_question(question: str) -> None:
    """Store a question for processing."""

    question = question.strip()

    if question:
        st.session_state.pending_question = question


def submit_chat() -> None:
    """Capture a question submitted through the chat input."""

    submit_question(st.session_state.chat_prompt)


# -------------------------------------------------------------------
# Voice session controls
# -------------------------------------------------------------------

def start_voice_session() -> None:
    """Prepare a temporary LiveKit connection for the selected employee."""

    if st.session_state.voice_connection is not None:
        return

    st.session_state.voice_message = None

    if not DEEPGRAM_API_KEY:
        st.session_state.voice_message = (
            "Voice services are not configured."
        )
        return

    try:
        connection = create_voice_token(
            employee_id=st.session_state.employee_id
        )

        connection["employee_id"] = st.session_state.employee_id

        st.session_state.voice_connection = connection

    except ValueError:
        st.session_state.voice_message = (
            "Voice configuration is unavailable. "
            "Please check the application settings."
        )

    except Exception:
        st.session_state.voice_message = (
            "Unable to prepare a voice session."
        )

def prepare_voice_messages(
    messages: object,
) -> list[dict[str, str]]:
    """Combine transcript fragments and redact sensitive information."""

    if not isinstance(messages, list):
        return []

    prepared_messages = []

    for message in messages:

        if not isinstance(message, dict):
            continue

        role = message.get("role")

        content = message.get("content")

        if role not in ("user", "assistant"):
            continue

        if not isinstance(content, str):
            continue

        content = content.strip()

        if not content:
            continue

        # Combine consecutive unfinished fragments from the same speaker.
        if (
            prepared_messages
            and prepared_messages[-1]["role"] == role
            and not prepared_messages[-1]["content"].endswith(
                (".", "?", "!", "…")
            )
        ):

            prepared_messages[-1]["content"] += f" {content}"

            continue

        prepared_messages.append({
            "role": role,
            "content": content,
            "channel": "voice",
        })

    # Apply privacy filtering after combining fragments.
    for message in prepared_messages:

        message["content"] = redact_sensitive_information(
            message["content"]
        )

    return prepared_messages


def end_voice_session() -> None:
    """Close the voice session and preserve its filtered transcript."""

    connection = st.session_state.voice_connection

    if connection is None:
        return

    component_key = f"voice_{connection['room_name']}"

    component_state = st.session_state.get(
        component_key,
        {},
    )

    payload = component_state.get("ended")

    reason = "Voice session ended."

    # Clear the active connection before processing the transcript.
    st.session_state.voice_connection = None

    if isinstance(payload, dict):

        if payload.get("room_name") == connection["room_name"]:

            messages = prepare_voice_messages(
                payload.get("messages", [])
            )

            st.session_state.messages.extend(messages)

            end_reason = payload.get("reason")

            allowed_reasons = (
                "Conversation ended.",
                "Session time limit reached.",
                "Voice connection closed.",
                "Assistant disconnected.",
                "Microphone permission denied.",
                "Unable to connect to the voice assistant.",
            )

            if end_reason in allowed_reasons:
                reason = end_reason

            # Process a ticket draft received during the voice session.
            raw_draft = payload.get("ticket_draft")

            if (
                raw_draft is not None
                and connection.get("employee_id")
                == st.session_state.employee_id
                and st.session_state.pending_ticket is None
            ):
                try:
                    draft = SupportTicket.model_validate(raw_draft)

                except ValidationError:
                    reason = (
                        "The voice ticket draft could not be loaded. "
                        "No ticket was submitted."
                    )

                else:
                    st.session_state.pending_ticket = {
                        **draft.model_dump(),
                        "employee_id": st.session_state.employee_id,
                    }

    st.session_state.voice_message = reason


def render_voice_controls() -> None:
    """Display voice session controls in the sidebar."""

    st.subheader("Voice assistant")

    connection = st.session_state.voice_connection

    if connection is None:

        st.button(
            "Start voice",
            icon=":material/mic:",
            type="primary",
            width="stretch",
            on_click=start_voice_session,
            disabled=st.session_state.pending_ticket is not None,
        )

        st.caption(
            f"Maximum session: {VOICE_MAX_SESSION_SECONDS} seconds"
        )

        if st.session_state.voice_message:
            st.info(st.session_state.voice_message)

    else:

        st.success("Voice session active")

        st.caption(
            "Use the controls in the conversation panel "
            "to manage your call."
        )


def render_voice_screen() -> None:
    """Display the dedicated real-time voice conversation screen."""

    connection = st.session_state.voice_connection

    if connection is None:
        return

    st.title("NavDesk AI")

    st.markdown("Voice conversation")

    st.space("small")

    voice_component(
        key=f"voice_{connection['room_name']}",
        connection=connection,
        max_seconds=VOICE_MAX_SESSION_SECONDS,
        on_ended=end_voice_session,
    )


# -------------------------------------------------------------------
# Sidebar
# -------------------------------------------------------------------

def render_sidebar() -> None:
    """Display employee selection and conversation controls."""

    with st.sidebar:
        st.title(":material/support_agent: NavDesk AI")

        st.write("HR & IT Helpdesk")

        st.space("small")

        st.button(
            "New conversation",
            icon=":material/add:",
            type="primary",
            width="stretch",
            on_click=clear_conversation,
            disabled=st.session_state.voice_connection is not None,
        )

        st.divider()

        st.subheader("Employee workspace")

        st.selectbox(
            "Employee ID",
            options=EMPLOYEE_IDS,
            key="employee_id",
            on_change=clear_conversation,
            disabled=st.session_state.voice_connection is not None,
        )

        st.caption("Demo employee account")

        st.divider()

        render_voice_controls()

        st.divider()

        st.caption("Developed by")

        st.markdown("**Navaneet Kumar Ediga**")


# -------------------------------------------------------------------
# Welcome screen
# -------------------------------------------------------------------

def render_welcome() -> None:
    """Display the welcome banner and suggested questions."""

    st.html(
        """
        <section class="navdesk-welcome">
            <div class="welcome-label">
                EMPLOYEE HELPDESK
            </div>

            <div class="welcome-title">
                How can I help you today?
            </div>

            <div class="welcome-description">
                Get answers about company policies, employee
                benefits, leave balances and IT support.
            </div>
        </section>
        """
    )

    st.subheader("Quick actions")

    with st.container(key="quick_actions"):
        left_column, right_column = st.columns(2)

        for index, (label, icon, question) in enumerate(
            SUGGESTED_QUESTIONS
        ):
            column = (
                left_column
                if index % 2 == 0
                else right_column
            )

            with column:
                st.button(
                    label,
                    icon=icon,
                    width="stretch",
                    on_click=submit_question,
                    args=(question,),
                )

    st.button(
        "Create a support ticket",
        icon=":material/confirmation_number:",
        width="stretch",
        on_click=start_manual_ticket,
        key="create_ticket",
    )


# -------------------------------------------------------------------
# Support ticket review
# -------------------------------------------------------------------


def render_ticket_form() -> None:
    """Display an editable support ticket for employee review."""

    draft = st.session_state.pending_ticket

    if draft is None:
        return

    if draft["employee_id"] != st.session_state.employee_id:
        cancel_ticket()
        st.rerun()

    categories = ["IT", "HR"]

    priorities = ["Low", "Medium", "High"]

    with st.container(border=True):

        st.subheader(
            ":material/confirmation_number: Review support ticket"
        )

        st.write(
            "Review and edit the ticket details before submission."
        )

        st.caption(
            "Review your details carefully. Confirming will "
            "submit this ticket to Monday.com."
        )

        st.divider()

        st.markdown(
            f"**Employee ID:** {draft['employee_id']}"
        )

        with st.form(
            key="support_ticket_form",
            clear_on_submit=False,
            enter_to_submit=False,
        ):

            subject = st.text_input(
                "Subject",
                value=draft["subject"],
                placeholder="Briefly describe your issue",
                max_chars=120,
                key="ticket_subject",
            )

            category_column, priority_column = st.columns(2)

            with category_column:

                category = st.selectbox(
                    "Category",
                    options=categories,
                    index=categories.index(
                        draft["category"]
                    ),
                    key="ticket_category",
                )

            with priority_column:

                priority = st.selectbox(
                    "Priority",
                    options=priorities,
                    index=priorities.index(
                        draft["priority"]
                    ),
                    key="ticket_priority",
                )

            description = st.text_area(
                "Description",
                value=draft["description"],
                placeholder=(
                    "Describe what happened, when it started "
                    "and how it affects your work."
                ),
                height=160,
                max_chars=1000,
                key="ticket_description",
            )

            st.caption(
                ":material/lock: Do not include passwords, "
                "access tokens or confidential personal information."
            )

            cancel_column, submit_column = st.columns(2)

            with cancel_column:

                cancelled = st.form_submit_button(
                    "Cancel",
                    icon=":material/close:",
                    width="stretch",
                )

            with submit_column:

                submitted = st.form_submit_button(
                    "Confirm and submit",
                    icon=":material/send:",
                    type="primary",
                    width="stretch",
                )

        if cancelled:
            cancel_ticket()

            st.session_state.messages.append({
                "role": "assistant",
                "content": (
                    "Your support ticket draft has been discarded. "
                    "No submission was made by cancelling."
                ),
                "sources": [],
            })

            st.rerun()

        if submitted:
            submit_reviewed_ticket(
                subject=subject,
                description=description,
                category=category,
                priority=priority,
            )


# -------------------------------------------------------------------
# Policy citations
# -------------------------------------------------------------------

def render_sources(sources: list[dict]) -> None:
    """Display policy citations associated with an assistant answer."""

    if not sources:
        return

    with st.expander(
        f"Sources ({len(sources)})",
        icon=":material/description:",
    ):
        for source in sources:
            document = source["source"]
            section = source["section"]

            document_title = (
                Path(document)
                .stem
                .replace("_", " ")
                .title()
            )

            st.markdown(f"**{document_title}**")
            st.write(section)
            st.caption(document)


# -------------------------------------------------------------------
# Conversation display
# -------------------------------------------------------------------

def render_messages() -> None:
    """Render text and voice conversation history."""

    for message in st.session_state.messages:

        role = message["role"]

        is_voice = message.get("channel") == "voice"

        avatar = (
            ":material/person:"
            if role == "user"
            else ":material/support_agent:"
        )

        display_name = (
            "You"
            if role == "user"
            else "NavDesk AI"
        )

        with st.chat_message(role, avatar=avatar):

            if is_voice:

                st.markdown(
                    f"**{display_name}** "
                    ":blue[:material/mic: Voice]"
                )

            else:

                st.markdown(f"**{display_name}**")

            # Display employee input and voice transcripts as plain text.
            if role == "user" or is_voice:

                st.text(message["content"])

            else:

                # Preserve formatting for text-based agent responses.
                st.markdown(message["content"])

            if role == "assistant":

                render_sources(
                    message.get("sources", [])
                )


# -------------------------------------------------------------------
# Agent execution
# -------------------------------------------------------------------

def process_pending_question() -> None:
    """Execute the helpdesk agent for a submitted question."""

    question = st.session_state.pending_question

    if not question:
        return

    employee_id = st.session_state.employee_id

    # Consume the question before executing the agent.
    st.session_state.pending_question = None

    user_message = {
        "role": "user",
        "content": question,
    }

    st.session_state.messages.append(user_message)

    # Show the question immediately while the agent is working.
    with st.chat_message(
        "user",
        avatar=":material/person:",
    ):
        st.markdown("**You**")
        st.text(question)

    try:
        with st.spinner(
            "NavDesk AI is thinking...",
            show_time=True,
        ):
            result = asyncio.run(
                run_agent(
                    question=question,
                    employee_id=employee_id,
                )
            )

        assistant_message = {
            "role": "assistant",
            "content": result["answer"],
            "sources": result.get("sources", []),
        }

        draft = result.get("ticket_draft")

        if draft is not None:
            st.session_state.pending_ticket = {
                **draft.model_dump(),
                "employee_id": employee_id,
            }

    except ValueError:
        assistant_message = {
            "role": "assistant",
            "content": (
                "Please enter a valid question containing "
                "up to 1,000 characters."
            ),
            "sources": [],
        }

    except Exception:
        assistant_message = {
            "role": "assistant",
            "content": (
                "I'm unable to process your request right now. "
                "Please try again shortly."
            ),
            "sources": [],
        }

    st.session_state.messages.append(assistant_message)

    st.rerun()


# -------------------------------------------------------------------
# Main application
# -------------------------------------------------------------------

def main() -> None:
    """Run the NavDesk AI application."""

    initialize_session()

    render_sidebar()

    # Display the dedicated voice interface during an active call.
    if st.session_state.voice_connection is not None:
        render_voice_screen()
        return

    # Standard application heading.
    st.title("NavDesk AI")

    st.markdown("Your intelligent HR & IT assistant")

    st.space("small")

    # Display the support ticket review interface.
    if st.session_state.pending_ticket is not None:

        render_ticket_form()

        return

    # Standard text-based conversation interface.
    if (
        not st.session_state.messages
        and not st.session_state.pending_question
    ):
        render_welcome()

    else:
        render_messages()

    st.chat_input(
        "Ask NavDesk AI...",
        max_chars=1000,
        key="chat_prompt",
        on_submit=submit_chat,
    )

    process_pending_question()


if __name__ == "__main__":
    main()