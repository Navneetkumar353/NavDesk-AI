"""Input validation and intent classification for the helpdesk agent."""

from openai import OpenAI
from pydantic import BaseModel

from src import config
from src.agent.prompts import INTENT_CLASSIFICATION_PROMPT
from src.agent.state import Intent


MAX_QUESTION_LENGTH = 1000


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