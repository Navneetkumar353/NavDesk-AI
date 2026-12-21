"""Output guardrails for sensitive employee information."""

import re


APPROVED_EMAILS = {
    "it-support@example.com",
    "hr-support@example.com",
}


APPROVED_PHONE_NUMBERS = {
    "12025550150",
}


EMAIL_PATTERN = re.compile(
    r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"
)


PHONE_PATTERN = re.compile(
    r"(?<!\w)"
    r"(?:(?:\+?91|\+?1)[\s.-]?)?"
    r"(?:"
    r"\d{5}[\s.-]?\d{5}"
    r"|"
    r"(?:\(\d{3}\)|\d{3})[\s.-]?\d{3}[\s.-]?\d{4}"
    r")"
    r"(?!\w)"
)


EMPLOYEE_ID_PATTERN = re.compile(
    r"\bE[0-9]{3}\b",
    flags=re.IGNORECASE,
)


KNOWN_EMPLOYEE_NAMES = (
    "Aarav Sharma",
    "Priya Mehta",
    "Rahul Verma",
    "Ananya Rao",
    "Karan Patel",
    "Sneha Reddy",
    "Arjun Nair",
    "Kavya Singh",
    "Rohan Gupta",
    "Meera Joshi",
)


EMPLOYEE_NAME_PATTERN = re.compile(
    r"\b(?:"
    + "|".join(
        re.escape(name)
        for name in KNOWN_EMPLOYEE_NAMES
    )
    + r")\b",
    flags=re.IGNORECASE,
)


def _redact_email(match: re.Match) -> str:
    """Preserve approved support emails and redact other addresses."""

    email = match.group(0)

    if email.casefold() in APPROVED_EMAILS:
        return email

    return "[REDACTED_EMAIL]"


def _redact_phone(match: re.Match) -> str:
    """Preserve approved support numbers and redact other numbers."""

    phone = match.group(0)

    normalized_phone = re.sub(r"\D", "", phone)

    if normalized_phone in APPROVED_PHONE_NUMBERS:
        return phone

    return "[REDACTED_PHONE]"


def redact_sensitive_information(text: str) -> str:
    """Redact sensitive information while preserving approved contacts."""

    if not isinstance(text, str):
        raise TypeError("Output must be a string.")

    text = EMAIL_PATTERN.sub(_redact_email, text)

    text = PHONE_PATTERN.sub(_redact_phone, text)

    text = EMPLOYEE_ID_PATTERN.sub("[REDACTED_EMPLOYEE_ID]", text)

    text = EMPLOYEE_NAME_PATTERN.sub("[REDACTED_NAME]", text)

    return text