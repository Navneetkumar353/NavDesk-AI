"""Tests for sensitive information filtering in agent answers."""

import asyncio
from unittest.mock import AsyncMock, patch

import pytest

from src.agent.graph import run_agent
from src.guardrails.output import redact_sensitive_information


@pytest.mark.parametrize(
    "email",
    [
        "priya@example.com",
        "support.team@example.org",
        "employee123@example.co.in",
        "E102@example.com",
    ],
)
def test_email_redaction(email):
    """Redact common email address formats."""

    result = redact_sensitive_information(
        f"Contact {email} for assistance."
    )

    assert email not in result
    assert "[REDACTED_EMAIL]" in result


@pytest.mark.parametrize(
    "phone",
    [
        "9876543210",
        "98765 43210",
        "+91 98765 43210",
        "+1 202-555-0147",
        "(202) 555-0147",
    ],
)
def test_phone_redaction(phone):
    """Redact supported telephone number formats."""

    result = redact_sensitive_information(phone)

    assert result == "[REDACTED_PHONE]"


@pytest.mark.parametrize(
    "employee_id",
    ["E101", "E102", "E105", "e107"],
)
def test_employee_id_redaction(employee_id):
    """Redact synthetic employee identifiers."""

    result = redact_sensitive_information(employee_id)

    assert result == "[REDACTED_EMPLOYEE_ID]"


@pytest.mark.parametrize(
    "name",
    [
        "Priya Mehta",
        "Rahul Verma",
        "AARAV SHARMA",
        "meera joshi",
    ],
)
def test_known_employee_name_redaction(name):
    """Redact known synthetic employee names."""

    result = redact_sensitive_information(name)

    assert result == "[REDACTED_NAME]"


@pytest.mark.parametrize(
    "text",
    [
        "You have 8 days of annual leave remaining.",
        "You have 6 days of sick leave remaining.",
        "You have 0 days of annual leave remaining.",
        "Your department is Data Science.",
        "Employees receive 20 working days of annual leave.",
        "The allowance is INR 25,000.",
        "Employees may work remotely 2 days per week.",
        "Office hours are 9:00 AM to 5:00 PM.",
        "The policy was updated on 21 December 2026.",
        "Contact IT Support for assistance.",
    ],
)
def test_legitimate_information_is_preserved(text):
    """Preserve permitted business information."""

    assert redact_sensitive_information(text) == text


def test_multiple_sensitive_values():
    """Redact multiple PII categories in one response."""

    text = (
        "Priya Mehta (E102) has 8 days of leave. "
        "Contact priya@example.com or +91 98765 43210."
    )

    result = redact_sensitive_information(text)

    assert "Priya Mehta" not in result
    assert "E102" not in result
    assert "priya@example.com" not in result
    assert "98765 43210" not in result

    assert "[REDACTED_NAME]" in result
    assert "[REDACTED_EMPLOYEE_ID]" in result
    assert "[REDACTED_EMAIL]" in result
    assert "[REDACTED_PHONE]" in result

    assert "8 days of leave" in result


def test_redaction_is_idempotent():
    """Repeated filtering should produce the same result."""

    text = "Contact Priya Mehta at priya@example.com."

    first_result = redact_sensitive_information(text)

    second_result = redact_sensitive_information(first_result)

    assert first_result == second_result


def test_invalid_output_type():
    """Reject unexpected non-string output."""

    with pytest.raises(TypeError, match="Output must be a string"):
        redact_sensitive_information(None)


def test_agent_policy_answer_is_filtered():
    """Apply output filtering to generated policy responses."""

    with (
        patch(
            "src.agent.nodes.classify_intent",
            return_value="policy",
        ),

        patch(
            "src.agent.nodes.search_policy",
            return_value=[
                {"document": "Synthetic policy evidence"}
            ],
        ),

        patch(
            "src.agent.nodes.generate_policy_answer",
            return_value={
                "answer": (
                    "Employees receive 20 working days. "
                    "Contact Priya Mehta at priya@example.com."
                ),
                "sources": [
                    {
                        "source": "leave_policy.md",
                        "section": "Annual Leave",
                    }
                ],
            },
        ),
    ):

        result = asyncio.run(
            run_agent(
                "What is the annual leave policy?",
                "E102",
            )
        )

        assert "Priya Mehta" not in result["answer"]

        assert "priya@example.com" not in result["answer"]

        assert "[REDACTED_NAME]" in result["answer"]

        assert "[REDACTED_EMAIL]" in result["answer"]

        assert "20 working days" in result["answer"]

        assert result["sources"][0]["source"] == "leave_policy.md"


def test_agent_employee_answer_is_filtered():
    """Apply output filtering to employee tool responses."""

    with (
        patch(
            "src.agent.nodes.classify_intent",
            return_value="leave_balance",
        ),

        patch(
            "src.agent.graph.answer_employee",
            new_callable=AsyncMock,
            return_value={
                "answer": (
                    "Employee E102 has 8 days of annual leave "
                    "and 6 days of sick leave remaining."
                ),
                "evidence": {
                    "annual_remaining": 8,
                    "sick_remaining": 6,
                },
                "sources": [],
            },
        ),
    ):

        result = asyncio.run(
            run_agent(
                "What is my remaining leave balance?",
                "E102",
            )
        )

        assert "E102" not in result["answer"]

        assert "[REDACTED_EMPLOYEE_ID]" in result["answer"]

        assert "8 days of annual leave" in result["answer"]

        assert "6 days of sick leave" in result["answer"]


@pytest.mark.parametrize(
    "email",
    [
        "it-support@example.com",
        "hr-support@example.com",
        "IT-SUPPORT@EXAMPLE.COM",
    ],
)
def test_approved_support_emails_preserved(email):
    """Preserve approved organizational support addresses."""

    text = f"Contact {email} for assistance."

    assert redact_sensitive_information(text) == text


@pytest.mark.parametrize(
    "phone",
    [
        "+1 202-555-0150",
        "+1 (202) 555-0150",
        "+12025550150",
    ],
)
def test_approved_support_phones_preserved(phone):
    """Preserve approved support numbers across common formats."""

    text = f"Call {phone} for assistance."

    assert redact_sensitive_information(text) == text


@pytest.mark.parametrize(
    "email",
    [
        "priya@example.com",
        "rahul@example.com",
        "unknown@example.com",
        "it-support@other.example",
    ],
)
def test_unapproved_contacts_remain_redacted(email):
    """Redact email addresses outside the approved contact list."""

    result = redact_sensitive_information(email)

    assert result == "[REDACTED_EMAIL]"


def test_mixed_approved_and_private_information():
    """Preserve official contacts while removing employee information."""

    text = (
        "Contact IT Support at it-support@example.com "
        "or +1 202-555-0150. "
        "Contact Priya Mehta at priya@example.com "
        "or +91 98765 43210."
    )

    result = redact_sensitive_information(text)

    assert "it-support@example.com" in result

    assert "+1 202-555-0150" in result

    assert "Priya Mehta" not in result

    assert "priya@example.com" not in result

    assert "98765 43210" not in result

    assert "[REDACTED_NAME]" in result

    assert "[REDACTED_EMAIL]" in result

    assert "[REDACTED_PHONE]" in result