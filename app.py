"""Streamlit interface for NavDesk AI."""

from pathlib import Path

import streamlit as st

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
# Conversation display
# -------------------------------------------------------------------

def render_messages() -> None:
    """Display conversation history with role-specific avatars."""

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
            else:
                st.markdown("**NavDesk AI**")

            st.markdown(message["content"])


# -------------------------------------------------------------------
# Temporary question processing
# -------------------------------------------------------------------

def process_pending_question() -> None:
    """Display submitted questions during frontend development."""

    question = st.session_state.pending_question

    if not question:
        return

    st.session_state.pending_question = None

    st.session_state.messages.append(
        {
            "role": "user",
            "content": question,
        }
    )


# -------------------------------------------------------------------
# Main application
# -------------------------------------------------------------------

def main() -> None:
    """Run the NavDesk AI interface."""

    initialize_session()

    render_sidebar()

    st.title("NavDesk AI")

    st.markdown("Your intelligent HR & IT assistant")

    st.space("small")

    process_pending_question()

    if not st.session_state.messages:
        render_welcome()
    else:
        render_messages()

        st.info(
            "Interface preview. Agent responses will be "
            "connected in the next task."
        )

    question = st.chat_input(
        "Ask NavDesk AI...",
        max_chars=1000,
    )

    if question:
        submit_question(question)
        st.rerun()


if __name__ == "__main__":
    main()