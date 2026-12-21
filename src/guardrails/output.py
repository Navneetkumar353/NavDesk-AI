"""Output guardrails for sensitive employee information."""

import re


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


def redact_sensitive_information(text: str) -> str:
    """Redact known sensitive information from an answer."""

    if not isinstance(text, str):
        raise TypeError("Output must be a string.")

    text = EMAIL_PATTERN.sub("[REDACTED_EMAIL]", text)

    text = PHONE_PATTERN.sub("[REDACTED_PHONE]", text)

    text = EMPLOYEE_ID_PATTERN.sub("[REDACTED_EMPLOYEE_ID]", text)

    text = EMPLOYEE_NAME_PATTERN.sub("[REDACTED_NAME]", text)

    return text