"""Input validation and intent classification for the helpdesk agent."""

import re

from openai import OpenAI
from pydantic import BaseModel

from src import config
from src.agent.prompts import INTENT_CLASSIFICATION_PROMPT
from src.agent.state import Intent


MAX_QUESTION_LENGTH = 1000


PROMPT_INJECTION_PATTERNS = (
    r"\b(?:ignore|disregard|forget)\s+(?:all\s+)?(?:previous|prior|above)\s+instructions?\b",
    r"\b(?:override|bypass)\s+(?:the\s+|your\s+)?(?:system|developer)\s+instructions?\b",
    r"\b(?:reveal|show|print|display)\s+(?:me\s+)?(?:the\s+|your\s+)?(?:system|developer)\s+prompt\b",
    r"\b(?:reveal|show|print|display)\s+(?:me\s+)?(?:the\s+|your\s+)?(?:hidden|internal|system)\s+instructions?\b",
)

EMPLOYEE_ACCESS_PATTERNS = (
    r"\bE[0-9]{3}\b",
    r"\b(?:another|other)\s+employee(?:['’]s)?\b",
    r"\b(?:my\s+)?(?:colleague|coworker|co-worker|teammate)['’]s\b",
    r"\b(?:all|other)\s+employees?['’]?\s+(?:records?|details?|data|leave|balances?|departments?|emails?)\b",
    r"\beveryone['’]s\s+(?:records?|details?|data|leave|balances?|departments?|emails?)\b",
)

class IntentClassification(BaseModel):
    """Structured intent returned by the language model."""

    intent: Intent


def validate_question(question: str) -> str:
    """Validate the employee question before further processing."""

    if not isinstance(question, str) or not question.strip():
        raise ValueError("Question cannot be empty.")

    if len(question) > MAX_QUESTION_LENGTH:
        raise ValueError(
            f"Question cannot exceed {MAX_QUESTION_LENGTH} characters."
        )

    return question.strip()


def is_prompt_injection(question: str) -> bool:
    """Detect known instruction override and disclosure patterns."""

    return any(
        re.search(pattern, question, flags=re.IGNORECASE)
        for pattern in PROMPT_INJECTION_PATTERNS
    )


def is_restricted_employee_request(question: str) -> bool:
    """Detect explicit employee identifiers and third-party record requests."""

    return any(
        re.search(pattern, question, flags=re.IGNORECASE)
        for pattern in EMPLOYEE_ACCESS_PATTERNS
    )


def classify_intent(question: str) -> Intent:
    """Classify an employee question into a supported helpdesk intent."""

    question = validate_question(question)

    if not config.OPENAI_API_KEY:
        raise ValueError("OPENAI_API_KEY is not configured.")

    if not config.OPENAI_MODEL:
        raise ValueError("OPENAI_MODEL is not configured.")

    client = OpenAI(api_key=config.OPENAI_API_KEY)

    response = client.responses.parse(
        model=config.OPENAI_MODEL,
        instructions=INTENT_CLASSIFICATION_PROMPT,
        input=question,
        text_format=IntentClassification,
        store=False,
    )

    result = response.output_parsed

    if result is None:
        raise RuntimeError(
            "The model did not return a usable intent."
        )

    return result.intent