"""Automated validation tests for support ticket creation."""

import pytest
from pydantic import ValidationError

from src.mcp_server.ticket_schema import SupportTicket


@pytest.fixture
def valid_ticket():
    """Provide a valid support ticket payload."""

    return {
        "subject": "VPN connection failure",
        "description": "Unable to connect to the company VPN.",
        "category": "IT",
    }


def test_valid_support_ticket(valid_ticket):
    """Accept valid ticket information."""

    ticket = SupportTicket(**valid_ticket)

    assert ticket.subject == valid_ticket["subject"]

    assert ticket.description == valid_ticket["description"]

    assert ticket.category == "IT"


def test_default_priority(valid_ticket):
    """Use Medium when priority is omitted."""

    ticket = SupportTicket(**valid_ticket)

    assert ticket.priority == "Medium"


@pytest.mark.parametrize(
    "category",
    ["HR", "IT"],
)
def test_valid_categories(valid_ticket, category):
    """Accept supported ticket categories."""

    valid_ticket["category"] = category

    ticket = SupportTicket(**valid_ticket)

    assert ticket.category == category


@pytest.mark.parametrize(
    "priority",
    ["Low", "Medium", "High"],
)
def test_valid_priorities(valid_ticket, priority):
    """Accept supported ticket priorities."""

    valid_ticket["priority"] = priority

    ticket = SupportTicket(**valid_ticket)

    assert ticket.priority == priority


@pytest.mark.parametrize(
    "field, value",
    [
        ("subject", ""),
        ("subject", "          "),
        ("subject", "VPN"),
        ("subject", "A" * 121),
        ("description", ""),
        ("description", "Help"),
        ("description", "A" * 1001),
        ("category", "Finance"),
        ("priority", "Urgent"),
        ("subject", None),
        ("description", None),
        ("category", None),
    ],
)
def test_invalid_ticket_fields(valid_ticket, field, value):
    """Reject invalid ticket field values."""

    valid_ticket[field] = value

    with pytest.raises(ValidationError):

        SupportTicket(**valid_ticket)


@pytest.mark.parametrize(
    "field",
    ["subject", "description", "category"],
)
def test_required_fields(valid_ticket, field):
    """Reject tickets missing required fields."""

    del valid_ticket[field]

    with pytest.raises(ValidationError):

        SupportTicket(**valid_ticket)


@pytest.mark.parametrize(
    "field, value",
    [
        ("employee_id", "E105"),
        ("status", "Resolved"),
        ("ticket_id", "123456"),
        ("board_id", "123456"),
        ("admin", True),
    ],
)
def test_reject_unexpected_fields(valid_ticket, field, value):
    """Prevent callers from supplying backend-controlled fields."""

    valid_ticket[field] = value

    with pytest.raises(ValidationError):

        SupportTicket(**valid_ticket)


def test_strip_surrounding_whitespace(valid_ticket):
    """Remove unnecessary whitespace from ticket text."""

    valid_ticket["subject"] = "   VPN connection failure   "

    valid_ticket["description"] = (
        "   Unable to connect to the company VPN.   "
    )

    ticket = SupportTicket(**valid_ticket)

    assert ticket.subject == "VPN connection failure"

    assert ticket.description == (
        "Unable to connect to the company VPN."
    )


@pytest.mark.parametrize(
    "field, length",
    [
        ("subject", 5),
        ("subject", 120),
        ("description", 10),
        ("description", 1000),
    ],
)
def test_valid_length_boundaries(valid_ticket, field, length):
    """Accept values at the configured length boundaries."""

    valid_ticket[field] = "A" * length

    ticket = SupportTicket(**valid_ticket)

    assert len(getattr(ticket, field)) == length