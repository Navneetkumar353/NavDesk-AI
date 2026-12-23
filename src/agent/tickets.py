"""Support ticket preparation and submission for NavDesk AI."""

from openai import OpenAI
from pydantic import BaseModel, ConfigDict

from src import config
from src.agent.prompts import TICKET_EXTRACTION_PROMPT
from src.guardrails.input import validate_question
from src.guardrails.output import redact_sensitive_information
from src.mcp_client import create_mcp_client
from src.mcp_server.ticket_schema import SupportTicket


class TicketSubmissionError(RuntimeError):
    """Raised when support ticket creation cannot be confirmed."""

TICKET_SUBMISSION_UNCONFIRMED = (
    "Support ticket creation could not be confirmed. "
    "Please check with support before submitting again."
)


class TicketExtraction(BaseModel):
    """Structured result of support ticket preparation."""

    model_config = ConfigDict(extra="forbid")

    ticket: SupportTicket | None


def prepare_ticket_draft(
    question: str,
) -> SupportTicket | None:
    """Prepare a validated ticket draft without submitting it."""

    question = validate_question(question)

    if not config.OPENAI_API_KEY:
        raise ValueError("OPENAI_API_KEY is not configured.")

    if not config.OPENAI_MODEL:
        raise ValueError("OPENAI_MODEL is not configured.")

    sanitized_question = redact_sensitive_information(
        question
    )

    client = OpenAI(
        api_key=config.OPENAI_API_KEY
    )

    response = client.responses.parse(
        model=config.OPENAI_MODEL,
        instructions=TICKET_EXTRACTION_PROMPT,
        input=sanitized_question,
        text_format=TicketExtraction,
        store=False,
    )

    result = response.output_parsed

    if result is None:
        raise RuntimeError(
            "The model did not return a usable ticket extraction."
        )

    if result.ticket is None:
        return None

    ticket = result.ticket

    return SupportTicket(
        subject=redact_sensitive_information(
            ticket.subject
        ),
        description=redact_sensitive_information(
            ticket.description
        ),
        category=ticket.category,
        priority=ticket.priority,
    )


async def submit_support_ticket(
    ticket: SupportTicket,
    employee_id: str,
    *,
    confirmed: bool,
) -> str:
    """Submit a reviewed support ticket through MCP."""

    if confirmed is not True:
        raise ValueError(
            "Employee confirmation is required."
        )

    if employee_id not in config.EMPLOYEE_IDS:
        raise ValueError(
            "Invalid employee identity."
        )

    try:
        client = create_mcp_client(employee_id)

        async with client.session("hr_helpdesk") as session:

            result = await session.call_tool(
                "create_support_ticket",
                {
                    "ticket": ticket.model_dump(),
                },
            )

    except Exception as error:
        raise TicketSubmissionError(
            TICKET_SUBMISSION_UNCONFIRMED
        ) from error

    if result.isError:
        raise TicketSubmissionError(
            TICKET_SUBMISSION_UNCONFIRMED
        )

    data = result.structuredContent

    if not isinstance(data, dict):
        raise TicketSubmissionError(
            TICKET_SUBMISSION_UNCONFIRMED
        )

    ticket_id = data.get("ticket_id")

    if (
        not isinstance(ticket_id, str)
        or not ticket_id.isdigit()
    ):
        raise TicketSubmissionError(
            TICKET_SUBMISSION_UNCONFIRMED
        )

    return ticket_id