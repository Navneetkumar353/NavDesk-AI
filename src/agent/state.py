"""State and supported intents for the HR and IT Helpdesk agent."""

from typing import Literal, NotRequired, TypedDict
from src.mcp_server.ticket_schema import SupportTicket


Intent = Literal[
    "policy",
    "leave_balance",
    "employee_info",
    "support_ticket",
    "clarification",
    "refusal",
]


class AgentState(TypedDict):
    """Information carried through the helpdesk workflow."""

    question: str
    intent: NotRequired[Intent]
    evidence: NotRequired[list[dict] | dict]
    answer: NotRequired[str]
    sources: NotRequired[list[dict[str, str]]]
    ticket_draft: NotRequired[SupportTicket]
    error: NotRequired[str]


class AgentContext(TypedDict):
    """Application-provided information for one agent execution."""

    employee_id: str