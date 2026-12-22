"""Streamlit interface for NavDesk AI."""

import asyncio
from pathlib import Path

import streamlit as st

from src.agent.graph import run_agent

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
# Demo employee configuration
# -------------------------------------------------------------------

EMPLOYEE_IDS = [
    "E101",
    "E102",
    "E103",
    "E104",
    "E105",
    "E106",
    "E107",
    "E108",
    "E109",
    "E110",
]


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
    """Initialize conversation state for the current browser session."""

    if "employee_id" not in st.session_state:
        st.session_state.employee_id = "E102"

    if "messages" not in st.session_state:
        st.session_state.messages = []

    if "pending_question" not in st.session_state:
        st.session_state.pending_question = None


def clear_conversation() -> None:
    """Clear the current conversation and pending question."""

    st.session_state.messages = []
    st.session_state.pending_question = None


def submit_question(question: str) -> None:
    """Store a question for processing."""

    question = question.strip()

    if question:
        st.session_state.pending_question = question


def submit_chat() -> None:
    """Capture a question submitted through the chat input."""

    submit_question(st.session_state.chat_prompt)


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
        )

        st.divider()

        st.subheader("Employee workspace")

        st.selectbox(
            "Employee ID",
            options=EMPLOYEE_IDS,
            key="employee_id",
            on_change=clear_conversation,
        )

        st.caption("Demo employee account")

        st.divider()

        st.subheader("Voice assistant")

        st.button(
            "Start voice",
            icon=":material/mic:",
            width="stretch",
            disabled=True,
        )

        st.caption("Voice session disconnected")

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
        disabled=True,
        key="create_ticket",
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
    """Display conversation history and policy citations."""

    for message in st.session_state.messages:
        role = message["role"]

        avatar = (
            ":material/person:"
            if role == "user"
            else ":material/support_agent:"
        )

        with st.chat_message(role, avatar=avatar):
            if role == "user":
                st.markdown("**You**")
                st.text(message["content"])

            else:
                st.markdown("**NavDesk AI**")
                st.markdown(message["content"])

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

    st.title("NavDesk AI")

    st.markdown("Your intelligent HR & IT assistant")

    st.space("small")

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