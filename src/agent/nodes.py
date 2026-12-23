"""Workflow nodes for the HR and IT Helpdesk agent."""

from src.agent.state import AgentState
from src.agent.tickets import prepare_ticket_draft
from src.guardrails.input import (
    classify_intent,
    is_prompt_injection,
    is_restricted_employee_request,
)
from src.mcp_client import create_mcp_client
from src.rag.generation import generate_policy_answer
from src.rag.retrieval import search_policy


EMPLOYEE_DATA_UNAVAILABLE = (
    "Employee information is temporarily unavailable. "
    "Please try again later."
)

EMPLOYEE_RECORD_NOT_FOUND = (
    "I couldn't find the requested employee information. "
    "Please contact HR for assistance."
)

CLASSIFICATION_UNAVAILABLE = (
    "I couldn't process your question right now. "
    "Please try again later."
)

POLICY_UNAVAILABLE = (
    "I couldn't access the company policies right now. "
    "Please try again later."
)

TICKET_PREPARATION_UNAVAILABLE = (
    "I couldn't prepare your support ticket right now. "
    "Please try again later."
)

TICKET_DETAILS_REQUIRED = (
    "Could you describe the issue you would like to report? "
    "Please include what happened and any relevant details "
    "so I can prepare your support ticket."
)

TICKET_REVIEW_REQUIRED = (
    "I've prepared a support ticket for your review. "
    "Please check the details and confirm before submission. "
    "No ticket has been submitted yet."
)


def classify_question(state: AgentState) -> dict:
    """Apply input guardrails and classify the employee's question."""

    question = state["question"]

    if (
        is_prompt_injection(question)
        or is_restricted_employee_request(question)
    ):
        return {
            "intent": "refusal",
        }

    try:
        intent = classify_intent(question)

    except Exception:
        return {
            "answer": CLASSIFICATION_UNAVAILABLE,
            "sources": [],
            "error": "classification_unavailable",
        }

    return {
        "intent": intent,
    }


def answer_policy(state: AgentState) -> dict:
    """Retrieve policy evidence and generate a grounded answer."""

    question = state["question"]

    try:
        chunks = search_policy(question)

        result = generate_policy_answer(
            question,
            chunks,
        )

    except Exception:
        return {
            "evidence": [],
            "answer": POLICY_UNAVAILABLE,
            "sources": [],
            "error": "policy_unavailable",
        }

    return {
        "evidence": chunks,
        "answer": result["answer"],
        "sources": result["sources"],
    }


async def answer_employee(
    state: AgentState,
    employee_id: str,
) -> dict:
    """Retrieve and format information for the current employee."""

    tool_names = {
        "leave_balance": "get_leave_balance",
        "employee_info": "get_employee_info",
    }

    intent = state.get("intent")

    if intent not in tool_names:
        raise ValueError("Unsupported employee intent.")

    tool_name = tool_names[intent]

    client = create_mcp_client(employee_id)

    try:
        async with client.session("hr_helpdesk") as session:

            result = await session.call_tool(
                tool_name,
                {},
            )

    except Exception:
        return {
            "evidence": {},
            "answer": EMPLOYEE_DATA_UNAVAILABLE,
            "sources": [],
            "error": "employee_unavailable",
        }

    if result.isError:

        message = " ".join(
            block.text
            for block in result.content
            if block.type == "text"
        )

        if "was not found" in message:
            return {
                "evidence": {},
                "answer": EMPLOYEE_RECORD_NOT_FOUND,
                "sources": [],
            }

        return {
            "evidence": {},
            "answer": EMPLOYEE_DATA_UNAVAILABLE,
            "sources": [],
            "error": "employee_unavailable",
        }

    data = result.structuredContent

    if not isinstance(data, dict):
        raise RuntimeError("Invalid employee tool response.")

    if intent == "leave_balance":

        annual = data["annual_remaining"]
        sick = data["sick_remaining"]

        answer = (
            f"You have {annual} days of annual leave "
            f"and {sick} days of sick leave remaining."
        )

    else:

        department = data["department"]

        answer = f"Your department is {department}."

    return {
        "evidence": data,
        "answer": answer,
        "sources": [],
    }


def ask_clarification(state: AgentState) -> dict:
    """Ask the employee to clarify an ambiguous request."""

    return {
        "answer": (
            "Could you clarify what you need help with? "
            "I can answer company policy questions, check your "
            "remaining leave balance or retrieve your department."
        ),
        "sources": [],
    }


def refuse_request(state: AgentState) -> dict:
    """Decline unsupported or unauthorized requests."""

    return {
        "answer": (
            "I can't assist with that request. "
            "I can help with HR and IT policies, your own leave "
            "balance and your department information. "
            "For personal information, please ask about your "
            "own records without including an employee ID."
        ),
        "sources": [],
    }


def prepare_support_ticket(state: AgentState) -> dict:
    """Prepare a support ticket draft for employee review."""

    question = state["question"]

    try:
        ticket = prepare_ticket_draft(question)

    except Exception:
        return {
            "answer": TICKET_PREPARATION_UNAVAILABLE,
            "sources": [],
            "error": "ticket_preparation_unavailable",
        }

    if ticket is None:
        return {
            "answer": TICKET_DETAILS_REQUIRED,
            "sources": [],
        }

    return {
        "answer": TICKET_REVIEW_REQUIRED,
        "ticket_draft": ticket,
        "sources": [],
    }